# Explainable ATS

A resume screening and career matching app that explains every result: which skills matched, which are missing, and what to learn next.

## Features

- Reads CVs in PDF, DOCX or TXT, or pasted text
- Extracts technical skills using a keyword and alias dictionary
- Ranks 15 tech roles with a SWI-Prolog rule engine
- Shows matched and missing skills for each role
- Suggests a learning path ordered by prerequisites
- Checks the knowledge base for circular or unknown prerequisites
- Exports the match report as JSON

## How scoring works

`score = 70% × required skills matched + 30% × optional skills matched`

| Score | Decision |
|---|---|
| 70 and above | Accepted |
| 40 to below 70 | Close match |
| Below 40 | Rejected |

## Getting started

Requirements: Python 3.10+ and [SWI-Prolog](https://www.swi-prolog.org/Download.html) (`swipl` must be on your PATH).

```bash
pip install -r requirements.txt
streamlit run app.py
```

Try it with `samples/sample_cv.txt`.

## Tests

```bash
swipl -g run_tests -t halt tests.pl
swipl -g run_tests -t halt matching_tests.pl
```

## Project structure

| File | Purpose |
|---|---|
| `app.py` | Streamlit interface |
| `parser.py` | CV text and skill extraction |
| `prolog_bridge.py` | Connects Python to SWI-Prolog |
| `jobs.pl` | Roles and skills |
| `matching.pl` | Skill matching rules |
| `scoring.pl` | Scoring, decisions and ranking |
| `prereqs.pl` | Prerequisites and learning paths |

## Limitations

- Skill detection is keyword based, so it does not measure experience level and can misread context.
- Scanned (image-only) PDFs are not supported.
- This is an educational project and should not be used for real hiring decisions.

## Team

Walaa Elabasy & Team
