"""Parser for UMich Atlas saved HTML pages (course profiles and major profiles)."""

from __future__ import annotations

import json
import re
from typing import Any

from bs4 import BeautifulSoup

from umflow.models import normalize_course_code

# Official UMich Atlas major URL slugs mapped to umflow program keys
ATLAS_MAJOR_SLUGS: dict[str, str] = {
    "ce": "computer-engineering-bse",
    "cs_lsa": "computer-science-bs",
    "cs_eng": "computer-science-bse",
    "ds_lsa": "data-science-bs",
    "ee": "electrical-engineering-bse",
    "math": "mathematics-bs",
    "econ": "economics-bs",
    "si": "information-bsi",
    "ross_bba": "business-administration-bba",
}

_COURSE_CODE_RE = re.compile(r"\b([A-Z]{2,8})\s*(\d{3}[A-Z]?)\b")


def parse_atlas_course_json(data: dict[str, Any]) -> tuple[str, dict[str, Any]] | None:
    """Extract normalized AtlasStats from Atlas's `#cached-course-data` JSON payload."""
    codes = data.get("course_codes") or []
    if not codes:
        return None
    code = normalize_course_code(str(codes[0]))

    out: dict[str, Any] = {"source": "UMich Atlas"}

    grades = data.get("grades") or {}
    med = grades.get("median_grade")
    if isinstance(med, list) and med:
        out["median_grade"] = str(med[0]).strip()
    elif isinstance(med, str) and med.strip():
        out["median_grade"] = med.strip()

    w_rate = grades.get("withdraw_rate")
    if isinstance(w_rate, (int, float)):
        out["withdraw_rate"] = round(float(w_rate), 2)

    evals = (data.get("eval_summary") or {}).get("responses") or {}
    mapping = {
        "q4": "desire_to_take_pct",
        "q891": "workload_pct",
        "q1631": "understanding_pct",
        "q1632": "increased_interest_pct",
        "q1633": "expectations_pct",
    }
    for qid, field_name in mapping.items():
        val = evals.get(qid)
        if isinstance(val, (int, float)):
            out[field_name] = round(float(val))

    if isinstance(data.get("yearly_enrollment"), (int, float)):
        out["yearly_enrollment"] = int(round(float(data["yearly_enrollment"])))
    if isinstance(data.get("totalenrollment"), (int, float)):
        out["total_students"] = int(round(float(data["totalenrollment"])))

    return code, out


def parse_atlas_html(html: str, major_key: str | None = None) -> dict[str, dict[str, Any]]:
    """Parse a saved UMich Atlas course or major profile HTML page into AtlasStats entries."""
    soup = BeautifulSoup(html, "html.parser")
    results: dict[str, dict[str, Any]] = {}

    # 1. Course profile page: `<script id="cached-course-data">` + `<script id="course-props-data">`
    course_script = soup.find("script", id="cached-course-data")
    props_script = soup.find("script", id="course-props-data")
    if course_script and course_script.string:
        try:
            payload = json.loads(course_script.string)
            parsed = parse_atlas_course_json(payload)
            if parsed:
                code, stats = parsed
                if props_script and props_script.string:
                    try:
                        props_list = json.loads(props_script.string)
                        if isinstance(props_list, list) and props_list:
                            # Pick the most recent term entry
                            latest = props_list[-1]
                            if isinstance(latest, dict):
                                if latest.get("title"):
                                    stats["title"] = str(latest["title"]).strip()
                                if latest.get("description"):
                                    stats["description"] = str(latest["description"]).strip()
                                if latest.get("enforced_prereqs"):
                                    stats["enforced_raw"] = str(latest["enforced_prereqs"]).strip()
                                if latest.get("advisory_prereqs"):
                                    stats["advisory_raw"] = str(latest["advisory_prereqs"]).strip()
                                cr_min = latest.get("credits_min") or latest.get("min_credits")
                                cr_max = latest.get("credits_max") or latest.get("max_credits")
                                if cr_min is not None:
                                    stats["credits"] = (
                                        f"{cr_min}-{cr_max}"
                                        if cr_max is not None and str(cr_max) != str(cr_min)
                                        else str(cr_min)
                                    )
                    except json.JSONDecodeError:
                        pass
                results[code] = stats
                return results
        except json.JSONDecodeError:
            pass

    # 2. Major profile page: scan `<script type="application/json">` blobs for common courses
    inferred_major = major_key
    if not inferred_major:
        title_text = (soup.title.string or "").lower() if soup.title else ""
        for pkey, slug in ATLAS_MAJOR_SLUGS.items():
            label_words = slug.replace("-", " ")
            if label_words in title_text:
                inferred_major = pkey
                break

    if inferred_major:
        # 2a. Rendered DOM cards (`div.completion-rate` from saved major profile HTML)
        for div in soup.select("div.completion-rate"):
            link = div.select_one("a.course-card-code")
            if not link:
                continue
            code_txt = " ".join(link.get_text(" ", strip=True).split())
            m_code = _COURSE_CODE_RE.search(code_txt.upper())
            if not m_code:
                continue
            pct_el = div.select_one(".course-card-percentage-students")
            pct_txt = pct_el.get_text(" ", strip=True) if pct_el else div.get_text(" ", strip=True)
            m_pct = re.search(r"(\d+(?:\.\d+)?)\s*%", pct_txt)
            if not m_pct:
                continue
            code = normalize_course_code(f"{m_code.group(1)} {m_code.group(2)}")
            entry = results.setdefault(code, {"source": "UMich Atlas"})
            mp = entry.setdefault("major_take_pct", {})
            mp[inferred_major] = int(round(float(m_pct.group(1))))

        # 2b. Embedded JSON blobs fallback
        for script in soup.find_all("script", attrs={"type": "application/json"}):
            if not script.string:
                continue
            try:
                blob = json.loads(script.string)
            except json.JSONDecodeError:
                continue
            _extract_major_courses_from_blob(blob, inferred_major, results)

    return results


