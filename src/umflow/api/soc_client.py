"""UMich UMScheduleOfClasses API client with OAuth2, rate limiting, and fetch-once storage."""

from __future__ import annotations

import base64
from collections import deque
import os
import threading
import time
from typing import Any

from dotenv import load_dotenv
import httpx

from umflow.models import TermInfo, normalize_course_code, split_course_code
from umflow.storage.store import DataStore

TOKEN_URL = "https://gw.api.it.umich.edu/um/oauth2/token"
SOC_BASE_URL = "https://gw.api.it.umich.edu/um/Curriculum/SOC"
SOC_SCOPE = "umscheduleofclasses"


def _ensure_list(value: Any) -> list[Any]:
    """Normalize PeopleSoft XML-to-JSON fields that collapse 1-item arrays into dicts."""
    if value is None or value == "":
        return []
    if isinstance(value, list):
        return value
    return [value]


def parse_soc_course_descr(raw_text: str) -> dict[str, str]:
    """Split a `getSOCCourseDescr` string into full official title and paragraph description.

    UMich MPathways formats `CourseDescr` as:
        "Full Official Title --- Full catalog paragraph description..."
    """
    cleaned = " ".join((raw_text or "").split()).strip()
    if not cleaned:
        return {"title": "", "description": "", "raw": ""}
    if " --- " in cleaned:
        title, descr = cleaned.split(" --- ", 1)
        return {"title": title.strip(), "description": descr.strip(), "raw": cleaned}
    if "---" in cleaned:
        title, descr = cleaned.split("---", 1)
        return {"title": title.strip(), "description": descr.strip(), "raw": cleaned}
    # Some seminar/independent-study entries contain only the full title or only a paragraph
    if len(cleaned) <= 100 and "." not in cleaned[:-1]:
        return {"title": cleaned, "description": "", "raw": cleaned}
    return {"title": "", "description": cleaned, "raw": cleaned}


def extract_cross_listed_courses(
    payload: dict[str, Any] | None,
) -> tuple[str, list[str], list[int]]:
    """Extract (combined_type, course_codes, class_numbers) from a CombinedSections response.

    Only `CombinedType == 'CL'` (Cross-listing) represents true equivalent cross-listed courses;
    `UG` (Undergrad/Grad bridge) and other combined types are returned with their type tag so
    callers can exclude them from strict cross-listing equivalences.
    """
    if not isinstance(payload, dict):
        return "", [], []
    resp = payload.get("getSOCCombSctnsByNbrResponse")
    if not isinstance(resp, dict):
        return "", [], []
    ctype = str(resp.get("CombinedType", "") or "").strip().upper()
    cdescr = str(resp.get("CombinedTypeDescr", "") or "").strip().lower()
    if not ctype and "cross-list" in cdescr:
        ctype = "CL"

    items = _ensure_list(resp.get("ClassCombined"))
    codes: set[str] = set()
    class_nums: list[int] = []
    for item in items:
        if not isinstance(item, dict):
            continue
        subj = str(item.get("SubjectCode", "") or "").strip()
        cat = str(item.get("CatalogNumber", "") or "").strip()
        if subj and cat:
            codes.add(normalize_course_code(f"{subj} {cat}"))
        cn = item.get("ClassNumber")
        try:
            cn_int = int(cn)
            if cn_int not in class_nums:
                class_nums.append(cn_int)
        except (TypeError, ValueError):
            pass
    return ctype, sorted(codes), class_nums


