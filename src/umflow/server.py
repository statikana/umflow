"""Offline FastAPI BFF server for the Svelte UI-guided multi-major flowchart tool.

Loads all configured UMich programs + CourseCatalogs once into memory at startup and
serves all UI queries strictly from the persisted `data/` store with zero UMich API
calls during user traffic.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any, Literal

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from umflow import __version__
from umflow.config import (
    DEFAULT_CONFIG_PATH,
    DEFAULT_PROGRAMS_DIR,
    load_all_programs,
    load_degree_config,
)
from umflow.export.json_export import export_graph_json, serialize_prereq_expr
from umflow.export.mermaid import export_mermaid
from umflow.graph.builder import CourseCatalog
from umflow.graph.progress import evaluate_degree_progress
from umflow.models import normalize_course_code
from umflow.storage.store import DEFAULT_DATA_DIR, DataStore

DEFAULT_CORS_ORIGINS = [
    "https://courses.peckhamr.com",
    "https://peckhamr.com",
    "http://courses.localhost:5173",
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "http://localhost:4173",
    "http://courses.localhost:4173",
]


class ProgressRequest(BaseModel):
    program: str = "ce"
    completed: list[str] = Field(default_factory=list)
    in_progress: list[str] = Field(default_factory=list)


class FlowchartRequest(BaseModel):
    program: str = "ce"
    mode: Literal["full", "track", "course", "custom"] = "full"
    track: str | None = None
    course: str | None = None
    courses: list[str] = Field(default_factory=list)
    completed: list[str] = Field(default_factory=list)
    in_progress: list[str] = Field(default_factory=list)
    include_advisory: bool = True
    include_unlocks: bool = False
    max_depth: int | None = Field(default=None, ge=1, le=12)
    raw_prereqs: bool = False
    direction: Literal["TD", "LR", "TB", "BT", "RL"] = "TD"
    include_legend: bool = True
    group_by_category: bool = True
    highlight_progress: bool = True


def _resolve_cors_origins() -> list[str]:
    env_val = os.getenv("UMFLOW_CORS_ORIGINS", "").strip()
    if not env_val:
        return list(DEFAULT_CORS_ORIGINS)
    return [o.strip() for o in env_val.split(",") if o.strip()]


def create_app(
    config_path: Path | str | None = None,
    programs_dir: Path | str = DEFAULT_PROGRAMS_DIR,
    data_dir: Path | str = DEFAULT_DATA_DIR,
) -> FastAPI:
    """Create the offline FastAPI application backed by in-memory multi-major catalogs."""
    store = DataStore(data_dir)
    if config_path is not None and Path(config_path) != DEFAULT_CONFIG_PATH:
        single = load_degree_config(config_path)
        programs = {single.program_key: single}
    else:
        programs = load_all_programs(programs_dir)
        if not programs:
            single = load_degree_config(DEFAULT_CONFIG_PATH)
            programs = {single.program_key: single}

    catalogs: dict[str, CourseCatalog] = {
        key: CourseCatalog(cfg, store) for key, cfg in programs.items()
    }
    default_key = "ce" if "ce" in catalogs else next(iter(catalogs.keys()))

    def get_catalog(program: str | None) -> CourseCatalog:
        key = (program or default_key).strip().lower()
        if key not in catalogs:
            valid = ", ".join(catalogs.keys())
            raise HTTPException(
                status_code=404, detail=f"Unknown program {program!r}. Available: {valid}"
            )
        return catalogs[key]

    app = FastAPI(
        title="umflow BFF API",
        version=__version__,
        description="Offline backend for the UMich multi-major interactive course flowchart tool.",
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=_resolve_cors_origins(),
        allow_credentials=False,
        allow_methods=["GET", "POST", "OPTIONS"],
        allow_headers=["Content-Type"],
    )

    @app.get("/api/health")
    def health() -> dict[str, Any]:
        primary = catalogs[default_key]
        return {
            "status": "ok",
            "version": __version__,
            "programs": list(catalogs.keys()),
            "courses_loaded": len(primary.all_courses()),
            "terms": [t.badge() for t in primary.terms],
        }

    @app.get("/api/programs")
    def list_programs() -> dict[str, Any]:
        return {
            "default_program": default_key,
            "programs": [
                {
                    "key": cfg.program_key,
                    "name": cfg.program_name,
                    "school": cfg.school,
                    "total_credits": cfg.total_credits,
                    "capstone_badge": cfg.capstone_badge,
                    "tracks": [
                        {
                            "key": tk,
                            "label": trk.label,
                            "courses": trk.courses,
                            "course_notes": trk.course_notes,
                        }
                        for tk, trk in cfg.tracks.items()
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
            ],
        }

    @app.get("/api/bootstrap")
    def bootstrap(program: str = Query(default="ce")) -> dict[str, Any]:
        """Single lightweight payload to initialize the Svelte UI."""
        catalog = get_catalog(program)
        all_courses = catalog.all_courses()
        course_summaries = [
            {
                "code": rec.code,
                "title": rec.title,
                "credits": rec.credits,
                "category_key": rec.category_key,
                "style_class": rec.style_class,
                "is_mde": rec.is_mde,
                "offered_terms": rec.offered_terms,
            }
            for rec in sorted(all_courses.values(), key=lambda r: r.code)
            if rec.title or rec.category_key is not None
        ]
        return {
            "default_program": default_key,
            "programs": [
                {
                    "key": cfg.program_key,
                    "name": cfg.program_name,
                    "school": cfg.school,
                    "institution": cfg.institution,
                    "total_credits": cfg.total_credits,
                    "capstone_badge": cfg.capstone_badge,
                    "categories": [
                        {
                            "key": ck,
                            "label": c.label,
                            "style_class": c.style_class,
                            "courses": c.courses,
                            "required_courses": c.required_courses,
                            "required_credits": c.required_credits,
                        }
                        for ck, c in cfg.categories.items()
                    ],
                    "mde_courses": sorted(cfg.mde_courses),
                    "tracks": [
                        {
                            "key": tk,
                            "label": trk.label,
                            "courses": trk.courses,
                            "course_notes": trk.course_notes,
                        }
                        for tk, trk in cfg.tracks.items()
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
            ],
            "program": {
                "key": catalog.config.program_key,
                "name": catalog.config.program_name,
                "school": catalog.config.school,
                "institution": catalog.config.institution,
                "total_credits": catalog.config.total_credits,
                "capstone_badge": catalog.config.capstone_badge,
            },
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
                    "required_courses": cat.required_courses,
                    "required_credits": cat.required_credits,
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
            "sync_meta": store.get_meta(),
            "courses": course_summaries,
        }

    @app.get("/api/courses")
    def search_courses(
        program: str = Query(default="ce"),
        q: str = Query(default="", max_length=80),
        subject: str = Query(default="", max_length=16),
        offered: str = Query(default="", max_length=16),
        category: str = Query(default="", max_length=32),
        limit: int = Query(default=60, ge=1, le=250),
    ) -> dict[str, Any]:
        catalog = get_catalog(program)
        results = catalog.search_courses(
            q=q, subject=subject, offered=offered, category=category, limit=limit
        )
        return {
            "count": len(results),
            "courses": [
                {
                    "code": r.code,
                    "title": r.title,
                    "credits": r.credits,
                    "category_key": r.category_key,
                    "category_label": r.category_label,
                    "style_class": r.style_class,
                    "is_mde": r.is_mde,
                    "offered_terms": r.offered_terms,
                }
                for r in results
            ],
        }

    @app.get("/api/courses/{code}")
    def get_course_detail(
        code: str,
        program: str = Query(default="ce"),
        raw_prereqs: bool = Query(default=False),
    ) -> dict[str, Any]:
        catalog = get_catalog(program)
        norm = normalize_course_code(code)
        if not catalog.has_course(norm):
            raise HTTPException(status_code=404, detail=f"Course {norm!r} not found")

        rec = catalog.get_course(norm)
        scope = catalog.default_simplification_scope({norm})
        enf_s, adv_s = catalog.resolve_prereqs(norm, scope, raw_prereqs=raw_prereqs)
        unlocks = catalog.courses_unlocked_by(norm, raw_prereqs=raw_prereqs)

        return {
            "code": rec.code,
            "title": rec.title,
            "credits": rec.credits,
            "description": rec.description,
            "category_key": rec.category_key,
            "category_label": rec.category_label,
            "style_class": rec.style_class,
            "is_mde": rec.is_mde,
            "offered_terms": rec.offered_terms,
            "standing_note": rec.standing_note,
            "enforced_raw": rec.enforced_raw,
            "advisory_raw": rec.advisory_raw,
            "enforced_text": enf_s.format_human() if enf_s else "",
            "advisory_text": adv_s.format_human() if adv_s else "",
            "enforced": serialize_prereq_expr(enf_s),
            "advisory": serialize_prereq_expr(adv_s),
            "unlocks": unlocks,
        }

    @app.post("/api/progress")
    def compute_progress(req: ProgressRequest) -> dict[str, Any]:
        catalog = get_catalog(req.program)
        report = evaluate_degree_progress(catalog, req.completed, req.in_progress)
        return report.to_dict()

    @app.post("/api/flowchart")
    def generate_flowchart(req: FlowchartRequest) -> dict[str, Any]:
        catalog = get_catalog(req.program)
        try:
            if req.mode == "full":
                graph = catalog.build_full_graph(
                    include_advisory=req.include_advisory,
                    raw_prereqs=req.raw_prereqs,
                )
            elif req.mode == "track":
                if not req.track:
                    raise HTTPException(status_code=400, detail="Missing 'track' parameter")
                graph = catalog.build_track_graph(
                    req.track,
                    include_advisory=req.include_advisory,
                    raw_prereqs=req.raw_prereqs,
                )
            elif req.mode == "course":
                if not req.course:
                    raise HTTPException(status_code=400, detail="Missing 'course' parameter")
                graph = catalog.build_course_graph(
                    req.course,
                    include_advisory=req.include_advisory,
                    include_unlocks=req.include_unlocks,
                    max_depth=req.max_depth,
                    raw_prereqs=req.raw_prereqs,
                )
            elif req.mode == "custom":
                if not req.courses:
                    raise HTTPException(
                        status_code=400, detail="Provide at least one course in 'courses'"
                    )
                graph = catalog.build_custom_graph(
                    req.courses,
                    include_advisory=req.include_advisory,
                    include_unlocks=req.include_unlocks,
                    max_depth=req.max_depth,
                    raw_prereqs=req.raw_prereqs,
                    group_by_category=req.group_by_category,
                )
            else:
                raise HTTPException(status_code=400, detail=f"Unsupported mode: {req.mode}")
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

        has_progress = bool(req.completed or req.in_progress)
        progress_report = evaluate_degree_progress(
            catalog,
            req.completed,
            req.in_progress,
            target_codes=set(graph.courses.keys()),
        )
        overlay = (
            progress_report.courses
            if (has_progress and req.highlight_progress)
            else None
        )

        mermaid_code = export_mermaid(
            graph,
            direction=req.direction,
            include_legend=req.include_legend,
            progress=overlay,
        )
        graph_json = export_graph_json(
            graph, direction=req.direction, progress=overlay
        )

        return {
            "title": graph.title,
            "mermaid": mermaid_code,
            "graph": graph_json,
            "progress": progress_report.to_dict(only_courses=set(graph.courses.keys())),
        }

    return app
