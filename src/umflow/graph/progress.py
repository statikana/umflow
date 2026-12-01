"""Prerequisite eligibility & CE degree progress evaluation engine."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal

from umflow.graph.builder import CourseCatalog
from umflow.models import (
    AndExpr,
    CourseRef,
    OrExpr,
    PrereqExpr,
    normalize_course_code,
)

CourseStatus = Literal["completed", "in_progress", "eligible", "eligible_with_coreq", "locked"]


@dataclass(frozen=True)
class CourseProgress:
    code: str
    status: CourseStatus
    missing_enforced: str = ""
    needed_coreqs: tuple[str, ...] = ()

    def to_dict(self) -> dict[str, Any]:
        return {
            "code": self.code,
            "status": self.status,
            "missing_enforced": self.missing_enforced,
            "needed_coreqs": list(self.needed_coreqs),
        }


@dataclass
class CategoryProgress:
    key: str
    label: str
    completed_courses: list[str]
    in_progress_courses: list[str]
    total_courses: int
    completed_credits: float
    target_note: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "key": self.key,
            "label": self.label,
            "completed_courses": self.completed_courses,
            "in_progress_courses": self.in_progress_courses,
            "total_courses": self.total_courses,
            "completed_credits": self.completed_credits,
            "target_note": self.target_note,
        }


@dataclass
class DegreeProgressReport:
    completed: list[str]
    in_progress: list[str]
    credits_completed: float
    credits_in_progress: float
    total_degree_credits: int
    core_electives_completed: int
    core_electives_required: int
    mde_completed: list[str]
    senior_design_ready: bool
    categories: list[CategoryProgress] = field(default_factory=list)
    courses: dict[str, CourseProgress] = field(default_factory=dict)

    def to_dict(self, only_courses: set[str] | None = None) -> dict[str, Any]:
        course_map = (
            {k: v.to_dict() for k, v in self.courses.items() if k in only_courses}
            if only_courses is not None
            else {k: v.to_dict() for k, v in self.courses.items()}
        )
        return {
            "completed": self.completed,
            "in_progress": self.in_progress,
            "credits_completed": self.credits_completed,
            "credits_in_progress": self.credits_in_progress,
            "total_degree_credits": self.total_degree_credits,
            "core_electives_completed": self.core_electives_completed,
            "core_electives_required": self.core_electives_required,
            "mde_completed": self.mde_completed,
            "senior_design_ready": self.senior_design_ready,
            "categories": [c.to_dict() for c in self.categories],
            "courses": course_map,
        }


def _parse_credit_number(credits_str: str) -> float:
    if not credits_str:
        return 0.0
    part = credits_str.split("-")[0].strip()
    try:
        return float(part)
    except ValueError:
        return 0.0


def _eval_expr(
    expr: PrereqExpr | None,
    completed: set[str],
    in_progress: set[str],
) -> tuple[bool, bool, tuple[str, ...], str]:
    """Evaluate a prerequisite AST.

    Returns (satisfied_strict, satisfied_with_coreq, needed_coreqs, missing_text):
      - satisfied_strict: True if all prerequisites are already satisfied (with
        completed courses, or in_progress courses for co-req edges).
      - satisfied_with_coreq: True if the student can enroll assuming they take
        `needed_coreqs` concurrently.
    """
    if expr is None:
        return True, True, (), ""

    if isinstance(expr, CourseRef):
        if expr.code in completed:
            return True, True, (), ""
        if expr.coreq:
            if expr.code in in_progress:
                return True, True, (), ""
            return False, True, (expr.code,), f"{expr.code} (co-req)"
        return False, False, (), expr.code

    if isinstance(expr, AndExpr):
        strict_ok = True
        coreq_ok = True
        needed: list[str] = []
        missing_parts: list[str] = []
        for ch in expr.children:
            s_ok, c_ok, n_c, miss = _eval_expr(ch, completed, in_progress)
            strict_ok = strict_ok and s_ok
            coreq_ok = coreq_ok and c_ok
            for code in n_c:
                if code not in needed:
                    needed.append(code)
            if not s_ok and miss:
                missing_parts.append(f"({miss})" if isinstance(ch, OrExpr) else miss)
        return strict_ok, coreq_ok, tuple(needed), " AND ".join(missing_parts)

    if isinstance(expr, OrExpr):
        results = [_eval_expr(ch, completed, in_progress) for ch in expr.children]
        # If any branch is strictly satisfied, the whole OR is satisfied!
        if any(r[0] for r in results):
            return True, True, (), ""
        # If any branch is satisfied via co-req, pick the branch needing fewest co-reqs
        coreq_branches = [r for r in results if r[1]]
        if coreq_branches:
            best = min(coreq_branches, key=lambda r: len(r[2]))
            return False, True, best[2], best[3]
        missing = " OR ".join(r[3] for r in results if r[3])
        return False, False, (), missing

    return True, True, (), ""


def evaluate_course_status(
    code: str,
    enforced_expr: PrereqExpr | None,
    completed: set[str],
    in_progress: set[str],
) -> CourseProgress:
    """Determine eligibility status for a single course."""
    norm = normalize_course_code(code)
    if norm in completed:
        return CourseProgress(code=norm, status="completed")
    if norm in in_progress:
        return CourseProgress(code=norm, status="in_progress")

    strict_ok, coreq_ok, needed_coreqs, missing_text = _eval_expr(
        enforced_expr, completed, in_progress
    )
    if strict_ok:
        return CourseProgress(code=norm, status="eligible")
    if coreq_ok:
        return CourseProgress(
            code=norm,
            status="eligible_with_coreq",
            missing_enforced=missing_text,
            needed_coreqs=needed_coreqs,
        )
    return CourseProgress(
        code=norm,
        status="locked",
        missing_enforced=missing_text,
        needed_coreqs=needed_coreqs,
    )


def evaluate_degree_progress(
    catalog: CourseCatalog,
    completed_codes: list[str] | set[str],
    in_progress_codes: list[str] | set[str] | None = None,
    target_codes: set[str] | None = None,
) -> DegreeProgressReport:
    """Evaluate per-course eligibility and CE degree checklist progress."""
    completed = {normalize_course_code(c) for c in completed_codes if c.strip()}
    in_progress = {
        normalize_course_code(c)
        for c in (in_progress_codes or [])
        if c.strip()
    } - completed

    scope = catalog.default_simplification_scope(completed | in_progress | (target_codes or set()))

    eval_set = set(catalog.config.all_program_courses()) | completed | in_progress
    if target_codes:
        eval_set |= target_codes

    course_progress: dict[str, CourseProgress] = {}
    for code in sorted(eval_set):
        enf, _ = catalog.resolve_prereqs(code, scope | {code}, include_advisory=False)
        course_progress[code] = evaluate_course_status(code, enf, completed, in_progress)

    credits_completed = sum(
        _parse_credit_number(catalog.get_course(c).credits) for c in completed
    )
    credits_in_progress = sum(
        _parse_credit_number(catalog.get_course(c).credits) for c in in_progress
    )

    categories_report: list[CategoryProgress] = []
    for key, cat in catalog.config.categories.items():
        cat_set = set(cat.courses)
        done = sorted(cat_set & completed)
        prog = sorted(cat_set & in_progress)
        done_cr = sum(_parse_credit_number(catalog.get_course(c).credits) for c in done)
        target_note = ""
        if "EECS 400" in cat_set and "TCHNCLCM 496" in cat_set:
            mde_done = sorted(catalog.config.mde_courses & completed)
            has_400 = "EECS 400" in completed or "EECS 496" in completed
            has_tc = "TCHNCLCM 496" in completed
            target_note = (
                f"MDE {len(mde_done)}/1 · EECS 400 {'✓' if has_400 else '○'} · TC 496 {'✓' if has_tc else '○'}"
            )
        elif cat.required_courses is not None:
            target_note = f"{min(len(done), cat.required_courses)}/{cat.required_courses} required"
        elif cat.required_credits is not None:
            target_note = f"{done_cr:g}/{cat.required_credits} cr"
        else:
            target_note = f"{len(done)}/{len(cat.courses)} courses"
        categories_report.append(
            CategoryProgress(
                key=key,
                label=cat.label,
                completed_courses=done,
                in_progress_courses=prog,
                total_courses=len(cat.courses),
                completed_credits=done_cr,
                target_note=target_note,
            )
        )

    core_el_cat = catalog.config.categories.get("core_electives")
    core_el_done = len(set(core_el_cat.courses) & completed) if core_el_cat else 0
    core_el_req = (
        core_el_cat.required_courses
        if (core_el_cat and core_el_cat.required_courses is not None)
        else 2
    )
    mde_done = sorted(catalog.config.mde_courses & completed)
    if "EECS 400" in catalog.config.all_program_courses():
        senior_design_ready = (
            len(mde_done) >= 1
            and ("EECS 400" in completed or "EECS 496" in completed)
            and "TCHNCLCM 496" in completed
        )
    else:
        senior_design_ready = len(mde_done) >= 1 if catalog.config.mde_courses else False

    return DegreeProgressReport(
        completed=sorted(completed),
        in_progress=sorted(in_progress),
        credits_completed=credits_completed,
        credits_in_progress=credits_in_progress,
        total_degree_credits=catalog.config.total_credits,
        core_electives_completed=core_el_done,
        core_electives_required=core_el_req,
        mde_completed=mde_done,
        senior_design_ready=senior_design_ready,
        categories=categories_report,
        courses=course_progress,
    )