class SlidingWindowRateLimiter:
    """Thread-safe sliding-window rate limiter staying safely under API quota."""

    def __init__(self, max_requests: int = 400, window_seconds: float = 60.0) -> None:
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._timestamps: deque[float] = deque()
        self._lock = threading.Lock()

    def acquire(self) -> None:
        with self._lock:
            now = time.monotonic()
            cutoff = now - self.window_seconds
            while self._timestamps and self._timestamps[0] <= cutoff:
                self._timestamps.popleft()

            if len(self._timestamps) >= self.max_requests:
                sleep_for = (self._timestamps[0] + self.window_seconds) - now + 0.05
                if sleep_for > 0:
                    time.sleep(sleep_for)
                now = time.monotonic()
                cutoff = now - self.window_seconds
                while self._timestamps and self._timestamps[0] <= cutoff:
                    self._timestamps.popleft()

            self._timestamps.append(now)


class SOCClient:
    """OAuth 2.0 client for UMich UMScheduleOfClasses backed by persistent DataStore."""

    def __init__(
        self,
        store: DataStore,
        api_key: str | None = None,
        api_secret: str | None = None,
        max_requests_per_min: int = 450,
        http_client: httpx.Client | None = None,
    ) -> None:
        load_dotenv()
        self.store = store
        self.api_key = api_key if api_key is not None else os.getenv("UMICH_API_KEY", "")
        self.api_secret = (
            api_secret if api_secret is not None else os.getenv("UMICH_API_SECRET", "")
        )
        self.rate_limiter = SlidingWindowRateLimiter(
            max_requests=max_requests_per_min, window_seconds=60.0
        )
        self._client = http_client or httpx.Client(
            timeout=30.0,
            limits=httpx.Limits(max_connections=12, max_keepalive_connections=8),
        )
        self._owns_client = http_client is None
        self._access_token: str | None = None
        self._token_expires_at: float = 0.0
        self._token_lock = threading.Lock()
        self._stats_lock = threading.Lock()
        self.api_calls_made: int = 0

    def close(self) -> None:
        if self._owns_client:
            self._client.close()

    def __enter__(self) -> SOCClient:
        return self

    def __exit__(self, *args: object) -> None:
        self.close()

    # --- OAuth 2.0 ---

    def _get_access_token(self) -> str:
        with self._token_lock:
            now = time.monotonic()
            if self._access_token and now < self._token_expires_at - 60:
                return self._access_token

            if not self.api_key or not self.api_secret:
                raise RuntimeError(
                    "Missing UMICH_API_KEY or UMICH_API_SECRET in environment / .env"
                )

            basic = base64.b64encode(f"{self.api_key}:{self.api_secret}".encode()).decode()
            resp = self._client.post(
                TOKEN_URL,
                data={"grant_type": "client_credentials", "scope": SOC_SCOPE},
                headers={
                    "Authorization": f"Basic {basic}",
                    "Content-Type": "application/x-www-form-urlencoded",
                    "Accept": "application/json",
                },
            )
            resp.raise_for_status()
            payload = resp.json()
            self._access_token = payload["access_token"]
            expires_in = float(payload.get("expires_in", 3600))
            self._token_expires_at = now + expires_in
            return self._access_token

    def _get_json(self, path: str, max_retries: int = 4) -> dict[str, Any] | None:
        """Perform a rate-limited GET against SOC API, returning None on 404."""
        url = f"{SOC_BASE_URL}{path}"
        backoff = 1.0
        for attempt in range(max_retries):
            self.rate_limiter.acquire()
            token = self._get_access_token()
            with self._stats_lock:
                self.api_calls_made += 1
            try:
                resp = self._client.get(
                    url,
                    headers={
                        "Authorization": f"Bearer {token}",
                        "Accept": "application/json",
                    },
                )
            except (httpx.TimeoutException, httpx.TransportError):
                if attempt < max_retries - 1:
                    time.sleep(backoff)
                    backoff = min(backoff * 2, 10.0)
                    continue
                raise
            if resp.status_code == 404:
                return None
            if resp.status_code == 401 and attempt < max_retries - 1:
                with self._token_lock:
                    self._access_token = None
                continue
            if resp.status_code in (429, 500, 502, 503, 504) and attempt < max_retries - 1:
                retry_after = resp.headers.get("Retry-After")
                wait = float(retry_after) if retry_after and retry_after.isdigit() else backoff
                time.sleep(wait)
                backoff = min(backoff * 2, 10.0)
                continue
            resp.raise_for_status()
            return resp.json()
        return None

    # --- Fetch-once public API methods ---

    def get_terms(self, refresh: bool = False) -> list[TermInfo]:
        """Fetch active UMich terms (cached persistently unless refresh=True)."""
        if not refresh and self.store.has_terms():
            return self.store.get_terms()

        payload = self._get_json("/Terms") or {}
        raw_terms = _ensure_list(payload.get("getSOCTermsResponse", {}).get("Term"))
        terms = [
            TermInfo(
                term_code=str(item["TermCode"]),
                descr=str(item.get("TermDescr", "")),
                short_descr=str(item.get("TermShortDescr", "")),
                begin_date=str(item.get("TermBeginDt", "")),
                end_date=str(item.get("TermEndDt", "")),
            )
            for item in raw_terms
        ]
        # Sort chronologically by term_code ascending (e.g., 2610 FA26 before 2620 WN27)
        terms.sort(key=lambda t: t.term_code)
        self.store.save_terms(terms)
        return terms

    def get_schools(self, term_code: str, refresh: bool = False) -> list[dict[str, str]]:
        """Fetch all UMich schools active in a term (1 API call, fetch-once)."""
        if not refresh and self.store.has_schools(term_code):
            return self.store.get_schools(term_code)

        payload = self._get_json(f"/Terms/{term_code}/Schools") or {}
        raw_schools = _ensure_list(payload.get("getSOCSchoolsResponse", {}).get("School"))
        schools = [
            {
                "school_code": str(item.get("SchoolCode", "")).strip().upper(),
                "school_descr": str(item.get("SchoolDescr", "")).strip(),
            }
            for item in raw_schools
            if item.get("SchoolCode")
        ]
        schools.sort(key=lambda s: s["school_code"])
        self.store.save_schools(term_code, schools)
        return schools

    def get_subjects(
        self, term_code: str, school_code: str, refresh: bool = False
    ) -> list[dict[str, str]]:
        """Fetch all subjects offered by a school in a term (1 API call, fetch-once)."""
        if not refresh and self.store.has_school_subjects(term_code, school_code):
            return self.store.get_school_subjects(term_code, school_code)

        path = f"/Terms/{term_code}/Schools/{school_code.upper()}/Subjects"
        payload = self._get_json(path) or {}
        raw_subjs = _ensure_list(payload.get("getSOCSubjectsResponse", {}).get("Subject"))
        subjects = [
            {
                "subject_code": str(item.get("SubjectCode", "")).strip().upper(),
                "subject_descr": str(item.get("SubjectDescr", "")).strip(),
            }
            for item in raw_subjs
            if item.get("SubjectCode")
        ]
        subjects.sort(key=lambda s: s["subject_code"])
        self.store.save_school_subjects(term_code, school_code, subjects)
        return subjects

    def get_subject_catalog(
        self,
        term_code: str,
        school_code: str,
        subject_code: str,
        refresh: bool = False,
    ) -> list[dict[str, Any]]:
        """Fetch all catalog numbers offered for a subject in a term (1 API call)."""
        if not refresh and self.store.has_subject_catalog(term_code, school_code, subject_code):
            cached = self.store.get_subject_catalog(term_code, school_code, subject_code)
            return cached if cached is not None else []

        path = (
            f"/Terms/{term_code}/Schools/{school_code.upper()}"
            f"/Subjects/{subject_code.upper()}/CatalogNbrs"
        )
        payload = self._get_json(path) or {}
        raw_classes = _ensure_list(
            payload.get("getSOCCtlgNbrsResponse", {}).get("ClassOffered")
        )
        normalized = [
            {
                "catalog_number": str(item.get("CatalogNumber", "")).strip(),
                "short_title": str(item.get("CourseDescr", "")).strip(),
            }
            for item in raw_classes
            if item.get("CatalogNumber") is not None
        ]
        self.store.save_subject_catalog(term_code, school_code, subject_code, normalized)
        return normalized

    def get_course_section_summary(
        self,
        term_code: str,
        school_code: str,
        course_code: str,
        refresh: bool = False,
    ) -> dict[str, Any]:
        """Fetch and persist credit hours & offering summary for a specific course/term."""
        norm = normalize_course_code(course_code)
        if not refresh and self.store.has_course_section_summary(term_code, norm):
            cached = self.store.get_course_section_summary(term_code, norm)
            return cached if cached is not None else {}

        subject, catalog_nbr = split_course_code(norm)
        path = (
            f"/Terms/{term_code}/Schools/{school_code.upper()}"
            f"/Subjects/{subject}/CatalogNbrs/{catalog_nbr}/Sections"
        )
        payload = self._get_json(path)
        if not payload:
            summary = {"offered": False, "credits": "", "sections": 0, "open_sections": 0}
            self.store.save_course_section_summary(term_code, norm, summary)
            return summary

        sections = _ensure_list(payload.get("getSOCSectionsResponse", {}).get("Section"))
        credit_values: list[str] = []
        open_count = 0
        combined_class_numbers: list[int] = []
        seen_comb_keys: set[tuple[str, str]] = set()
        for sec in sections:
            ch = sec.get("CreditHours")
            if ch not in (None, "", 0, "0"):
                ch_str = str(ch).strip()
                if ch_str not in credit_values:
                    credit_values.append(ch_str)
            if str(sec.get("EnrollmentStatus", "")).lower() == "open":
                open_count += 1
            if str(sec.get("CombinedSectionID", "") or "").strip():
                sec_type = str(sec.get("SectionType", "") or "").upper()
                topic = str(sec.get("ClassTopic", "") or "").strip().lower()
                # Skip secondary DIS/LAB duplicates when primary LEC/SEM already captured for same topic
                if sec_type in ("DIS", "LAB") and (
                    ("LEC", topic) in seen_comb_keys or ("SEM", topic) in seen_comb_keys
                ):
                    continue
                comb_key = (sec_type, topic)
                if comb_key in seen_comb_keys:
                    continue
                seen_comb_keys.add(comb_key)
                cn = sec.get("ClassNumber")
                try:
                    cn_int = int(cn)
                    if cn_int not in combined_class_numbers:
                        combined_class_numbers.append(cn_int)
                except (TypeError, ValueError):
                    pass

        # Compute enrollment scale from primary sections only (avoid double-counting DIS/LAB)
        lec_secs = [s for s in sections if str(s.get("SectionType", "")).upper() == "LEC"]
        if lec_secs:
            primary_secs = lec_secs
        else:
            sem_secs = [
                s
                for s in sections
                if str(s.get("SectionType", "")).upper() in ("SEM", "REC", "IND")
            ]
            primary_secs = sem_secs if sem_secs else sections

        def _safe_int(val: Any) -> int:
            try:
                return int(val)
            except (TypeError, ValueError):
                return 0

        enrollment_capacity = sum(_safe_int(s.get("EnrollmentCapacity")) for s in primary_secs)
        enrollment_total = sum(_safe_int(s.get("EnrollmentTotal")) for s in primary_secs)
        wait_total = sum(_safe_int(s.get("WaitTotal")) for s in primary_secs)

        # Prefer non-zero lecture credits; if range, format cleanly
        credits = ""
        if len(credit_values) == 1:
            credits = credit_values[0]
        elif len(credit_values) > 1:
            try:
                nums = sorted(set(credit_values), key=lambda x: float(x.split("-")[0]))
                credits = f"{nums[0]}-{nums[-1]}" if len(nums) > 1 else nums[0]
            except ValueError:
                credits = credit_values[0]

        summary = {
            "offered": len(sections) > 0,
            "credits": credits,
            "sections": len(sections),
            "open_sections": open_count,
            "lecture_sections": len(primary_secs),
            "enrollment_capacity": enrollment_capacity,
            "enrollment_total": enrollment_total,
            "wait_total": wait_total,
            "combined_class_numbers": combined_class_numbers,
        }
        self.store.save_course_section_summary(term_code, norm, summary)
        return summary

    def get_combined_sections(
        self, term_code: str, class_number: int | str
    ) -> dict[str, Any] | None:
        """Fetch official combined/cross-listed section group for a specific ClassNumber."""
        return self._get_json(f"/Terms/{term_code}/Classes/{class_number}/CombinedSections")

    def discover_course_cross_listings(
        self,
        term_code: str,
        school_code: str,
        course_code: str,
        seen_class_numbers: set[tuple[str, int]] | None = None,
        seen_lock: threading.Lock | None = None,
        refresh: bool = False,
    ) -> list[str]:
        """Discover official M-Pathways `CombinedType == 'CL'` cross-listings for a course."""
        norm = normalize_course_code(course_code)
        if not refresh and self.store.has_cross_listing_checked(norm):
            return self.store.get_cross_listings(norm)

        summary = self.store.get_course_section_summary(term_code, norm)
        if summary is None or "combined_class_numbers" not in summary or refresh:
            summary = self.get_course_section_summary(
                term_code, school_code, norm, refresh=True
            )

        raw_cns = summary.get("combined_class_numbers") or []
        peers: set[str] = set()
        for cn in raw_cns:
            try:
                cn_int = int(cn)
            except (TypeError, ValueError):
                continue
            key = (str(term_code), cn_int)
            if seen_class_numbers is not None:
                if seen_lock is not None:
                    with seen_lock:
                        if key in seen_class_numbers:
                            continue
                        seen_class_numbers.add(key)
                else:
                    if key in seen_class_numbers:
                        continue
                    seen_class_numbers.add(key)

            payload = self.get_combined_sections(term_code, cn_int)
            ctype, group_codes, group_cns = extract_cross_listed_courses(payload)
            if seen_class_numbers is not None and group_cns:
                if seen_lock is not None:
                    with seen_lock:
                        for gcn in group_cns:
                            seen_class_numbers.add((str(term_code), gcn))
                else:
                    for gcn in group_cns:
                        seen_class_numbers.add((str(term_code), gcn))

            if ctype == "CL" and len(group_codes) >= 2:
                self.store.merge_cross_listing_group(group_codes)
                for gc in group_codes:
                    if gc != norm:
                        peers.add(gc)

        self.store.save_cross_listing(norm, sorted(peers))
        return self.store.get_cross_listings(norm)

    def get_course_description(
        self,
        term_code: str,
        school_code: str,
        course_code: str,
        refresh: bool = False,
    ) -> dict[str, str]:
        """Fetch official full MPathways title & paragraph description via `getSOCCourseDescr`."""
        norm = normalize_course_code(course_code)
        if not refresh and self.store.has_course_description(norm):
            cached = self.store.get_course_description(norm)
            return cached if cached is not None else {"title": "", "description": "", "raw": ""}

        subject, catalog_nbr = split_course_code(norm)
        path = (
            f"/Terms/{term_code}/Schools/{school_code.upper()}"
            f"/Subjects/{subject}/CatalogNbrs/{catalog_nbr}"
        )
        payload = self._get_json(path)
        raw_descr = ""
        if isinstance(payload, dict):
            resp_obj = payload.get("getSOCCourseDescrResponse")
            if isinstance(resp_obj, dict):
                raw_descr = str(resp_obj.get("CourseDescr", "") or "")
            elif "CourseDescr" in payload:
                raw_descr = str(payload.get("CourseDescr", "") or "")

        parsed = parse_soc_course_descr(raw_descr)
        self.store.save_course_description(norm, parsed)
        return parsed
