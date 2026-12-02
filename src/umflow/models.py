"""Core data models for UMich courses, prerequisite ASTs, and degree graphs."""

from __future__ import annotations

from dataclasses import dataclass, field
import re
from typing import Any, Union


_CODE_RE = re.compile(r"^\s*([A-Za-z]+)\s*-?\s*(\d{3}[A-Za-z]?)\s*$")


def normalize_course_code(code: str) -> str:
    """Normalize a course code like 'eecs370' or 'EECS 370 ' to 'EECS 370'."""
    m = _CODE_RE.match(code)
    if not m:
        return " ".join(code.upper().split())
    return f"{m.group(1).upper()} {m.group(2).upper()}"


def split_course_code(code: str) -> tuple[str, str]:
    """Split a normalized course code into (subject, catalog_number)."""
    norm = normalize_course_code(code)
    parts = norm.split(" ", 1)
    if len(parts) != 2:
        raise ValueError(f"Invalid course code: {code!r}")
    return parts[0], parts[1]


# --- Prerequisite Boolean AST ---


@dataclass(frozen=True)
class CourseRef:
    """Reference to a single prerequisite (or co-requisite) course."""

    code: str
    coreq: bool = False

    def __post_init__(self) -> None:
        object.__setattr__(self, "code", normalize_course_code(self.code))

    def referenced_courses(self) -> set[str]:
        return {self.code}

    def format_human(self) -> str:
        return f"{self.code} (co-req)" if self.coreq else self.code


@dataclass(frozen=True)
class AndExpr:
    """Logical conjunction: all child expressions must be satisfied."""

    children: tuple[PrereqExpr, ...]

    def referenced_courses(self) -> set[str]:
        out: set[str] = set()
        for child in self.children:
            out.update(child.referenced_courses())
        return out

    def format_human(self) -> str:
        parts = []
        for child in self.children:
            text = child.format_human()
            if isinstance(child, OrExpr):
                text = f"({text})"
            parts.append(text)
        return " AND ".join(parts)


@dataclass(frozen=True)
class OrExpr:
    """Logical disjunction: at least one child expression must be satisfied."""

    children: tuple[PrereqExpr, ...]

    def referenced_courses(self) -> set[str]:
        out: set[str] = set()
        for child in self.children:
            out.update(child.referenced_courses())
        return out

    def format_human(self) -> str:
        parts = []
        for child in self.children:
            text = child.format_human()
            if isinstance(child, AndExpr):
                text = f"({text})"
            parts.append(text)
        return " OR ".join(parts)


PrereqExpr = Union[CourseRef, AndExpr, OrExpr]


# --- UMich API & Bulletin Models ---


