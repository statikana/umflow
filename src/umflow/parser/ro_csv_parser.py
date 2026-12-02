"""Parser for UMich Office of the Registrar Schedule of Classes CSV archives.

Parses official CSV downloads from https://ro.umich.edu/calendars/schedule-classes
(e.g. FA2024.csv, WN2025.csv, FA2025.csv, WN2026.csv, FA2026.csv, WN2027.csv) to
extract:
  - Multi-year historical offering terms per course
  - Human-readable offering cadence ("Usually Fall & Winter", "Usually Fall only", etc.)
  - Official Registrar PREREQ flag ("enforced", "advisory", "both", "none")
"""

from __future__ import annotations

import csv
from pathlib import Path
import re
from typing import Any

from umflow.models import normalize_course_code

TERM_FILENAME_RE = re.compile(r"(FA|WN|SP|SU|SS)[_-]?(\d{2,4})", re.IGNORECASE)
TERM_SEASON_ORDER = {"WN": 1, "SP": 2, "SS": 3, "SU": 4, "FA": 5}


def infer_term_badge(path: Path, row_term: str = "") -> str:
    """Infer a concise term badge like 'FA26' or 'WN27' from row text or filename."""
    for candidate in (row_term, path.stem):
        m = TERM_FILENAME_RE.search(candidate or "")
        if m:
            season = m.group(1).upper()
            yr = m.group(2)[-2:]
            return f"{season}{yr}"
        low = (candidate or "").lower()
        yr_m = re.search(r"20(\d{2})", low)
        if yr_m:
            yy = yr_m.group(1)
            if "fall" in low:
                return f"FA{yy}"
            if "winter" in low:
                return f"WN{yy}"
            if "spring/summer" in low:
                return f"SS{yy}"
            if "spring" in low:
                return f"SP{yy}"
            if "summer" in low:
                return f"SU{yy}"
    return path.stem.upper()[:8]


def _term_sort_key(badge: str) -> tuple[int, int]:
    m = re.match(r"^([A-Z]{2})(\d{2})$", badge)
    if not m:
        return (9999, 99)
    return (int(m.group(2)), TERM_SEASON_ORDER.get(m.group(1), 9))


def _normalize_prereq_flag(raw: str) -> str:
    txt = (raw or "").strip().lower()
    if not txt or txt in ("n", "no", "none", "-"):
        return "none"
    has_enf = "enf" in txt or txt == "e" or "both" in txt or txt == "b"
    has_adv = "adv" in txt or txt == "a" or "both" in txt or txt == "b"
    if has_enf and has_adv:
        return "both"
    if has_enf:
        return "enforced"
    if has_adv:
        return "advisory"
    if txt in ("y", "yes"):
        return "enforced"
    return ""


def _merge_prereq_flag(prev: str, nxt: str) -> str:
    if not prev:
        return nxt
    if not nxt or nxt == "none":
        return prev
    if prev == "none":
        return nxt
    if prev == nxt:
        return prev
    return "both"


def compute_offering_cadence(terms: list[str], all_archive_terms: set[str]) -> str:
    """Summarize multi-year offering cadence from historical term badges."""
    if not terms:
        return ""
    fall_terms = [t for t in terms if t.startswith("FA")]
    winter_terms = [t for t in terms if t.startswith("WN")]
    summer_terms = [t for t in terms if t[:2] in ("SP", "SU", "SS")]

    total_fa = sum(1 for t in all_archive_terms if t.startswith("FA"))
    total_wn = sum(1 for t in all_archive_terms if t.startswith("WN"))

    if fall_terms and winter_terms:
        if len(fall_terms) >= max(2, total_fa - 1) and len(winter_terms) >= max(2, total_wn - 1):
            return "Every Fall & Winter"
        return "Fall & Winter"
    if fall_terms and not winter_terms:
        if total_wn >= 2:
            return "Usually Fall only"
        return "Fall"
    if winter_terms and not fall_terms:
        if total_fa >= 2:
            return "Usually Winter only"
        return "Winter"
    if summer_terms:
        return "Spring / Summer only"
    return ""


def parse_ro_csv_files(csv_paths: list[Path | str]) -> dict[str, dict[str, Any]]:
    """Parse one or more UMich Registrar Schedule of Classes CSVs into per-course metadata."""
    terms_by_course: dict[str, set[str]] = {}
    prereq_by_course: dict[str, str] = {}
    title_by_course: dict[str, str] = {}
    all_archive_terms: set[str] = set()

    for raw_path in csv_paths:
        path = Path(raw_path)
        fallback_term = infer_term_badge(path)
        with path.open("r", encoding="utf-8-sig", errors="replace", newline="") as fh:
            reader = csv.DictReader(fh)
            if not reader.fieldnames:
                continue
            # Build case-insensitive stripped column lookup
            col_map = {h.strip().lower(): h for h in reader.fieldnames if h}

            def pick(row: dict[str, str], *candidates: str) -> str:
                for cand in candidates:
                    key = col_map.get(cand)
                    if key is not None:
                        val = row.get(key)
                        if val is not None and val.strip():
                            return val.strip()
                return ""

            for row in reader:
                subj = pick(row, "subject", "subj", "subject code")
                cat_num = pick(row, "catalog nbr", "cat #", "cat#", "catalog number", "catalog_nbr")
                if not subj or not cat_num:
                    continue
                # Extract clean subject token if formatted like "EECS (EECS)"
                subj_tok = subj.split("(")[0].strip().split()[0]
                code = normalize_course_code(f"{subj_tok} {cat_num}")
                row_term = pick(row, "term", "term descr")
                badge = infer_term_badge(path, row_term) if row_term else fallback_term
                all_archive_terms.add(badge)
                terms_by_course.setdefault(code, set()).add(badge)

                prereq_raw = pick(row, "prereq", "prerequisites", "requis", "enforced prereq")
                if prereq_raw:
                    flag = _normalize_prereq_flag(prereq_raw)
                    prereq_by_course[code] = _merge_prereq_flag(prereq_by_course.get(code, ""), flag)
                else:
                    prereq_by_course.setdefault(code, "none")

                title = pick(row, "course title", "title", "course descr")
                if title and len(title) > len(title_by_course.get(code, "")):
                    title_by_course[code] = title

    out: dict[str, dict[str, Any]] = {}
    for code in sorted(terms_by_course.keys()):
        sorted_terms = sorted(terms_by_course[code], key=_term_sort_key)
        out[code] = {
            "historical_terms": sorted_terms,
            "offering_cadence": compute_offering_cadence(sorted_terms, all_archive_terms),
            "prereq_flag": prereq_by_course.get(code, ""),
            "ro_title": title_by_course.get(code, ""),
        }
    return out