def _extract_major_courses_from_blob(
    node: Any, major_key: str, out: dict[str, dict[str, Any]]
) -> None:
    """Recursively find Atlas major-page course frequency entries (`{name, value, url: '/courses/...'}`)."""
    if isinstance(node, list):
        for item in node:
            _extract_major_courses_from_blob(item, major_key, out)
        return
    if not isinstance(node, dict):
        return

    url = str(node.get("url", ""))
    name = str(node.get("name", ""))
    val = node.get("value")
    if "/courses/" in url and isinstance(val, (int, float)) and 0 < val <= 1.0:
        m = _COURSE_CODE_RE.search(name.upper())
        if m:
            code = normalize_course_code(f"{m.group(1)} {m.group(2)}")
            pct = int(round(float(val) * 100))
            entry = out.setdefault(code, {"source": "UMich Atlas"})
            mp = entry.setdefault("major_take_pct", {})
            mp[major_key] = pct
            return

    for v in node.values():
        if isinstance(v, (dict, list)):
            _extract_major_courses_from_blob(v, major_key, out)


def compare_atlas_prereqs(
    catalog_courses: dict[str, Any],
    atlas_entries: dict[str, dict[str, Any]],
) -> dict[str, Any]:
    """Cross-check UMich Atlas `#course-props-data` prerequisites against stored catalog records.

    Compares parsed enforced prerequisite course sets between Atlas (MPathways live) and
    Bulletin/supplemental records in `catalog_courses`.
    """
    from umflow.parser.prereq_parser import parse_prerequisite

    matches: list[dict[str, Any]] = []
    discrepancies: list[dict[str, Any]] = []
    newly_enriched: list[dict[str, Any]] = []
    skipped_no_atlas_prereqs = 0

    for raw_code, stats in sorted(atlas_entries.items()):
        if not isinstance(stats, dict):
            continue
        code = normalize_course_code(raw_code)
        atlas_enf_raw = str(stats.get("enforced_raw", "") or "").strip()
        atlas_adv_raw = str(stats.get("advisory_raw", "") or "").strip()
        if not atlas_enf_raw and not atlas_adv_raw:
            skipped_no_atlas_prereqs += 1
            continue

        rec = catalog_courses.get(code)
        bul_enf_raw = str(getattr(rec, "enforced_raw", "") or "").strip() if rec else ""
        atlas_parsed = parse_prerequisite(atlas_enf_raw)
        bul_parsed = parse_prerequisite(bul_enf_raw)

        atlas_codes = atlas_parsed.expr.referenced_courses() if atlas_parsed.expr else set()
        bul_codes = bul_parsed.expr.referenced_courses() if bul_parsed.expr else set()

        # Drop self-references (e.g. "EECS 280 (C or better)" sometimes self-mentions)
        atlas_codes.discard(code)
        bul_codes.discard(code)

        if not bul_enf_raw and atlas_enf_raw:
            newly_enriched.append(
                {
                    "code": code,
                    "atlas_raw": atlas_enf_raw,
                    "atlas_parsed": atlas_parsed.expr.format_human() if atlas_parsed.expr else "",
                    "atlas_courses": sorted(atlas_codes),
                }
            )
            continue

        if atlas_codes == bul_codes:
            matches.append(
                {
                    "code": code,
                    "bulletin_raw": bul_enf_raw,
                    "atlas_raw": atlas_enf_raw,
                    "courses": sorted(atlas_codes),
                }
            )
        else:
            discrepancies.append(
                {
                    "code": code,
                    "bulletin_raw": bul_enf_raw,
                    "atlas_raw": atlas_enf_raw,
                    "bulletin_parsed": bul_parsed.expr.format_human() if bul_parsed.expr else "None",
                    "atlas_parsed": atlas_parsed.expr.format_human() if atlas_parsed.expr else "None",
                    "only_in_bulletin": sorted(bul_codes - atlas_codes),
                    "only_in_atlas": sorted(atlas_codes - bul_codes),
                }
            )

    return {
        "checked": len(matches) + len(discrepancies) + len(newly_enriched),
        "skipped_no_atlas_prereqs": skipped_no_atlas_prereqs,
        "matches": matches,
        "discrepancies": discrepancies,
        "newly_enriched": newly_enriched,
    }