@dataclass(frozen=True)
class TermInfo:
    term_code: str
    descr: str
    short_descr: str
    begin_date: str = ""
    end_date: str = ""

    def badge(self) -> str:
        """Compact term badge such as 'FA26' or 'WN27'."""
        parts = self.short_descr.split()
        if len(parts) == 2 and len(parts[1]) == 4:
            return f"{parts[0]}{parts[1][2:]}"
        return self.short_descr.replace(" ", "")

    def to_dict(self) -> dict[str, Any]:
        return {
            "term_code": self.term_code,
            "descr": self.descr,
            "short_descr": self.short_descr,
            "begin_date": self.begin_date,
            "end_date": self.end_date,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> TermInfo:
        return cls(
            term_code=str(data["term_code"]),
            descr=str(data.get("descr", "")),
            short_descr=str(data.get("short_descr", "")),
            begin_date=str(data.get("begin_date", "")),
            end_date=str(data.get("end_date", "")),
        )


@dataclass
class RawBulletinCourse:
    code: str
    title: str
    credits_text: str = ""
    advisory_raw: str = ""
    enforced_raw: str = ""
    description: str = ""
    source_slug: str = ""

    def __post_init__(self) -> None:
        self.code = normalize_course_code(self.code)

    def to_dict(self) -> dict[str, Any]:
        return {
            "code": self.code,
            "title": self.title,
            "credits_text": self.credits_text,
            "advisory_raw": self.advisory_raw,
            "enforced_raw": self.enforced_raw,
            "description": self.description,
            "source_slug": self.source_slug,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> RawBulletinCourse:
        return cls(
            code=str(data["code"]),
            title=str(data.get("title", "")),
            credits_text=str(data.get("credits_text", "")),
            advisory_raw=str(data.get("advisory_raw", "")),
            enforced_raw=str(data.get("enforced_raw", "")),
            description=str(data.get("description", "")),
            source_slug=str(data.get("source_slug", "")),
        )


@dataclass
class SupplementalCourseConfig:
    code: str
    title: str = ""
    credits: str = ""
    description: str = ""
    enforced: str = ""
    advisory: str = ""
    override_prereqs: bool = False


@dataclass
class CategoryConfig:
    key: str
    label: str
    style_class: str
    courses: list[str]
    required_courses: int | None = None
    required_credits: int | None = None


@dataclass
class TrackConfig:
    key: str
    label: str
    courses: list[str]
    course_notes: dict[str, str] = field(default_factory=dict)


@dataclass
class RequirementRule:
    """Explicit degree requirement rule explaining why a course is required or counts."""

    id: str
    label: str
    kind: str  # "required_all" | "choose_n" | "min_credits" | "concurrent_capstone"
    courses: list[str]
    required_count: int | None = None
    required_credits: int | None = None
    min_grade: str = ""
    note: str = ""
    rollover_note: str = ""
    concurrent_with: list[str] = field(default_factory=list)


@dataclass
class DegreeConfig:
    program_name: str
    institution: str
    total_credits: int
    bulletin_subjects: dict[str, str]
    soc_schools: dict[str, str]
    categories: dict[str, CategoryConfig]
    mde_courses: set[str]
    tracks: dict[str, TrackConfig]
    supplemental_courses: dict[str, SupplementalCourseConfig]
    program_key: str = "ce"
    school: str = "College of Engineering"
    capstone_badge: str = "★ MDE"
    requirement_rules: list[RequirementRule] = field(default_factory=list)

    def all_program_courses(self) -> set[str]:
        codes: set[str] = set()
        for cat in self.categories.values():
            codes.update(cat.courses)
        for trk in self.tracks.values():
            codes.update(trk.courses)
        codes.update(self.mde_courses)
        return codes

    def category_for(self, code: str) -> CategoryConfig | None:
        norm = normalize_course_code(code)
        for cat in self.categories.values():
            if norm in cat.courses:
                return cat
        return None


@dataclass
class CourseRecord:
    """Unified course record merging Bulletin, SOC, and CE config data."""

    code: str
    title: str = ""
    credits: str = ""
    description: str = ""
    category_key: str | None = None
    category_label: str | None = None
    style_class: str = "otherCourse"
    is_mde: bool = False
    enforced_raw: str = ""
    advisory_raw: str = ""
    enforced_expr: PrereqExpr | None = None
    advisory_expr: PrereqExpr | None = None
    standing_note: str = ""
    school: str = ""
    offered_terms: list[str] = field(default_factory=list)  # badges e.g. ["FA26", "WN27"]
    cross_listed: list[str] = field(default_factory=list)  # official CL cross-listed peer codes
    historical_terms: list[str] = field(default_factory=list)
    offering_cadence: str = ""
    prereq_flag: str = ""  # "enforced" | "advisory" | "both" | "none" | ""
    enrollment_capacity: int = 0
    enrollment_total: int = 0
    wait_total: int = 0
    lecture_sections: int = 0
    atlas_stats: dict[str, Any] | None = None


@dataclass
class CourseGraph:
    """Slice of courses and their resolved prerequisite ASTs ready for export."""

    title: str
    courses: dict[str, CourseRecord]
    enforced_edges: dict[str, PrereqExpr | None]
    advisory_edges: dict[str, PrereqExpr | None]
    categories_order: list[tuple[str, str]]  # [(cat_key, cat_label)]
    target_course: str | None = None
    target_courses: set[str] = field(default_factory=set)
    group_by_category: bool = True
    capstone_badge: str = "★ MDE"

    def __post_init__(self) -> None:
        if self.target_course and self.target_course not in self.target_courses:
            self.target_courses = set(self.target_courses) | {self.target_course}
