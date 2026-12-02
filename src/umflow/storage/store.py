"""Persistent fetch-once JSON storage for SOC API & CoE Bulletin data.

Data stored in `data/` never expires automatically. Once fetched, all render
and inspect commands operate 100% offline unless `--refresh` is explicitly
requested.
"""

from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path
import threading
from typing import Any

from umflow.models import RawBulletinCourse, TermInfo, normalize_course_code

DEFAULT_DATA_DIR = Path("data")


class DataStore:
    """Manages persistent JSON files for UMich SOC API and CoE Bulletin data."""

    def __init__(self, data_dir: Path | str = DEFAULT_DATA_DIR) -> None:
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)

        self._terms_path = self.data_dir / "soc_terms.json"
        self._schools_path = self.data_dir / "soc_schools.json"
        self._subjects_path = self.data_dir / "soc_subjects.json"
        self._catalogs_path = self.data_dir / "soc_catalogs.json"
        self._sections_path = self.data_dir / "soc_sections.json"
        self._descriptions_path = self.data_dir / "soc_descriptions.json"
        self._cross_listings_path = self.data_dir / "soc_cross_listings.json"
        self._ro_schedule_path = self.data_dir / "ro_schedule.json"
        self._bulletin_path = self.data_dir / "bulletin_courses.json"
        self._atlas_path = self.data_dir / "atlas_stats.json"
        self._meta_path = self.data_dir / "sync_meta.json"

        self._lock = threading.Lock()

        # Optional batch buffering for high-volume syncs (avoids O(N^2) JSON rewrites)
        self._batch_mode: bool = False
        self._catalogs_cache: dict[str, list[dict[str, Any]]] | None = None
        self._sections_cache: dict[str, dict[str, Any]] | None = None
        self._descriptions_cache: dict[str, dict[str, Any]] | None = None
        self._cross_listings_cache: dict[str, list[str]] | None = None
        self._dirty_catalogs: int = 0
        self._dirty_sections: int = 0
        self._dirty_descriptions: int = 0
        self._dirty_cross_listings: int = 0

    def begin_batch(self) -> None:
        with self._lock:
            self._batch_mode = True
            if self._catalogs_cache is None:
                self._catalogs_cache = self._read_json(self._catalogs_path, {})
            if self._sections_cache is None:
                self._sections_cache = self._read_json(self._sections_path, {})
            if self._descriptions_cache is None:
                self._descriptions_cache = self._read_json(self._descriptions_path, {})
            if self._cross_listings_cache is None:
                self._cross_listings_cache = self._read_json(self._cross_listings_path, {})

    def flush(self) -> None:
        with self._lock:
            self._flush_locked()

    def _flush_locked(self) -> None:
        if self._dirty_catalogs > 0 and self._catalogs_cache is not None:
            self._write_json(self._catalogs_path, self._catalogs_cache)
            self._touch_meta("soc_catalogs", count=len(self._catalogs_cache))
            self._dirty_catalogs = 0
        if self._dirty_sections > 0 and self._sections_cache is not None:
            self._write_json(self._sections_path, self._sections_cache)
            self._touch_meta("soc_sections", count=len(self._sections_cache))
            self._dirty_sections = 0
        if self._dirty_descriptions > 0 and self._descriptions_cache is not None:
            self._write_json(self._descriptions_path, self._descriptions_cache)
            self._touch_meta("soc_descriptions", count=len(self._descriptions_cache))
            self._dirty_descriptions = 0
        if self._dirty_cross_listings > 0 and self._cross_listings_cache is not None:
            self._write_json(self._cross_listings_path, self._cross_listings_cache)
            paired = sum(1 for peers in self._cross_listings_cache.values() if peers)
            self._touch_meta("soc_cross_listings", count=paired)
            self._dirty_cross_listings = 0

    def end_batch(self) -> None:
        with self._lock:
            self._flush_locked()
            self._batch_mode = False
            self._catalogs_cache = None
            self._sections_cache = None
            self._descriptions_cache = None
            self._cross_listings_cache = None

    # --- Low-level atomic JSON helpers ---

    @staticmethod
    def _read_json(path: Path, default: Any) -> Any:
        if not path.exists():
            return default
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            return default

    @staticmethod
    def _write_json(path: Path, payload: Any) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(path.suffix + ".tmp")
        tmp.write_text(
            json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
        tmp.replace(path)

    # --- SOC Terms ---

    def has_terms(self) -> bool:
        return self._terms_path.exists() and bool(self._read_json(self._terms_path, []))

    def get_terms(self) -> list[TermInfo]:
        raw = self._read_json(self._terms_path, [])
        return [TermInfo.from_dict(item) for item in raw]

    def save_terms(self, terms: list[TermInfo]) -> None:
        self._write_json(self._terms_path, [t.to_dict() for t in terms])
        self._touch_meta("soc_terms", count=len(terms))

    # --- SOC Schools & Subjects (full university discovery) ---

    def has_schools(self, term_code: str) -> bool:
        data = self._read_json(self._schools_path, {})
        return str(term_code) in data

    def get_schools(self, term_code: str) -> list[dict[str, str]]:
        data = self._read_json(self._schools_path, {})
        return list(data.get(str(term_code), []))

    def get_all_schools_map(self) -> dict[str, str]:
        """Return {school_code: school_descr} across all stored terms."""
        data = self._read_json(self._schools_path, {})
        out: dict[str, str] = {}
        for schools in data.values():
            for item in schools:
                code = str(item.get("school_code", "")).upper()
                descr = str(item.get("school_descr", "")).strip()
                if code and descr:
                    out[code] = descr
        return out

    def save_schools(self, term_code: str, schools: list[dict[str, str]]) -> None:
        data = self._read_json(self._schools_path, {})
        data[str(term_code)] = schools
        self._write_json(self._schools_path, data)
        self._touch_meta("soc_schools", count=sum(len(v) for v in data.values()))

    def _school_subjects_key(self, term_code: str, school_code: str) -> str:
        return f"{term_code}:{school_code.upper()}"

    def has_school_subjects(self, term_code: str, school_code: str) -> bool:
        data = self._read_json(self._subjects_path, {})
        return self._school_subjects_key(term_code, school_code) in data

    def get_school_subjects(self, term_code: str, school_code: str) -> list[dict[str, str]]:
        data = self._read_json(self._subjects_path, {})
        return list(data.get(self._school_subjects_key(term_code, school_code), []))

    def get_all_school_subjects(self) -> dict[str, list[dict[str, str]]]:
        return self._read_json(self._subjects_path, {})

    def save_school_subjects(
        self, term_code: str, school_code: str, subjects: list[dict[str, str]]
    ) -> None:
        data = self._read_json(self._subjects_path, {})
        data[self._school_subjects_key(term_code, school_code)] = subjects
        self._write_json(self._subjects_path, data)
        self._touch_meta("soc_subjects", count=len(data))

    # --- SOC Subject Catalogs (CatalogNbrs per term+school+subject) ---

    def _catalog_key(self, term_code: str, school_code: str, subject_code: str) -> str:
        return f"{term_code}:{school_code.upper()}:{subject_code.upper()}"

    def _catalogs_data(self) -> dict[str, list[dict[str, Any]]]:
        if self._batch_mode and self._catalogs_cache is not None:
            return self._catalogs_cache
        return self._read_json(self._catalogs_path, {})

    def has_subject_catalog(self, term_code: str, school_code: str, subject_code: str) -> bool:
        data = self._catalogs_data()
        return self._catalog_key(term_code, school_code, subject_code) in data

    def get_subject_catalog(
        self, term_code: str, school_code: str, subject_code: str
    ) -> list[dict[str, Any]] | None:
        data = self._catalogs_data()
        return data.get(self._catalog_key(term_code, school_code, subject_code))

    def get_all_subject_catalogs(self) -> dict[str, list[dict[str, Any]]]:
        return dict(self._catalogs_data())

    def save_subject_catalog(
        self,
        term_code: str,
        school_code: str,
        subject_code: str,
        courses: list[dict[str, Any]],
    ) -> None:
        key = self._catalog_key(term_code, school_code, subject_code)
        if self._batch_mode and self._catalogs_cache is not None:
            self._catalogs_cache[key] = courses
            self._dirty_catalogs += 1
            if self._dirty_catalogs >= 25:
                self.flush()
            return
        data = self._read_json(self._catalogs_path, {})
        data[key] = courses
        self._write_json(self._catalogs_path, data)
        self._touch_meta("soc_catalogs", count=len(data))

    # --- SOC Course Sections / Credits ---

    def _section_key(self, term_code: str, course_code: str) -> str:
        return f"{term_code}:{normalize_course_code(course_code)}"

    def _sections_data(self) -> dict[str, dict[str, Any]]:
        if self._batch_mode and self._sections_cache is not None:
            return self._sections_cache
        return self._read_json(self._sections_path, {})

    def has_course_section_summary(self, term_code: str, course_code: str) -> bool:
        key = self._section_key(term_code, course_code)
        with self._lock:
            if self._batch_mode and self._sections_cache is not None:
                return key in self._sections_cache
        return key in self._read_json(self._sections_path, {})

    def get_course_section_summary(
        self, term_code: str, course_code: str
    ) -> dict[str, Any] | None:
        key = self._section_key(term_code, course_code)
        with self._lock:
            if self._batch_mode and self._sections_cache is not None:
                val = self._sections_cache.get(key)
                return dict(val) if isinstance(val, dict) else None
        val = self._read_json(self._sections_path, {}).get(key)
        return dict(val) if isinstance(val, dict) else None

    def get_all_section_summaries(self) -> dict[str, dict[str, Any]]:
        with self._lock:
            if self._batch_mode and self._sections_cache is not None:
                return dict(self._sections_cache)
        return self._read_json(self._sections_path, {})

    def save_course_section_summary(
        self, term_code: str, course_code: str, summary: dict[str, Any]
    ) -> None:
        key = self._section_key(term_code, course_code)
        with self._lock:
            if self._batch_mode and self._sections_cache is not None:
                self._sections_cache[key] = summary
                self._dirty_sections += 1
                if self._dirty_sections >= 50:
                    self._flush_locked()
                return
            data = self._read_json(self._sections_path, {})
            data[key] = summary
            self._write_json(self._sections_path, data)
            self._touch_meta("soc_sections", count=len(data))

    # --- CoE Bulletin Courses ---

    def has_bulletin_slug(self, slug: str) -> bool:
        meta = self.get_meta()
        return slug in meta.get("bulletin_slugs", {})

    def get_bulletin_courses(self) -> dict[str, RawBulletinCourse]:
        raw = self._read_json(self._bulletin_path, {})
        return {
            normalize_course_code(code): RawBulletinCourse.from_dict(cdata)
            for code, cdata in raw.items()
        }

    def save_bulletin_slug_courses(
        self, slug: str, courses: list[RawBulletinCourse]
    ) -> None:
        existing = self._read_json(self._bulletin_path, {})
        # Remove previous entries from this slug so refreshes stay clean
        existing = {
            code: item
            for code, item in existing.items()
            if item.get("source_slug") != slug
        }
        for course in courses:
            course.source_slug = slug
            existing[course.code] = course.to_dict()
        self._write_json(self._bulletin_path, existing)

        meta = self.get_meta()
        slugs = meta.setdefault("bulletin_slugs", {})
        slugs[slug] = {
            "fetched_at": _utc_now(),
            "count": len(courses),
        }
        meta["bulletin_total_courses"] = len(existing)
        self._write_json(self._meta_path, meta)

    # --- SOC Full Course Descriptions (getSOCCourseDescr, once per course) ---

    def has_course_description(self, course_code: str) -> bool:
        norm = normalize_course_code(course_code)
        with self._lock:
            if self._descriptions_cache is not None:
                return norm in self._descriptions_cache
        data = self._read_json(self._descriptions_path, {})
        return norm in data

    def get_course_description(self, course_code: str) -> dict[str, str] | None:
        norm = normalize_course_code(course_code)
        with self._lock:
            if self._descriptions_cache is not None:
                val = self._descriptions_cache.get(norm)
                return dict(val) if isinstance(val, dict) else None
        data = self._read_json(self._descriptions_path, {})
        val = data.get(norm)
        return dict(val) if isinstance(val, dict) else None

    def get_all_course_descriptions(self) -> dict[str, dict[str, str]]:
        with self._lock:
            if self._descriptions_cache is not None:
                return dict(self._descriptions_cache)
        return self._read_json(self._descriptions_path, {})

    def save_course_description(self, course_code: str, entry: dict[str, str]) -> None:
        norm = normalize_course_code(course_code)
        with self._lock:
            if self._batch_mode and self._descriptions_cache is not None:
                self._descriptions_cache[norm] = entry
                self._dirty_descriptions += 1
                if self._dirty_descriptions >= 50:
                    self._flush_locked()
                return
            data = self._read_json(self._descriptions_path, {})
            data[norm] = entry
            self._write_json(self._descriptions_path, data)
            self._touch_meta("soc_descriptions", count=len(data))

    # --- SOC Official Cross-Listings (CombinedSections CombinedType == "CL") ---

    def has_cross_listing_checked(self, course_code: str) -> bool:
        norm = normalize_course_code(course_code)
        with self._lock:
            if self._cross_listings_cache is not None:
                return norm in self._cross_listings_cache
        return norm in self._read_json(self._cross_listings_path, {})

    def get_cross_listings(self, course_code: str) -> list[str]:
        norm = normalize_course_code(course_code)
        with self._lock:
            if self._cross_listings_cache is not None:
                return list(self._cross_listings_cache.get(norm, []))
        return list(self._read_json(self._cross_listings_path, {}).get(norm, []))

    def get_all_cross_listings(self) -> dict[str, list[str]]:
        with self._lock:
            if self._cross_listings_cache is not None:
                return {k: list(v) for k, v in self._cross_listings_cache.items()}
        raw = self._read_json(self._cross_listings_path, {})
        return {
            normalize_course_code(code): [normalize_course_code(p) for p in peers if p]
            for code, peers in raw.items()
            if isinstance(peers, list)
        }

    def save_cross_listing(self, course_code: str, peers: list[str]) -> None:
        norm = normalize_course_code(course_code)
        clean_peers = sorted({normalize_course_code(p) for p in peers if p and normalize_course_code(p) != norm})
        with self._lock:
            if self._batch_mode and self._cross_listings_cache is not None:
                existing = set(self._cross_listings_cache.get(norm, []))
                merged = sorted(existing | set(clean_peers))
                self._cross_listings_cache[norm] = merged
                self._dirty_cross_listings += 1
                if self._dirty_cross_listings >= 50:
                    self._flush_locked()
                return
            data = self._read_json(self._cross_listings_path, {})
            existing = set(data.get(norm, []))
            data[norm] = sorted(existing | set(clean_peers))
            self._write_json(self._cross_listings_path, data)
            paired = sum(1 for v in data.values() if v)
            self._touch_meta("soc_cross_listings", count=paired)

    def merge_cross_listing_group(self, group_codes: list[str]) -> None:
        """Symmetrically record that all courses in `group_codes` are cross-listed with each other."""
        cleaned = sorted({normalize_course_code(c) for c in group_codes if c})
        if len(cleaned) < 2:
            return
        with self._lock:
            if self._batch_mode and self._cross_listings_cache is not None:
                for code in cleaned:
                    peers = [c for c in cleaned if c != code]
                    existing = set(self._cross_listings_cache.get(code, []))
                    self._cross_listings_cache[code] = sorted(existing | set(peers))
                self._dirty_cross_listings += len(cleaned)
                if self._dirty_cross_listings >= 50:
                    self._flush_locked()
                return
            data = self._read_json(self._cross_listings_path, {})
            for code in cleaned:
                peers = [c for c in cleaned if c != code]
                existing = set(data.get(code, []))
                data[code] = sorted(existing | set(peers))
            self._write_json(self._cross_listings_path, data)
            paired = sum(1 for v in data.values() if v)
            self._touch_meta("soc_cross_listings", count=paired)

    # --- Registrar Schedule CSV Metadata (multi-year cadence + PREREQ flag) ---

    def get_all_ro_schedule(self) -> dict[str, dict[str, Any]]:
        raw = self._read_json(self._ro_schedule_path, {})
        return {
            normalize_course_code(code): item
            for code, item in raw.items()
            if isinstance(item, dict)
        }

    def save_ro_schedule(self, entries: dict[str, dict[str, Any]]) -> int:
        normalized = {
            normalize_course_code(code): item
            for code, item in entries.items()
            if isinstance(item, dict)
        }
        self._write_json(self._ro_schedule_path, normalized)
        self._touch_meta("ro_schedule", count=len(normalized))
        return len(normalized)

    # --- Atlas Course Statistics (user-imported from UMich Atlas) ---

    def get_all_atlas_stats(self) -> dict[str, dict[str, Any]]:
        raw = self._read_json(self._atlas_path, {})
        return {
            normalize_course_code(code): stats
            for code, stats in raw.items()
            if isinstance(stats, dict)
        }

    def merge_atlas_stats(self, incoming: dict[str, dict[str, Any]]) -> int:
        existing = self.get_all_atlas_stats()
        for code, stats in incoming.items():
            if not isinstance(stats, dict):
                continue
            norm = normalize_course_code(code)
            cur = dict(existing.get(norm, {}))
            prev_major = dict(cur.get("major_take_pct") or {})
            inc_major = stats.get("major_take_pct")
            cur.update(stats)
            if isinstance(inc_major, dict):
                prev_major.update(inc_major)
                cur["major_take_pct"] = prev_major
            elif prev_major:
                cur["major_take_pct"] = prev_major
            existing[norm] = cur
        self._write_json(self._atlas_path, existing)
        self._touch_meta("atlas_stats", count=len(existing))
        return len(existing)

    # --- Sync metadata ---

    def get_meta(self) -> dict[str, Any]:
        return self._read_json(self._meta_path, {})

    def _touch_meta(self, section: str, count: int) -> None:
        meta = self.get_meta()
        meta[section] = {"fetched_at": _utc_now(), "count": count}
        self._write_json(self._meta_path, meta)

    def clear_soc(self) -> None:
        for p in (self._terms_path, self._catalogs_path, self._sections_path):
            if p.exists():
                p.unlink()

    def clear_bulletin(self) -> None:
        if self._bulletin_path.exists():
            self._bulletin_path.unlink()
        meta = self.get_meta()
        meta.pop("bulletin_slugs", None)
        meta.pop("bulletin_total_courses", None)
        self._write_json(self._meta_path, meta)


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")
