"""Collect internship postings and screen them for freshman-friendly, reachable roles.

Sources:
  * SimplifyJobs' community list on GitHub (title, location, degree level only)
  * Public Greenhouse job board API (full descriptions, so requirements can be read)
"""
import html
import re
from concurrent.futures import ThreadPoolExecutor

import pandas as pd
import requests

SIMPLIFY_URL = ("https://raw.githubusercontent.com/SimplifyJobs/Summer2027-Internships/"
                "dev/.github/scripts/listings.json")
GREENHOUSE_URL = "https://boards-api.greenhouse.io/v1/boards/{}/jobs?content=true"
DEFAULT_BOARDS = ["databricks", "stripe", "robinhood", "figma", "cloudflare",
                  "verkada", "roblox", "scaleai", "pinterest", "waymo", "astranis",
                  "affirm", "doordashusa", "coinbase", "lucidmotors", "rocketlab"]

BAY_AREA = ["san francisco", "south san francisco", "oakland", "berkeley", "san jose",
            "santa clara", "sunnyvale", "mountain view", "palo alto", "menlo park",
            "redwood city", "san mateo", "foster city", "fremont", "pleasanton",
            "livermore", "dublin, ca", "san ramon", "walnut creek", "cupertino",
            "milpitas", "emeryville", "san bruno", "burlingame", "bay area"]
US_STATES = ("AL AK AZ AR CO CT DC DE FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN MS MO MT "
             "NE NV NH NJ NM NY NC ND OH OK OR PA RI SC SD TN TX UT VT VA WA WV WI WY").split()
FOREIGN = re.compile(r"\b(canada|united kingdom|uk|london|ireland|india|germany|france|"
                     r"singapore|japan|australia|mexico|brazil|poland|netherlands|israel|"
                     r"china|korea|toronto|vancouver|bengaluru|serbia|spain|sweden)\b", re.I)

INTERN = re.compile(r"\b(intern|interns|internship|co-?op)\b", re.I)
RELEVANT = re.compile(r"data|software|analy|statistic|machine learning|\bml\b|\bai\b|"
                      r"engineer|developer|quant|research|program", re.I)
OTHER_SEASON = re.compile(r"\b(spring|fall|autumn|winter)\b", re.I)
TITLE_BLOCKERS = re.compile(r"\b(ph\.?d|doctoral|master'?s|mba|senior|junior|new grad)\b", re.I)
TEXT_BLOCKERS = {
    "Asks for juniors or seniors": re.compile(
        r"(rising|current(ly)?( a| an)?)\s+(junior|senior)s?\b|junior or senior|"
        r"penultimate|final[- ]year", re.I),
    "Requires a graduate degree": re.compile(
        r"(pursuing|enrolled in|working towards?)\s+(a |an )?(master|ph\.?d|doctora|mba)"
        r"(?![^.]{0,60}bachelor)", re.I),
    "Graduation window excludes 2030": re.compile(
        r"graduat\w*(?![^.]{0,120}2030)[^.]{0,80}\b(2027|2028|2029)\b", re.I),
    "Requires completed coursework years": re.compile(
        r"(completed|finished)\s+(at least\s+)?(two|three|2|3)\s+years", re.I),
}
HOUSING = re.compile(r"(corporate|company|intern)[- ]provided housing|"
                     r"(provide|provided|offer|offers)\s+(corporate\s+)?housing|"
                     r"housing (stipend|allowance|assistance|is provided)|corporate housing", re.I)
FRESHMAN = re.compile(r"\b(freshm[ae]n|first[- ]year|all class (years|levels)|"
                      r"underclass)", re.I)


def plain_text(content: str) -> str:
    text = re.sub(r"<[^>]+>", " ", html.unescape(content or ""))
    return re.sub(r"\s+", " ", html.unescape(text)).strip()


