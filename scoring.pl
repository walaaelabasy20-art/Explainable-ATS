% =====================================================
% EXPLAINABLE ATS - SCORING & RANKING ENGINE
% File: scoring.pl
% Depends on: jobs.pl, matching.pl
% =====================================================

:- ensure_loaded('jobs.pl').
:- ensure_loaded('matching.pl').


% =====================================================
% 1. CALCULATE JOB MATCHING SCORE
% 70% Required Skills + 30% Optional Skills
% =====================================================

job_score(Job, CandidateSkills, Score) :-

    matched_required(Job, CandidateSkills, MatchedRequired),
    matched_optional(Job, CandidateSkills, MatchedOptional),

    job_required_count(Job, RequiredCount),
    job_optional_count(Job, OptionalCount),

    length(MatchedRequired, MatchedRequiredCount),
    length(MatchedOptional, MatchedOptionalCount),

    RequiredPercentage is
        (MatchedRequiredCount / RequiredCount) * 100,

    OptionalPercentage is
        (MatchedOptionalCount / OptionalCount) * 100,

    RawScore is
        (RequiredPercentage * 0.70) +
        (OptionalPercentage * 0.30),

    Score is round(RawScore * 100) / 100.


% =====================================================
% 2. DECISION RULES
% =====================================================

decision(Score, accepted) :-
    Score >= 70.

decision(Score, close_match) :-
    Score >= 40,
    Score < 70.

decision(Score, rejected) :-
    Score < 40.


% =====================================================
% 3. COMPLETE JOB EVALUATION
% =====================================================

job_result(Job, CandidateSkills, Score, Decision) :-
    job_score(Job, CandidateSkills, Score),
    decision(Score, Decision).


% =====================================================
% 4. RANK ALL JOBS
% Sort jobs from highest score to lowest score
% =====================================================

rank_candidates(CandidateSkills, RankedJobs) :-

    findall(
        NegativeScore-result(Job, Score, Decision),

        (
            job(Job, _),
            job_result(Job, CandidateSkills, Score, Decision),
            NegativeScore is -Score
        ),

        JobsList
    ),

    keysort(JobsList, SortedJobs),

    ranked_results(SortedJobs, RankedJobs).


% =====================================================
% 5. EXTRACT SORTED RESULTS
% =====================================================

ranked_results([], []).

ranked_results(
    [_-Result | Rest],
    [Result | SortedRest]
) :-
    ranked_results(Rest, SortedRest).
