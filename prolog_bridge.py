from __future__ import annotations

import json
import os
import re
import subprocess
import tempfile
from pathlib import Path
from typing import Any


class PrologBridgeError(Exception):
    """Raised when SWI-Prolog execution, parsing, or file lookup fails."""


def _default_prolog_dir() -> Path:
    """Assumes prolog_bridge.py sits alongside jobs.pl, matching.pl, prereqs.pl, scoring.pl."""
    return Path(__file__).resolve().parent


def _format_prolog_atom(value: str) -> str:
    cleaned = value.strip().lower().replace("-", "_").replace(" ", "_")
    cleaned = re.sub(r"[^a-z0-9_]", "", cleaned)
    cleaned = cleaned.strip("_")
    if not cleaned:
        raise PrologBridgeError(f"Invalid Prolog atom from value: {value!r}")
    if cleaned[0].isdigit():
        cleaned = f"s_{cleaned}"
    return cleaned


def _format_prolog_skills_list(skills: list[str]) -> str:
    atoms = []
    seen: set[str] = set()
    for skill in skills:
        atom = _format_prolog_atom(skill)
        if atom not in seen:
            seen.add(atom)
            atoms.append(atom)
    return "[" + ",".join(atoms) + "]"


def _run_swipl_json_goal(
    goal: str,
    prolog_dir: Path | None = None,
    timeout_sec: int = 10,
) -> Any:
    """
    Loads jobs.pl, matching.pl, prereqs.pl, and scoring.pl, runs `goal`,
    and parses a JSON payload printed between __JSON_START__ and __JSON_END__.
    """
    base_dir = prolog_dir or _default_prolog_dir()
    required_files = ["jobs.pl", "matching.pl", "prereqs.pl", "scoring.pl"]
    for fname in required_files:
        if not (base_dir / fname).exists():
            raise PrologBridgeError(f"Missing required Prolog file: {base_dir / fname}")

    load_calls = (
        "consult('jobs.pl'), "
        "consult('matching.pl'), "
        "consult('prereqs.pl'), "
        "consult('scoring.pl')"
    )

    prolog_program = (
        ":- use_module(library(http/json)).\n"
        f":- {load_calls}.\n"
        ":- initialization(main).\n"
        "main :-\n"
        "    catch(\n"
        "        (\n"
        f"            {goal},\n"
        "            write('__JSON_START__\\n'),\n"
        "            json_write(current_output, Payload, [width(0)]),\n"
        "            write('\\n__JSON_END__\\n'),\n"
        "            halt(0)\n"
        "        ),\n"
        "        Err,\n"
        "        (\n"
        "            message_to_string(Err, Msg),\n"
        "            format(user_error, 'PROLOG_ERR: ~s~n', [Msg]),\n"
        "            halt(1)\n"
        "        )\n"
        "    ).\n"
    )

    tmp_path: str | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            suffix=".pl",
            encoding="utf-8",
            delete=False,
        ) as tmp_file:
            tmp_file.write(prolog_program)
            tmp_path = tmp_file.name

        completed = subprocess.run(
            ["swipl", "-q", "-s", tmp_path],
            cwd=str(base_dir),
            text=True,
            encoding="utf-8",
            errors="replace",
            capture_output=True,
            stdin=subprocess.DEVNULL,
            timeout=timeout_sec,
        )
    except FileNotFoundError as exc:
        raise PrologBridgeError(
            "SWI-Prolog executable ('swipl') was not found on PATH. "
            "Install SWI-Prolog and ensure 'swipl' is available in your terminal."
        ) from exc
    except subprocess.TimeoutExpired as exc:
        raise PrologBridgeError(
            f"Prolog query timed out after {timeout_sec} seconds."
        ) from exc
    finally:
        if tmp_path and os.path.exists(tmp_path):
            try:
                os.remove(tmp_path)
            except OSError:
                pass

    if completed.returncode != 0:
        err_msg = completed.stderr.strip() or completed.stdout.strip() or "Unknown SWI-Prolog error."
        raise PrologBridgeError(f"{err_msg}\n\nGoal:\n{goal}\n\nGenerated Prolog:\n{prolog_program}")

    stdout = completed.stdout
    start_marker = "__JSON_START__"
    end_marker = "__JSON_END__"
    start_idx = stdout.find(start_marker)
    end_idx = stdout.find(end_marker)

    if start_idx == -1 or end_idx == -1 or end_idx <= start_idx:
        raise PrologBridgeError(
            f"Failed to parse JSON output from SWI-Prolog.\nRaw output:\n{stdout}\nErrors:\n{completed.stderr}"
        )

    json_str = stdout[start_idx + len(start_marker) : end_idx].strip()
    try:
        return json.loads(json_str)
    except json.JSONDecodeError as exc:
        raise PrologBridgeError(f"Invalid JSON returned by Prolog: {json_str}") from exc


