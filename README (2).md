# Freshman Internship Finder

A Streamlit app that collects Summer 2027 data and software internship postings and filters out ones a first-year student likely cannot get.

## Sources
- [SimplifyJobs Summer 2027 list](https://github.com/SimplifyJobs/Summer2027-Internships) (structured JSON)
- Greenhouse public job board API, which includes full descriptions

## What it filters
- Graduate-only, junior/senior and incompatible graduation-window roles (keyword rules)
- Location: remote, Bay Area, or out of state when the description mentions housing or a housing stipend
- Non-US roles

Results can be charted, searched and downloaded as CSV.

## Run locally
```bash
pip install -r requirements.txt
streamlit run streamlit_app.py
```
Tests: `pip install pytest && pytest`

## Limitations
The rules are keyword matches and will miss some requirements or drop some good roles. Postings from the SimplifyJobs list are screened by title and degree level only. "No blocker found" does not mean a first-year is eligible. Read each posting before applying.
