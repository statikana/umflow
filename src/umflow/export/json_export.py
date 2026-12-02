"""Structured JSON graph exporter and static catalog bundle generator for Svelte UI."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from umflow.export.mermaid import sanitize_node_id
from umflow.graph.builder import CourseCatalog
from umflow.graph.progress import CourseProgress
from umflow.models import (
    AndExpr,
    CourseGraph,
    CourseRef,
    DegreeConfig,
    OrExpr,
    PrereqExpr,
)
from umflow.storage.store import DataStore


def serialize_prereq_expr(expr: PrereqExpr | None) -> dict[str, Any] | None:
    """Serialize a PrereqExpr AST into a clean JSON-friendly discriminated union."""
    if expr is None:
        return None
    if isinstance(expr, CourseRef):
        return {"type": "course", "code": expr.code, "coreq": expr.coreq}
    if isinstance(expr, AndExpr):
        return {
            "type": "and",
            "children": [serialize_prereq_expr(ch) for ch in expr.children],
        }
    if isinstance(expr, OrExpr):
        return {
            "type": "or",
            "children": [serialize_prereq_expr(ch) for ch in expr.children],
        }
    return None


def export_graph_json(
    graph: CourseGraph,
    direction: str = "TD",
    progress: dict[str, CourseProgress] | None = None,
) -> dict[str, Any]:
    """Export a CourseGraph into structured JSON matching Mermaid node/junction IDs."""
    nodes: list[dict[str, Any]] = []
    subgraphs: list[dict[str, Any]] = []

    if graph.group_by_category:
        placed: set[str] = set()
        for cat_key, cat_label in graph.categories_order:
            cat_codes = [
                code
                for code, c in sorted(graph.courses.items())
                if c.category_key == cat_key
            ]
            if cat_codes:
                subgraphs.append(
                    {
                        "id": cat_key,
                        "label": cat_label,
                        "node_ids": [sanitize_node_id(c) for c in cat_codes],
                    }
                )
                placed.update(cat_codes)
        remaining = [code for code in sorted(graph.courses.keys()) if code not in placed]
        if remaining:
            subgraphs.append(
                {
                    "id": "external",
                    "label": "Additional / External Prerequisites",
                    "node_ids": [sanitize_node_id(c) for c in remaining],
                }
            )

    for code, course in sorted(graph.courses.items()):
        nid = sanitize_node_id(code)
        prog = progress.get(code) if progress else None
        nodes.append(
            {
                "id": nid,
                "kind": "course",
                "code": course.code,
                "title": course.title,
                "credits": course.credits,
                "category_key": course.category_key,
                "category_label": course.category_label,
                "style_class": (
                    "targetCourse"
                    if code in graph.target_courses
                    else course.style_class
                ),
                "is_mde": course.is_mde,
                "is_target": code in graph.target_courses,
                "offered_terms": course.offered_terms,
                "standing_note": course.standing_note,
                "status": prog.status if prog else None,
                "missing_enforced": prog.missing_enforced if prog else "",
                "needed_coreqs": list(prog.needed_coreqs) if prog else [],
            }
        )

    junction_nodes: dict[str, dict[str, Any]] = {}
    edges: list[dict[str, Any]] = []
    seen_edges: set[tuple[str, str, str, bool]] = set()

    def add_edge(src_id: str, dst_id: str, advisory: bool, coreq: bool) -> None:
        kind = "advisory" if advisory else "enforced"
        key = (src_id, dst_id, kind, coreq)
        if key not in seen_edges:
            seen_edges.add(key)
            edges.append(
                {
                    "id": f"{src_id}__{dst_id}__{kind}" + ("_coreq" if coreq else ""),
                    "source": src_id,
                    "target": dst_id,
                    "kind": kind,
                    "coreq": coreq,
                }
            )

    def expr_signature(expr: PrereqExpr) -> str:
        if isinstance(expr, CourseRef):
            return f"C:{expr.code}:{int(expr.coreq)}"
        if isinstance(expr, AndExpr):
            inner = ",".join(sorted(expr_signature(ch) for ch in expr.children))
            return f"AND({inner})"
        if isinstance(expr, OrExpr):
            inner = ",".join(sorted(expr_signature(ch) for ch in expr.children))
            return f"OR({inner})"
        return str(expr)

    def materialize(
        expr: PrereqExpr, dst_id: str, advisory: bool, top_level: bool
    ) -> None:
        if isinstance(expr, CourseRef):
            add_edge(sanitize_node_id(expr.code), dst_id, advisory=advisory, coreq=expr.coreq)
            return

        if isinstance(expr, AndExpr):
            if top_level:
                for child in expr.children:
                    materialize(child, dst_id, advisory=advisory, top_level=True)
            else:
                sig = f"AND:{int(advisory)}:{expr_signature(expr)}"
                and_id = f"AND_{hashlib.sha1(sig.encode()).hexdigest()[:8]}"
                if and_id not in junction_nodes:
                    junction_nodes[and_id] = {
                        "id": and_id,
                        "kind": "and",
                        "label": "AND",
                        "style_class": "andNode",
                    }
                    for child in expr.children:
                        materialize(child, and_id, advisory=advisory, top_level=True)
                add_edge(and_id, dst_id, advisory=advisory, coreq=False)
            return

        if isinstance(expr, OrExpr):
            sig = f"OR:{int(advisory)}:{expr_signature(expr)}"
            or_id = f"OR_{hashlib.sha1(sig.encode()).hexdigest()[:8]}"
            if or_id not in junction_nodes:
                junction_nodes[or_id] = {
                    "id": or_id,
                    "kind": "or",
                    "label": "OR",
                    "style_class": "orNode",
                }
                for child in expr.children:
                    materialize(child, or_id, advisory=advisory, top_level=False)
            add_edge(or_id, dst_id, advisory=advisory, coreq=False)

    for code in sorted(graph.courses.keys()):
        dst_id = sanitize_node_id(code)
        enf = graph.enforced_edges.get(code)
        if enf is not None:
            materialize(enf, dst_id, advisory=False, top_level=True)
        adv = graph.advisory_edges.get(code)
        if adv is not None:
            materialize(adv, dst_id, advisory=True, top_level=True)

    for jid in sorted(junction_nodes.keys()):
        nodes.append(junction_nodes[jid])

    return {
        "title": graph.title,
        "direction": direction.upper(),
        "target_courses": sorted(graph.target_courses),
        "subgraphs": subgraphs,
        "nodes": nodes,
        "edges": edges,
    }


def export_catalog_bundle(catalog: CourseCatalog) -> dict[str, Any]:
    """Export a compact, self-contained catalog JSON bundle for edge/SvelteKit runtimes.

    Includes all program metadata, tracks, categories, active terms, and every course
    that has Bulletin/config metadata (or is offered in synced subjects), with pre-parsed
    enforced & advisory ASTs so a TypeScript/Cloudflare Worker runtime can compute
    flowcharts & degree progress identically with zero Python server dependency.
    """
    scope = catalog.default_simplification_scope()
    # Include all CE courses + all Bulletin courses + supplemental courses
    # (Skip bare external SOC-only courses with no title/prereqs to keep bundle compact)
    included_codes = (
        catalog.config.all_program_courses()
        | set(catalog.config.supplemental_courses.keys())
        | set(catalog.store.get_bulletin_courses().keys())
    )

    # Precompute unlocks map once in O(N)
    unlocks_map: dict[str, list[str]] = {c: [] for c in included_codes}
    serialized_courses: dict[str, dict[str, Any]] = {}

    for code in sorted(included_codes):
        rec = catalog.get_course(code)
        enf_s, adv_s = catalog.resolve_prereqs(code, scope | {code}, raw_prereqs=False)
        refs: set[str] = set()
        if enf_s is not None:
            refs.update(enf_s.referenced_courses())
        if adv_s is not None:
            refs.update(adv_s.referenced_courses())
        for r in refs:
            if r in unlocks_map and code != r:
                unlocks_map[r].append(code)

        serialized_courses[code] = {
            "code": rec.code,
            "title": rec.title,
            "credits": rec.credits,
            "description": rec.description,
            "category_key": rec.category_key,
            "category_label": rec.category_label,
            "style_class": rec.style_class,
            "is_mde": rec.is_mde,
            "school": rec.school,
            "offered_terms": rec.offered_terms,
            **({"cross_listed": rec.cross_listed} if rec.cross_listed else {}),
            **(
                {"historical_terms": rec.historical_terms}
                if rec.historical_terms
                else {}
            ),
            **(
                {"offering_cadence": rec.offering_cadence}
                if rec.offering_cadence
                else {}
            ),
            **({"prereq_flag": rec.prereq_flag} if rec.prereq_flag else {}),
            "standing_note": rec.standing_note,
            "enrollment_capacity": rec.enrollment_capacity,
            "enrollment_total": rec.enrollment_total,
            "wait_total": rec.wait_total,
            "lecture_sections": rec.lecture_sections,
            "atlas_stats": rec.atlas_stats,
            "enforced_raw": rec.enforced_raw,
            "advisory_raw": rec.advisory_raw,
            "enforced": serialize_prereq_expr(enf_s),
            "advisory": serialize_prereq_expr(adv_s),
            "enforced_text": enf_s.format_human() if enf_s else "",
            "advisory_text": adv_s.format_human() if adv_s else "",
            "unlocks": [],
        }

    for code, ulist in unlocks_map.items():
        if code in serialized_courses:
            serialized_courses[code]["unlocks"] = sorted(ulist)

    return {
        "schema_version": 1,
        "program": {
            "name": catalog.config.program_name,
            "institution": catalog.config.institution,
            "total_credits": catalog.config.total_credits,
        },
        "sync_meta": catalog.store.get_meta(),
        "terms": [
            {
                "term_code": t.term_code,
                "descr": t.descr,
                "short_descr": t.short_descr,
                "badge": t.badge(),
            }
            for t in catalog.terms
        ],
        "categories": [
            {
                "key": key,
                "label": cat.label,
                "style_class": cat.style_class,
                "courses": cat.courses,
            }
            for key, cat in catalog.config.categories.items()
        ],
        "mde_courses": sorted(catalog.config.mde_courses),
        "tracks": [
            {
                "key": key,
                "label": trk.label,
                "courses": trk.courses,
            }
            for key, trk in catalog.config.tracks.items()
        ],
        "courses": serialized_courses,
    }


def export_multi_program_bundle(
    programs: dict[str, DegreeConfig],
    store: DataStore,
    default_program_key: str = "ce",
) -> dict[str, Any]:
    """Export a multi-major catalog bundle covering all configured programs + synced UMich courses."""
    if not programs:
        raise ValueError("No programs configured.")

    primary_key = (
        default_program_key if default_program_key in programs else next(iter(programs.keys()))
    )
    primary_cfg = programs[primary_key]
    primary_catalog = CourseCatalog(primary_cfg, store)

    # Combined scope across ALL programs + common prereqs so OR-pruning preserves
    # any course used by any major (LSA, ENG, SI, Ross, etc.)
    combined_scope: set[str] = set()
    for cfg in programs.values():
        combined_scope.update(cfg.all_program_courses())
        combined_scope.update(cfg.supplemental_courses.keys())

    # Include every course from all programs, all Bulletin pages, common prereqs,
    # AND all active courses offered in synced SOC subject catalogs!
    all_courses = primary_catalog.all_courses()
    included_codes = (
        combined_scope
        | set(store.get_bulletin_courses().keys())
        | {c for c, rec in all_courses.items() if rec.title}
    )

    unlocks_map: dict[str, list[str]] = {c: [] for c in included_codes}
    serialized_courses: dict[str, dict[str, Any]] = {}

    for code in sorted(included_codes):
        rec = primary_catalog.get_course(code)
        enf_s, adv_s = primary_catalog.resolve_prereqs(
            code, combined_scope | {code}, raw_prereqs=False
        )
        refs: set[str] = set()
        if enf_s is not None:
            refs.update(enf_s.referenced_courses())
        if adv_s is not None:
            refs.update(adv_s.referenced_courses())
        for r in refs:
            if r in unlocks_map and code != r:
                unlocks_map[r].append(code)

        serialized_courses[code] = {
            "code": rec.code,
            "title": rec.title,
            "credits": rec.credits,
            "description": rec.description,
            "category_key": rec.category_key,
            "category_label": rec.category_label,
            "style_class": rec.style_class,
            "is_mde": rec.is_mde,
            "school": rec.school,
            "offered_terms": rec.offered_terms,
            **({"cross_listed": rec.cross_listed} if rec.cross_listed else {}),
            **(
                {"historical_terms": rec.historical_terms}
                if rec.historical_terms
                else {}
            ),
            **(
                {"offering_cadence": rec.offering_cadence}
                if rec.offering_cadence
                else {}
            ),
            **({"prereq_flag": rec.prereq_flag} if rec.prereq_flag else {}),
            "standing_note": rec.standing_note,
            "enrollment_capacity": rec.enrollment_capacity,
            "enrollment_total": rec.enrollment_total,
            "wait_total": rec.wait_total,
            "lecture_sections": rec.lecture_sections,
            "atlas_stats": rec.atlas_stats,
            "enforced_raw": rec.enforced_raw,
            "advisory_raw": rec.advisory_raw,
            "enforced": serialize_prereq_expr(enf_s),
            "advisory": serialize_prereq_expr(adv_s),
            "enforced_text": enf_s.format_human() if enf_s else "",
            "advisory_text": adv_s.format_human() if adv_s else "",
            "unlocks": [],
        }

    for code, ulist in unlocks_map.items():
        if code in serialized_courses:
            serialized_courses[code]["unlocks"] = sorted(ulist)

    serialized_programs = [
        {
            "key": cfg.program_key,
            "name": cfg.program_name,
            "school": cfg.school,
            "institution": cfg.institution,
            "total_credits": cfg.total_credits,
            "capstone_badge": cfg.capstone_badge,
            "categories": [
                {
                    "key": ckey,
                    "label": cat.label,
                    "style_class": cat.style_class,
                    "courses": cat.courses,
                    "required_courses": cat.required_courses,
                    "required_credits": cat.required_credits,
                }
                for ckey, cat in cfg.categories.items()
            ],
            "mde_courses": sorted(cfg.mde_courses),
            "tracks": [
                {
                    "key": tkey,
                    "label": trk.label,
                    "courses": trk.courses,
                    "course_notes": trk.course_notes,
                }
                for tkey, trk in cfg.tracks.items()
            ],
            "requirement_rules": [
                {
                    "id": r.id,
                    "label": r.label,
                    "kind": r.kind,
                    "courses": r.courses,
                    "required_count": r.required_count,
                    "required_credits": r.required_credits,
                    "min_grade": r.min_grade,
                    "note": r.note,
                    "rollover_note": r.rollover_note,
                    "concurrent_with": r.concurrent_with,
                }
                for r in cfg.requirement_rules
            ],
        }
        for cfg in programs.values()
    ]

    primary_prog_dict = next(p for p in serialized_programs if p["key"] == primary_key)
    return {
        "schema_version": 2,
        "default_program": primary_key,
        "programs": serialized_programs,
        # Backward-compatible top-level aliases pointing to default program
        "program": {
            "key": primary_cfg.program_key,
            "name": primary_cfg.program_name,
            "school": primary_cfg.school,
            "institution": primary_cfg.institution,
            "total_credits": primary_cfg.total_credits,
            "capstone_badge": primary_cfg.capstone_badge,
        },
        "sync_meta": store.get_meta(),
        "terms": [
            {
                "term_code": t.term_code,
                "descr": t.descr,
                "short_descr": t.short_descr,
                "badge": t.badge(),
            }
            for t in primary_catalog.terms
        ],
        "categories": primary_prog_dict["categories"],
        "mde_courses": primary_prog_dict["mde_courses"],
        "tracks": primary_prog_dict["tracks"],
        "requirement_rules": primary_prog_dict["requirement_rules"],
        "courses": serialized_courses,
    }


def export_sharded_catalog(
    programs: dict[str, DegreeConfig],
    store: DataStore,
    output_dir: Path | str,
    default_program: str = "ce",
) -> dict[str, int]:
    """Export sharded static assets for Cloudflare Workers (env.ASSETS):

    - `programs.json`: all major configs, terms, schools, subjects, sync metadata (~50 KB)
    - `index.json`: compact search index across all courses (~100-150 KB gzipped)
    - `subjects/<SUBJECT>.json`: full CourseData shards partitioned by subject
    """
    bundle = export_multi_program_bundle(programs, store, default_program_key=default_program)
    out_path = Path(output_dir)
    subjects_dir = out_path / "subjects"
    subjects_dir.mkdir(parents=True, exist_ok=True)

    # Remove stale subject shards if any
    for old in subjects_dir.glob("*.json"):
        old.unlink()

    courses_dict: dict[str, dict[str, Any]] = bundle["courses"]
    schools_descr = store.get_all_schools_map()

    by_subject: dict[str, dict[str, dict[str, Any]]] = {}
    school_to_subjects: dict[str, set[str]] = {}
    index_entries: list[dict[str, Any]] = []

    for code in sorted(courses_dict.keys()):
        rec = courses_dict[code]
        subj = code.split(" ", 1)[0] if " " in code else "OTHER"
        school = str(rec.get("school", "") or "").upper()
        by_subject.setdefault(subj, {})[code] = rec
        if school:
            school_to_subjects.setdefault(school, set()).add(subj)

        has_prereqs = bool(rec.get("enforced") or rec.get("advisory"))
        index_entries.append(
            {
                "c": code,
                "t": rec.get("title", ""),
                "cr": rec.get("credits", ""),
                "sc": school,
                "tm": rec.get("offered_terms", []),
                "p": 1 if has_prereqs else 0,
                "cap": rec.get("enrollment_capacity", 0) or 0,
            }
        )

    schools_list = [
        {
            "code": sc,
            "name": schools_descr.get(sc, sc),
            "subjects": sorted(subjs),
        }
        for sc, subjs in sorted(school_to_subjects.items())
    ]

    programs_payload = {
        "schema_version": 3,
        "default_program": bundle["default_program"],
        "programs": bundle["programs"],
        "terms": bundle["terms"],
        "schools": schools_list,
        "subjects": sorted(by_subject.keys()),
        "total_courses": len(index_entries),
        "sync_meta": bundle["sync_meta"],
    }

    def _dump(path: Path, obj: Any) -> None:
        path.write_text(
            json.dumps(obj, separators=(",", ":"), ensure_ascii=False),
            encoding="utf-8",
        )

    _dump(out_path / "programs.json", programs_payload)
    _dump(out_path / "index.json", index_entries)
    for subj, subj_courses in sorted(by_subject.items()):
        safe_subj = "".join(ch for ch in subj if ch.isalnum() or ch in ("_", "-")) or "OTHER"
        _dump(subjects_dir / f"{safe_subj}.json", subj_courses)

    return {
        "programs": len(bundle["programs"]),
        "schools": len(schools_list),
        "subjects": len(by_subject),
        "courses": len(index_entries),
    }
