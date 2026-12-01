"""Scraper for official UMich College of Engineering Bulletin course pages.

Extracts all courses, titles, credit hours, Advisory Prerequisites, and
Enforced Prerequisites from `https://bulletin.engin.umich.edu/courses/{slug}/`.
"""

from __future__ import annotations

import re

from bs4 import BeautifulSoup
import httpx

from umflow.models import RawBulletinCourse, normalize_course_code
from umflow.storage.store import DataStore

BULLETIN_BASE_URL = "https://bulletin.engin.umich.edu/courses"

BROWSER_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (X11; Linux x86_64; rv:128.0) Gecko/20100101 Firefox/128.0"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.5",
}

# Matches e.g. "EECS 281. Data Structures and Algorithms" or "TCHNCLCM 300. Technical Communication"
_HEADER_RE = re.compile(
    r"^\s*([A-Z]{2,10})\s+(\d{3}[A-Z]?)\.?\s*(.*)$"
)

# Extracts credit string like "(4 credits)" or "(1-4 credits)" or "(3-4 credits)"
_CREDITS_RE = re.compile(
    r"\((\d+(?:\s*[-–]\s*\d+)?)\s+credits?\)\.?", re.IGNORECASE
)

_ADV_MARKER_RE = re.compile(r"Advisory\s+Prerequisite(?:s)?\s*:\s*", re.IGNORECASE)
_ENF_MARKER_RE = re.compile(r"Enforced\s+Prerequisite(?:s)?\s*:\s*", re.IGNORECASE)
_EXCL_MARKER_RE = re.compile(r"Credit\s+Exclusions?\s*:\s*", re.IGNORECASE)


def _clean_ws(text: str) -> str:
    text = text.replace("\xa0", " ").replace("\u201c", '"').replace("\u201d", '"')
    text = text.replace("\u2018", "'").replace("\u2019", "'").replace("\u2013", "-")
    return re.sub(r"\s+", " ", text).strip()


def parse_bulletin_html(
    html: str, default_subject: str | None = None, source_slug: str = ""
) -> list[RawBulletinCourse]:
    """Parse all course entries from a CoE Bulletin HTML page."""
    soup = BeautifulSoup(html, "html.parser")
    courses: dict[str, RawBulletinCourse] = {}

    for p in soup.find_all("p"):
        strong = p.find("strong")
        if not strong:
            continue

        # Ensure the <strong> starts the paragraph (ignore inline bold mid-description)
        first_text = _clean_ws(p.get_text(" ", strip=True))
        strong_text = _clean_ws(strong.get_text(" ", strip=True))
        if not strong_text or not first_text.startswith(strong_text):
            continue

        m_hdr = _HEADER_RE.match(strong_text)
        if not m_hdr:
            continue

        subject, number, title = m_hdr.group(1), m_hdr.group(2), m_hdr.group(3).strip()
        # Normalize TCHNCLCM aliases if bulletin uses "TC 300" on techcomm page
        if default_subject and subject in ("TC", "TECHCOMM") and default_subject == "TCHNCLCM":
            subject = "TCHNCLCM"

        code = normalize_course_code(f"{subject} {number}")
        body_text = _clean_ws(first_text[len(strong_text) :])
        # Remove trailing "CourseProfile (ATLAS)" link text
        body_text = re.sub(r"\s*CourseProfile\s*\(ATLAS\)\s*$", "", body_text, flags=re.I)

        # Split header metadata (prereqs + credits) from narrative description
        credits_text = ""
        meta_block = body_text
        description = ""
        m_cred = _CREDITS_RE.search(body_text)
        if m_cred:
            credits_text = re.sub(r"\s+", "", m_cred.group(1))
            meta_block = body_text[: m_cred.start()].strip()
            description = body_text[m_cred.end() :].strip()

        advisory_raw, enforced_raw = _extract_prereq_sections(meta_block)

        courses[code] = RawBulletinCourse(
            code=code,
            title=title.rstrip("."),
            credits_text=credits_text,
            advisory_raw=advisory_raw,
            enforced_raw=enforced_raw,
            description=description,
            source_slug=source_slug,
        )

    return list(courses.values())


def _extract_prereq_sections(meta_block: str) -> tuple[str, str]:
    """Split a course metadata header into (advisory_raw, enforced_raw)."""
    if not meta_block:
        return "", ""

    # Strip "Credit Exclusions: ..." tail from metadata before splitting
    m_excl = _EXCL_MARKER_RE.search(meta_block)
    if m_excl:
        meta_block = meta_block[: m_excl.start()].strip()

    m_adv = _ADV_MARKER_RE.search(meta_block)
    m_enf = _ENF_MARKER_RE.search(meta_block)

    advisory = ""
    enforced = ""

    if m_adv and m_enf:
        if m_adv.start() < m_enf.start():
            advisory = meta_block[m_adv.end() : m_enf.start()].strip()
            enforced = meta_block[m_enf.end() :].strip()
        else:
            enforced = meta_block[m_enf.end() : m_adv.start()].strip()
            advisory = meta_block[m_adv.end() :].strip()
    elif m_enf:
        enforced = meta_block[m_enf.end() :].strip()
    elif m_adv:
        advisory = meta_block[m_adv.end() :].strip()
    else:
        # Some pages (e.g., robotics/older entries) use generic "Prerequisite:"
        m_gen = re.search(r"Prerequisite(?:s)?\s*:\s*", meta_block, re.IGNORECASE)
        if m_gen:
            enforced = meta_block[m_gen.end() :].strip()

    return advisory.strip(" ."), enforced.strip(" .")


class BulletinScraper:
    """Fetches and persistently stores CoE Bulletin course pages."""

    def __init__(
        self,
        store: DataStore,
        http_client: httpx.Client | None = None,
    ) -> None:
        self.store = store
        self._client = http_client or httpx.Client(
            headers=BROWSER_HEADERS, follow_redirects=True, timeout=25.0
        )
        self._owns_client = http_client is None
        self.pages_fetched: int = 0

    def close(self) -> None:
        if self._owns_client:
            self._client.close()

    def __enter__(self) -> BulletinScraper:
        return self

    def __exit__(self, *args: object) -> None:
        self.close()

    def sync_slug(
        self,
        slug: str,
        default_subject: str | None = None,
        refresh: bool = False,
    ) -> int:
        """Fetch and persist all courses from a CoE Bulletin page (fetch-once)."""
        if not refresh and self.store.has_bulletin_slug(slug):
            meta = self.store.get_meta().get("bulletin_slugs", {}).get(slug, {})
            return int(meta.get("count", 0))

        url = f"{BULLETIN_BASE_URL}/{slug}/"
        resp = self._client.get(url)
        resp.raise_for_status()
        self.pages_fetched += 1

        courses = parse_bulletin_html(
            resp.text, default_subject=default_subject, source_slug=slug
        )
        self.store.save_bulletin_slug_courses(slug, courses)
        return len(courses)