def location_group(locations: list[str], description: str = "") -> str | None:
    """Classify a posting's locations. Returns None for roles outside the US."""
    joined = " | ".join(locations)
    lowered = joined.lower()
    if any(city in lowered for city in BAY_AREA) or re.search(r"\bSF\b", joined):
        return "Bay Area"
    if FOREIGN.search(joined) and not re.search(r"united states|\bUSA?\b", joined):
        return None
    if "remote" in lowered and not FOREIGN.search(joined):
        return "Remote"
    if re.search(r"\bCA\b|california", joined, re.I) and not re.search("canada", lowered):
        return "Other California"
    state = re.search(r",\s*(%s)\b" % "|".join(US_STATES), joined)
    if state or re.search(r"united states|\bUSA?\b|new york|seattle|chicago|austin|boston", joined):
        return ("Out of state, housing mentioned" if HOUSING.search(description)
                else "Out of state, housing not stated")
    return None


def blockers(title: str, description: str) -> list[str]:
    found = []
    if OTHER_SEASON.search(title) and "summer" not in title.lower():
        found.append("Not a summer role")
    if TITLE_BLOCKERS.search(title):
        found.append("Title targets another level")
    found += [label for label, pattern in TEXT_BLOCKERS.items() if pattern.search(description)]
    return found


def parse_simplify(items: list[dict]) -> list[dict]:
    rows = []
    for item in items:
        if not (item.get("active") and item.get("is_visible")):
            continue
        if "Summer 2027" not in item.get("terms", []):
            continue
        degrees = item.get("degrees") or []
        if degrees and not {"Bachelor's", "Associate's"} & set(degrees):
            continue
        title = item.get("title", "")
        group = location_group(item.get("locations", []))
        if group is None or not RELEVANT.search(title) or blockers(title, ""):
            continue
        rows.append({
            "company": item.get("company_name", ""), "title": title,
            "location": "; ".join(item.get("locations", [])), "group": group,
            "evidence": "Title and degree level only",
            "posted": pd.to_datetime(item.get("date_posted"), unit="s"),
            "url": item.get("url", ""), "source": "SimplifyJobs list",
        })
    return rows


def parse_greenhouse(board: str, jobs: list[dict]) -> list[dict]:
    rows = []
    for job in jobs:
        title = job.get("title", "")
        if not INTERN.search(title) or not RELEVANT.search(title):
            continue
        description = plain_text(job.get("content", ""))
        if "2027" not in title and "summer 2027" not in description.lower():
            continue
        locations = [job.get("location", {}).get("name", "")]
        group = location_group(locations, description)
        if group is None or blockers(title, description):
            continue
        rows.append({
            "company": job.get("company_name") or board.title(), "title": title,
            "location": locations[0], "group": group,
            "evidence": ("Says first-years welcome" if FRESHMAN.search(description)
                         else "Description read, no blocker found"),
            "posted": pd.to_datetime(job.get("first_published") or job.get("updated_at"),
                                     utc=True).tz_localize(None),
            "url": job.get("absolute_url", ""), "source": "Greenhouse API",
        })
    return rows


def _get_json(url: str):
    response = requests.get(url, timeout=30, headers={"User-Agent": "internship-finder"})
    response.raise_for_status()
    return response.json()


def collect(boards: list[str] = DEFAULT_BOARDS) -> tuple[pd.DataFrame, list[str]]:
    """Fetch every source. Returns the matches and the names of sources that failed."""
    tasks = {"SimplifyJobs": lambda: parse_simplify(_get_json(SIMPLIFY_URL))}
    for board in boards:
        tasks[board] = lambda b=board: parse_greenhouse(
            b, _get_json(GREENHOUSE_URL.format(b))["jobs"])
    rows, failed = [], []
    with ThreadPoolExecutor(max_workers=6) as pool:
        futures = {name: pool.submit(task) for name, task in tasks.items()}
        for name, future in futures.items():
            try:
                rows += future.result()
            except Exception:
                failed.append(name)
    frame = pd.DataFrame(rows, columns=["company", "title", "location", "group", "evidence",
                                        "posted", "url", "source"])
    # The same job often appears in both sources. Greenhouse rows carry more evidence.
    frame = frame.sort_values("source").drop_duplicates(["url"])
    key = (frame.company.str.lower() + "|" + frame.title.str.lower() + "|"
           + frame.location.str.lower())
    frame = frame[~key.duplicated()]
    return frame.sort_values("posted", ascending=False).reset_index(drop=True), failed
