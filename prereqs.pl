% =====================================================================
% EXPLAINABLE ATS - SKILL PREREQUISITES TREE
% File: prereqs.pl
% Depends on: jobs.pl
% =====================================================================

:- ensure_loaded('jobs.pl').

:- use_module(library(apply)).
:- use_module(library(aggregate)).

% =====================================================================
% 1. PREREQUISITE FACTS:  skill_prereq(Skill, Prereq)
%    Meaning: to learn Skill, you must first know Prereq.
% =====================================================================

% --- AI / Data ---
skill_prereq(machine_learning, python).
skill_prereq(machine_learning, data_analysis).
skill_prereq(deep_learning,    machine_learning).
skill_prereq(opencv,           python).
skill_prereq(data_analysis,    sql).
skill_prereq(data_analysis,    excel).
skill_prereq(power_bi,         excel).

% --- Networking & Security ---
skill_prereq(ccna,                networking).
skill_prereq(wireshark,           networking).
skill_prereq(cybersecurity,       networking).
skill_prereq(cybersecurity,       linux).
skill_prereq(penetration_testing, cybersecurity).
skill_prereq(soc_operations,      cybersecurity).
skill_prereq(soc_operations,      wireshark).

% --- DevOps / Cloud ---
skill_prereq(docker, linux).
skill_prereq(docker, git).
skill_prereq(aws,    linux).
skill_prereq(aws,    networking).

% --- Web ---
skill_prereq(javascript, html_css).
skill_prereq(react,      javascript).
skill_prereq(django,     python).
skill_prereq(django,     html_css).
skill_prereq(flask,      python).

% --- Mobile ---
skill_prereq(oop,     python).
skill_prereq(flutter, oop).

% --- Design ---
skill_prereq(figma, ui_ux).


% =====================================================================
% 2. needs_first(Skill, Pre)
%    Recursive rule: Pre must be learned before Skill (directly or
%    indirectly). A Visited list guarantees termination even if the
%    data accidentally contains a cycle.
% =====================================================================
needs_first(Skill, Pre) :-
    needs_first_(Skill, Pre, [Skill]).

% Base case: direct prerequisite
needs_first_(Skill, Pre, _) :-
    skill_prereq(Skill, Pre).

% Recursive case: prerequisite of a prerequisite
needs_first_(Skill, Pre, Visited) :-
    skill_prereq(Skill, Mid),
    \+ memberchk(Mid, Visited),
    needs_first_(Mid, Pre, [Mid|Visited]).


% =====================================================================
% 3. all_prereqs(Skill, List) - full prerequisite chain, no duplicates
% =====================================================================
all_prereqs(Skill, List) :-
    (   setof(P, needs_first(Skill, P), List)
    ->  true
    ;   List = []
    ).


% =====================================================================
% 4. learning_path(Skill, Path)
%    Correct learning order: fundamentals first, Skill itself last.
%    Note: use it after check_prereqs succeeds (i.e. no cycles).
% =====================================================================
learning_path(Skill, Path) :-
    order_(Skill, [], Path).

order_(Skill, Acc, Acc) :-
    memberchk(Skill, Acc), !.
order_(Skill, Acc0, Acc) :-
    findall(P, skill_prereq(Skill, P), Ps),
    foldl(order_, Ps, Acc0, Acc1),
    append(Acc1, [Skill], Acc).


% =====================================================================
% 5. job_learning_path(Job, Path)
%    Everything needed to qualify for a job: its required skills
%    plus all of their prerequisites, in learning order.
% =====================================================================
job_learning_path(Job, Path) :-
    findall(S, required(Job, S), Reqs),
    foldl(order_, Reqs, [], Path).


% =====================================================================
% 6. CYCLE DETECTION & VALIDATION
% =====================================================================

% A skill that depends on itself (directly or indirectly)
in_cycle(Skill) :-
    needs_first(Skill, Skill).

% A skill used in the prerequisite tree but missing from known_skill/1
unknown_skill(S) :-
    ( skill_prereq(S, _) ; skill_prereq(_, S) ),
    \+ known_skill(S).

check_prereqs :-
    write('-----------------------------------------------------'), nl,
    write(' [INFO] Validating Prerequisites Tree...'), nl,

    findall(S, (skill_prereq(S, _), in_cycle(S)), Cs0),
    sort(Cs0, Cycles),

    findall(S, unknown_skill(S), Us0),
    sort(Us0, Unknown),

    aggregate_all(count, skill_prereq(_, _), N),

    (   Cycles == []
    ->  write(' [OK] No circular dependencies found.'), nl
    ;   format(' [FAIL] Circular dependency in: ~w~n', [Cycles])
    ),

    (   Unknown == []
    ->  write(' [OK] All skills exist in known_skill/1.'), nl
    ;   format(' [WARN] Not in known_skill/1: ~w~n', [Unknown])
    ),

    format(' [INFO] Total prerequisite links: ~w~n', [N]),
    write('-----------------------------------------------------'), nl,

    Cycles == [],
    Unknown == [].