def get_known_skills(prolog_dir: Path | None = None) -> list[str]:
    """Returns all skills declared via known_skill/1 in jobs.pl."""
    goal = "findall(S, known_skill(S), Skills), Payload = Skills"
    data = _run_swipl_json_goal(goal, prolog_dir=prolog_dir)
    return [str(x) for x in data]


def get_jobs(prolog_dir: Path | None = None) -> list[dict[str, str]]:
    """Returns all jobs defined via job(Code, Title) in jobs.pl."""
    goal = (
        "findall(_{code: Code, title: Title}, "
        "(job(Code, T), atom_string(Title, T)), "
        "Jobs), "
        "Payload = Jobs"
    )
    data = _run_swipl_json_goal(goal, prolog_dir=prolog_dir)
    return [{"code": str(item["code"]), "title": str(item["title"])} for item in data]


def evaluate_all_jobs(
    candidate_skills: list[str],
    prolog_dir: Path | None = None,
) -> list[dict[str, Any]]:
    """
    Calls rank_candidates/2 from scoring.pl and enriches each result with
    matched_required, missing_required, matched_optional, and job_learning_path.
    """
    skills_prolog = _format_prolog_skills_list(candidate_skills)
    goal = (
        f"rank_candidates({skills_prolog}, Ranked), "
        "findall(_{"
        "job: Job, "
        "title: Title, "
        "score: Score, "
        "decision: Decision, "
        "matched_required: MatchedReq, "
        "missing_required: MissingReq, "
        "matched_optional: MatchedOpt, "
        "learning_path: LearnPath"
        "}, ("
        "member(result(Job, Score, Decision), Ranked), "
        "job(Job, T), atom_string(Title, T), "
        f"(matched_required(Job, {skills_prolog}, MatchedReq) -> true ; MatchedReq = []), "
        f"(missing_required(Job, {skills_prolog}, MissingReq) -> true ; MissingReq = []), "
        f"(matched_optional(Job, {skills_prolog}, MatchedOpt) -> true ; MatchedOpt = []), "
        "(job_learning_path(Job, LearnPath) -> true ; LearnPath = [])"
        "), Rows), "
        "Payload = Rows"
    )
    rows = _run_swipl_json_goal(goal, prolog_dir=prolog_dir)
    return list(rows)


def get_job_explanation(
    job_code: str,
    candidate_skills: list[str],
    prolog_dir: Path | None = None,
) -> dict[str, Any]:
    """Returns detailed match breakdown, score, decision, and learning path for a single job."""
    job_atom = _format_prolog_atom(job_code)
    skills_prolog = _format_prolog_skills_list(candidate_skills)
    goal = (
        f"job({job_atom}, T), atom_string(Title, T), "
        f"job_result({job_atom}, {skills_prolog}, Score, Decision), "
        f"(matched_required({job_atom}, {skills_prolog}, MatchedReq) -> true ; MatchedReq = []), "
        f"(missing_required({job_atom}, {skills_prolog}, MissingReq) -> true ; MissingReq = []), "
        f"(matched_optional({job_atom}, {skills_prolog}, MatchedOpt) -> true ; MatchedOpt = []), "
        f"(job_learning_path({job_atom}, LearnPath) -> true ; LearnPath = []), "
        f"Payload = _{{"
        f"job: {job_atom}, "
        "title: Title, "
        "score: Score, "
        "decision: Decision, "
        "matched_required: MatchedReq, "
        "missing_required: MissingReq, "
        "matched_optional: MatchedOpt, "
        "learning_path: LearnPath"
        "}"
    )
    return _run_swipl_json_goal(goal, prolog_dir=prolog_dir)


def validate_knowledge_base(prolog_dir: Path | None = None) -> dict[str, Any]:
    """Runs check_jobs/0 and check_prereqs/0 and captures their printed output + prereq diagnostics."""
    goal = (
        "with_output_to(string(JobsLog), check_jobs), "
        "with_output_to(string(PrereqsLog), (check_prereqs -> true ; true)), "
        "findall(S, (skill_prereq(S, _), in_cycle(S)), Cs0), sort(Cs0, Cycles), "
        "findall(S, ((skill_prereq(S, _) ; skill_prereq(_, S)), \\+ known_skill(S)), Us0), sort(Us0, Unknown), "
        "Payload = _{"
        "jobs_log: JobsLog, "
        "prereqs_log: PrereqsLog, "
        "cycles: Cycles, "
        "unknown_skills: Unknown"
        "}"
    )
    return _run_swipl_json_goal(goal, prolog_dir=prolog_dir)