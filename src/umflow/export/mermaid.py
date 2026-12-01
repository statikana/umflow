"""Exports CourseGraph objects into clean, styled Mermaid flowcharts."""

from __future__ import annotations

import hashlib
import re
from typing import TYPE_CHECKING

from umflow.models import (
    AndExpr,
    CourseGraph,
    CourseRecord,
    CourseRef,
    OrExpr,
    PrereqExpr,
)

if TYPE_CHECKING:
    from umflow.graph.progress import CourseProgress

CLASS_DEFS = [
    "classDef coeCore fill:#e8f1fa,stroke:#2b6cb0,color:#1a365d,stroke-width:1.5px",
    "classDef ceCore fill:#fef3c7,stroke:#d97706,color:#78350f,stroke-width:1.5px",
    "classDef coreElective fill:#dcfce7,stroke:#16a34a,color:#14532d,stroke-width:1.5px",
    "classDef upperCe fill:#ede9fe,stroke:#7c3aed,color:#4c1d95,stroke-width:1.5px",
    "classDef mde fill:#fce7f3,stroke:#db2777,color:#831843,stroke-width:2.5px",
    "classDef otherCourse fill:#f8fafc,stroke:#64748b,color:#334155,stroke-width:1.5px",
    "classDef targetCourse fill:#fee2e2,stroke:#dc2626,color:#7f1d1d,stroke-width:3px",
    "classDef completedCourse fill:#bbf7d0,stroke:#15803d,color:#14532d,stroke-width:2.5px",
    "classDef inProgressCourse fill:#bfdbfe,stroke:#2563eb,color:#1e3a8a,stroke-width:2.5px",
    "classDef eligibleCourse fill:#fef08a,stroke:#ca8a04,color:#713f12,stroke-width:2.5px",
    "classDef lockedCourse fill:#f1f5f9,stroke:#94a3b8,color:#64748b,stroke-width:1px,stroke-dasharray: 4 2",
    "classDef orNode fill:#f3f4f6,stroke:#6b7280,color:#111827,stroke-width:1.5px",
    "classDef andNode fill:#e5e7eb,stroke:#4b5563,color:#111827,stroke-width:1.5px",
]


def sanitize_node_id(code: str) -> str:
    """Turn 'EECS 370' into a valid Mermaid node identifier 'EECS_370'."""
    return re.sub(r"[^A-Za-z0-9_]", "_", code.strip())


def _escape_label(text: str) -> str:
    text = text.replace('"', "&quot;")
    text = text.replace("[", "(").replace("]", ")")
    text = text.replace("{", "(").replace("}", ")")
    text = text.replace("<", "&lt;").replace(">", "&gt;")
    return text


def _truncate_title(title: str, max_len: int = 34) -> str:
    if len(title) <= max_len:
        return title
    return title[: max_len - 1].rstrip() + "…"


def _format_node_label(
    course: CourseRecord,
    progress: CourseProgress | None = None,
    capstone_badge: str = "★ MDE",
) -> str:
    prefix = ""
    if progress is not None:
        if progress.status == "completed":
            prefix = "✓ "
        elif progress.status == "in_progress":
            prefix = "◔ "
        elif progress.status in ("eligible", "eligible_with_coreq"):
            prefix = "▶ "

    header = f"<b>{prefix}{_escape_label(course.code)}</b>"
    if course.is_mde:
        header += f" {_escape_label(capstone_badge)}"

    lines = [header]
    if course.title:
        lines.append(_escape_label(_truncate_title(course.title)))

    meta_parts: list[str] = []
    if course.credits:
        meta_parts.append(f"{_escape_label(course.credits)} cr")
    if course.offered_terms:
        meta_parts.append(" · ".join(_escape_label(t) for t in course.offered_terms))
    if meta_parts:
        lines.append(" · ".join(meta_parts))

    return "<br/>".join(lines)


