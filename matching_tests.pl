% ==========================================
% Explainable ATS - Matching Engine Tests
% Run: swipl -g "run_tests" -t halt matching_tests.pl
% ==========================================

:- ensure_loaded('matching.pl').

:- begin_tests(ats_matching).

test(matched_required_full) :-
    matched_required(ai_engineer,
        [python, machine_learning, deep_learning], M),
    msort(M, [deep_learning, machine_learning, python]).

test(matched_required_partial) :-
    matched_required(ai_engineer, [python, sql], M),
    M == [python].

test(missing_required) :-
    missing_required(ai_engineer, [python], Miss),
    msort(Miss, [deep_learning, machine_learning]).

test(missing_required_none) :-
    missing_required(data_analyst, [sql, data_analysis, excel], Miss),
    Miss == [].

test(matched_optional) :-
    matched_optional(data_analyst, [python, power_bi, git], Opt),
    msort(Opt, [power_bi, python]).

test(no_skills_matches_nothing) :-
    matched_required(backend_developer, [], M),
    M == [].

test(match_job_uses_user_skill) :-
    setup_call_cleanup(
        (
            retractall(user:user_skill(_)),
            assertz(user:user_skill(python)),
            assertz(user:user_skill(sql))
        ),
        (
            match_job(backend_developer, Matched, Missing, _),
            msort(Matched, [python, sql]),
            Missing == [django]
        ),
        retractall(user:user_skill(_))
    ).

test(matched_plus_missing_equals_required_count) :-
    forall(job(J, _),
        ( matched_required(J, [python, sql, linux], M),
          missing_required(J, [python, sql, linux], X),
          length(M, A), length(X, B),
          job_required_count(J, N),
          N =:= A + B )).

:- end_tests(ats_matching).