def _node_style_class(
    course: CourseRecord,
    target_courses: set[str],
    progress: CourseProgress | None = None,
) -> str:
    if progress is not None:
        if progress.status == "completed":
            return "completedCourse"
        if progress.status == "in_progress":
            return "inProgressCourse"
        if course.code in target_courses:
            return "targetCourse"
        if progress.status in ("eligible", "eligible_with_coreq"):
            return "eligibleCourse"
        return "lockedCourse"
    if course.code in target_courses:
        return "targetCourse"
    return course.style_class


def export_mermaid(
    graph: CourseGraph,
    direction: str = "TD",
    include_legend: bool = True,
    progress: dict[str, CourseProgress] | None = None,
) -> str:
    """Render a CourseGraph into deterministic Mermaid flowchart syntax."""
    dir_clean = direction.upper()
    if dir_clean not in ("TD", "TB", "LR", "RL", "BT"):
        raise ValueError(f"Unsupported Mermaid direction: {direction!r}")

    lines: list[str] = [
        f"%% {graph.title}",
        f"flowchart {dir_clean}",
    ]

    # --- 1. Emit course nodes (grouped by category if requested) ---
    if graph.group_by_category:
        placed: set[str] = set()
        for cat_key, cat_label in graph.categories_order:
            cat_courses = [
                c
                for code, c in sorted(graph.courses.items())
                if c.category_key == cat_key
            ]
            if not cat_courses:
                continue
            lines.append(f'    subgraph {cat_key}["{_escape_label(cat_label)}"]')
            for course in cat_courses:
                nid = sanitize_node_id(course.code)
                prog = progress.get(course.code) if progress else None
                lbl = _format_node_label(course, prog, graph.capstone_badge)
                cls = _node_style_class(course, graph.target_courses, prog)
                lines.append(f'        {nid}["{lbl}"]:::{cls}')
                placed.add(course.code)
            lines.append("    end")

        remaining = [
            c for code, c in sorted(graph.courses.items()) if code not in placed
        ]
        if remaining:
            lines.append('    subgraph external["Additional / External Prerequisites"]')
            for course in remaining:
                nid = sanitize_node_id(course.code)
                prog = progress.get(course.code) if progress else None
                lbl = _format_node_label(course, prog, graph.capstone_badge)
                cls = _node_style_class(course, graph.target_courses, prog)
                lines.append(f'        {nid}["{lbl}"]:::{cls}')
                placed.add(course.code)
            lines.append("    end")
    else:
        for _code, course in sorted(graph.courses.items()):
            nid = sanitize_node_id(course.code)
            prog = progress.get(course.code) if progress else None
            lbl = _format_node_label(course, prog, graph.capstone_badge)
            cls = _node_style_class(course, graph.target_courses, prog)
            lines.append(f'    {nid}["{lbl}"]:::{cls}')

    # --- 2. Emit prerequisite edges & explicit OR/AND junction nodes ---
    junction_defs: dict[str, str] = {}
    edge_lines: list[str] = []
    seen_edges: set[str] = set()

    def add_edge(src_id: str, dst_id: str, advisory: bool, coreq: bool) -> None:
        if advisory:
            arrow = "-.->|adv co-req|" if coreq else "-.->"
        else:
            arrow = "-->|co-req|" if coreq else "-->"
        edge = f"    {src_id} {arrow} {dst_id}"
        if edge not in seen_edges:
            seen_edges.add(edge)
            edge_lines.append(edge)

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

    def materialize_expr(
        expr: PrereqExpr, dst_id: str, advisory: bool, top_level: bool
    ) -> None:
        if isinstance(expr, CourseRef):
            add_edge(sanitize_node_id(expr.code), dst_id, advisory=advisory, coreq=expr.coreq)
            return

        if isinstance(expr, AndExpr):
            if top_level:
                for child in expr.children:
                    materialize_expr(child, dst_id, advisory=advisory, top_level=True)
            else:
                # Nested AND inside an OR branch requires an explicit AND junction node
                sig = f"AND:{int(advisory)}:{expr_signature(expr)}"
                digest = hashlib.sha1(sig.encode()).hexdigest()[:8]
                and_id = f"AND_{digest}"
                if and_id not in junction_defs:
                    junction_defs[and_id] = f'    {and_id}(["AND"]):::andNode'
                    for child in expr.children:
                        materialize_expr(child, and_id, advisory=advisory, top_level=True)
                add_edge(and_id, dst_id, advisory=advisory, coreq=False)
            return

        if isinstance(expr, OrExpr):
            # Deduplicate identical OR-groups across the graph for visual clarity
            sig = f"OR:{int(advisory)}:{expr_signature(expr)}"
            digest = hashlib.sha1(sig.encode()).hexdigest()[:8]
            or_id = f"OR_{digest}"
            if or_id not in junction_defs:
                junction_defs[or_id] = f'    {or_id}{{{{"OR"}}}}:::orNode'
                for child in expr.children:
                    materialize_expr(child, or_id, advisory=advisory, top_level=False)
            add_edge(or_id, dst_id, advisory=advisory, coreq=False)

    for code in sorted(graph.courses.keys()):
        dst_id = sanitize_node_id(code)
        enf = graph.enforced_edges.get(code)
        if enf is not None:
            materialize_expr(enf, dst_id, advisory=False, top_level=True)
        adv = graph.advisory_edges.get(code)
        if adv is not None:
            materialize_expr(adv, dst_id, advisory=True, top_level=True)

    if junction_defs:
        lines.append("")
        lines.append("    %% OR / AND choice junctions")
        for jid in sorted(junction_defs.keys()):
            lines.append(junction_defs[jid])

    if edge_lines:
        lines.append("")
        lines.append("    %% Prerequisite edges (solid = enforced, dashed = advisory)")
        lines.extend(edge_lines)

    # --- 3. Optional Legend ---
    if include_legend:
        if progress:
            legend_lines = [
                "",
                '    subgraph legend["Legend"]',
                '        LEG_DONE["✓ Completed"]:::completedCourse',
                '        LEG_IP["◔ In Progress"]:::inProgressCourse',
                '        LEG_ELIG["▶ Eligible Now"]:::eligibleCourse',
                '        LEG_LOCK["Locked"]:::lockedCourse',
                '        LEG_OR{{"OR"}}:::orNode',
                "        LEG_DONE -->|Enforced| LEG_ELIG",
                "        LEG_ELIG -.->|Advisory| LEG_LOCK",
                "        LEG_IP -->|co-req| LEG_OR --> LEG_LOCK",
            ]
        else:
            legend_lines = [
                "",
                '    subgraph legend["Legend"]',
                '        LEG_A["Foundations"]:::coeCore',
                '        LEG_B["Program Core"]:::ceCore',
                '        LEG_C["Core Elective"]:::coreElective',
                '        LEG_D["Upper-Level"]:::upperCe',
                f'        LEG_E["{_escape_label(graph.capstone_badge)} Capstone"]:::mde',
                '        LEG_OR{{"OR"}}:::orNode',
                "        LEG_A -->|Enforced| LEG_B",
                "        LEG_B -.->|Advisory| LEG_C",
                "        LEG_C -->|co-req| LEG_D",
                "        LEG_D --> LEG_OR --> LEG_E",
            ]
        if graph.target_courses:
            legend_lines.append('        LEG_T["Selected Course"]:::targetCourse')
        legend_lines.append("    end")
        lines.extend(legend_lines)

    # --- 4. Class definitions ---
    lines.append("")
    for cdef in CLASS_DEFS:
        lines.append(f"    {cdef}")

    return "\n".join(lines) + "\n"


def wrap_mermaid_markdown(
    title: str, mermaid_code: str, subtitle: str = ""
) -> str:
    """Wrap raw Mermaid diagram syntax in a GitHub-flavored Markdown document."""
    parts = [f"# {title}", ""]
    if subtitle:
        parts.extend([subtitle, ""])
    parts.extend(["```mermaid", mermaid_code.rstrip(), "```", ""])
    return "\n".join(parts)
