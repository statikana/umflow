"""Typer CLI for umflow — UMich CE course & prerequisite Mermaid flowchart generator."""

from __future__ import annotations

from datetime import datetime, timezone
import json
import os
from pathlib import Path
from typing import Optional

from dotenv import load_dotenv
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
import typer

from umflow.api.soc_client import SOCClient
from umflow.config import (
    DEFAULT_CONFIG_PATH,
    DEFAULT_PROGRAMS_DIR,
    load_all_programs,
    load_degree_config,
    resolve_program_config,
)
from umflow.export.json_export import export_catalog_bundle, export_multi_program_bundle
from umflow.export.mermaid import export_mermaid, wrap_mermaid_markdown
from umflow.graph.builder import CourseCatalog, subject_school_for
from umflow.models import normalize_course_code
from umflow.scraper.bulletin import BulletinScraper
from umflow.storage.store import DEFAULT_DATA_DIR, DataStore

app = typer.Typer(
    name="umflow",
    help="Generate Mermaid course requirement & prerequisite flowcharts for UMich Computer Engineering.",
    no_args_is_help=True,
)
render_app = typer.Typer(
    help="Render Mermaid flowcharts from the locally stored catalog (100% offline).",
    no_args_is_help=True,
)
app.add_typer(render_app, name="render")

console = Console()


def _load_catalog(
    config_path: Path, data_dir: Path, program: str | None = None
) -> tuple[CourseCatalog, DataStore]:
    cfg = resolve_program_config(program=program, config_path=config_path)
    store = DataStore(data_dir)
    return CourseCatalog(cfg, store), store


def _write_or_print(
    mermaid_code: str,
    title: str,
    output: Path | None,
    fmt: str,
    subtitle: str = "",
) -> None:
    content = (
        wrap_mermaid_markdown(title, mermaid_code, subtitle=subtitle)
        if fmt.lower() == "md"
        else mermaid_code
    )
    if output is None:
        typer.echo(content, nl=False)
    else:
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(content, encoding="utf-8")
        console.print(f"[green]Wrote[/green] {output}")


def _infer_format(output: Path | None, fmt: str | None) -> str:
    if fmt:
        return fmt.lower()
    if output and output.suffix.lower() == ".md":
        return "md"
    return "mmd"


# --- SYNC & STATUS ---


@app.command()
def sync(
    refresh: bool = typer.Option(
        False, "--refresh", help="Re-fetch ALL data (both SOC API and CoE Bulletin)."
    ),
    refresh_soc: bool = typer.Option(
        False, "--refresh-soc", help="Re-fetch UMScheduleOfClasses API data."
    ),
    refresh_sections: bool = typer.Option(
        False,
        "--refresh-sections",
        help="Re-fetch per-course Sections (credits, seat capacity, enrollment, waitlists).",
    ),
    refresh_bulletin: bool = typer.Option(
        False, "--refresh-bulletin", help="Re-fetch CoE Bulletin HTML pages."
    ),
    terms: Optional[str] = typer.Option(
        None, "--terms", help="Comma-separated term codes to sync (default: all active terms)."
    ),
    skip_sections: bool = typer.Option(
        False,
        "--skip-sections",
        help="Skip per-course Sections lookup (faster; uses Bulletin credits only).",
    ),
    all_schools: bool = typer.Option(
        False,
        "--all-schools",
        help="Discover and sync ALL UMich schools and subjects (23 schools, ~306 subjects).",
    ),
    sections_all: bool = typer.Option(
        False,
        "--sections-all",
        help="Fetch per-course Sections (credits, seats, enrollment, waitlists) for ALL offered courses.",
    ),
    config: Path = typer.Option(DEFAULT_CONFIG_PATH, "--config", help="Path to CE YAML config."),
    data_dir: Path = typer.Option(DEFAULT_DATA_DIR, "--data-dir", help="Persistent store directory."),
) -> None:
    """Fetch UMich SOC API + CoE Bulletin data and persist locally (fetch-once)."""
    cfg = load_degree_config(config)
    store = DataStore(data_dir)

    do_refresh_soc = refresh or refresh_soc
    do_refresh_sections = do_refresh_soc or refresh_sections
    do_refresh_bul = refresh or refresh_bulletin

    # 1. Sync CoE Bulletin pages across all programs
    all_programs = load_all_programs(DEFAULT_PROGRAMS_DIR)
    if config != DEFAULT_CONFIG_PATH or not all_programs:
        cfg_list = [load_degree_config(config)]
    else:
        cfg_list = list(all_programs.values())

    bulletin_subjects: dict[str, str] = {}
    soc_schools: dict[str, str] = {}
    program_courses_set: set[str] = set()
    for c in cfg_list:
        bulletin_subjects.update(c.bulletin_subjects)
        soc_schools.update(c.soc_schools)
        program_courses_set.update(c.all_program_courses())
        program_courses_set.update(c.supplemental_courses.keys())

    console.print("[bold cyan]1/2 Syncing CoE Bulletin course pages...[/bold cyan]")
    bulletin_total = 0
    with BulletinScraper(store) as scraper:
        for slug, subj in sorted(bulletin_subjects.items()):
            prev_fetches = scraper.pages_fetched
            count = scraper.sync_slug(slug, default_subject=subj, refresh=do_refresh_bul)
            bulletin_total += count
            status_tag = "fetched" if scraper.pages_fetched > prev_fetches else "stored"
            console.print(f"  • {slug} ({subj}): {count} courses ({status_tag})")
        pages_fetched = scraper.pages_fetched

    # 2. Sync UMScheduleOfClasses API across configured or ALL UMich schools & subjects
    console.print("[bold cyan]2/2 Syncing UMScheduleOfClasses API...[/bold cyan]")
    store.begin_batch()
    try:
        with SOCClient(store) as client:
            active_terms = client.get_terms(refresh=do_refresh_soc)
            if terms:
                wanted = {t.strip() for t in terms.split(",") if t.strip()}
                selected_terms = [t for t in active_terms if t.term_code in wanted]
            else:
                selected_terms = active_terms

            console.print(
                "  • Active terms: "
                + ", ".join(f"{t.descr} ({t.term_code})" for t in selected_terms)
            )

            # Build per-term list of (school_code, subject_code) pairs
            term_pairs: dict[str, list[tuple[str, str]]] = {}
            for term in selected_terms:
                if all_schools:
                    schools_list = client.get_schools(term.term_code, refresh=do_refresh_soc)
                    pairs: list[tuple[str, str]] = []
                    for sitem in schools_list:
                        sc = sitem["school_code"]
                        subjs = client.get_subjects(term.term_code, sc, refresh=do_refresh_soc)
                        for subj_item in subjs:
                            pairs.append((sc, subj_item["subject_code"]))
                    term_pairs[term.term_code] = sorted(set(pairs))
                    console.print(
                        f"  • {term.badge()}: discovered {len(schools_list)} schools, {len(term_pairs[term.term_code])} subjects"
                    )
                else:
                    term_pairs[term.term_code] = sorted(
                        (school, subj) for subj, school in soc_schools.items()
                    )

            # Fetch subject catalog lists (1 API call per subject per term, fetch-once)
            total_cat_pairs = sum(len(v) for v in term_pairs.values())
            done_cat = 0
            for term in selected_terms:
                for school, subj in term_pairs[term.term_code]:
                    client.get_subject_catalog(
                        term.term_code, school, subj, refresh=do_refresh_soc
                    )
                    done_cat += 1
                    if all_schools and (done_cat % 60 == 0 or done_cat == total_cat_pairs):
                        console.print(
                            f"  • CatalogNbrs progress: {done_cat}/{total_cat_pairs} ({client.api_calls_made} API calls)"
                        )
            store.flush()

            # Fetch section/credit/enrollment summaries
            if not skip_sections:
                primary_cfg = cfg_list[0]
                section_targets: list[tuple[str, str, str]] = []
                for term in selected_terms:
                    offered_map: dict[str, str] = {}
                    for school, subj in term_pairs[term.term_code]:
                        items = store.get_subject_catalog(term.term_code, school, subj) or []
                        for item in items:
                            num = str(item.get("catalog_number", "")).strip()
                            if num:
                                code = normalize_course_code(f"{subj} {num}")
                                offered_map.setdefault(code, school)

                    if sections_all:
                        for code, school in sorted(offered_map.items()):
                            if do_refresh_sections or not store.has_course_section_summary(
                                term.term_code, code
                            ):
                                section_targets.append((term.term_code, school, code))
                    else:
                        for code in sorted(program_courses_set):
                            if code not in offered_map:
                                continue
                            school = offered_map.get(
                                code,
                                soc_schools.get(code.split()[0], subject_school_for(primary_cfg, code)),
                            )
                            if do_refresh_sections or not store.has_course_section_summary(
                                term.term_code, code
                            ):
                                section_targets.append((term.term_code, school, code))

                if section_targets:
                    console.print(
                        f"  • Syncing per-course /Sections for {len(section_targets)} course-term pairs..."
                    )
                failed_sections = 0
                for idx, (tc, school, code) in enumerate(section_targets, start=1):
                    try:
                        client.get_course_section_summary(
                            tc, school, code, refresh=do_refresh_sections
                        )
                    except Exception as exc:
                        failed_sections += 1
                        if failed_sections <= 15:
                            console.print(
                                f"  [yellow]⚠ Skipped {tc} {code}: {exc}[/yellow]"
                            )
                    if idx % 200 == 0 or idx == len(section_targets):
                        console.print(
                            f"  • Sections progress: {idx}/{len(section_targets)} ({client.api_calls_made} API calls, {failed_sections} skipped)"
                        )

            api_calls = client.api_calls_made
    finally:
        store.end_batch()

    console.print(
        Panel.fit(
            f"[bold green]Sync complete![/bold green]\n"
            f"Bulletin pages fetched: [bold]{pages_fetched}[/bold] ({bulletin_total} courses stored)\n"
            f"SOC API calls made:     [bold]{api_calls}[/bold]\n"
            f"Local store directory:  [bold]{store.data_dir.resolve()}[/bold]",
            title="umflow sync",
        )
    )


@app.command("import-atlas")
def import_atlas(
    json_path: Path = typer.Argument(..., help="Path to JSON mapping course codes to UMich Atlas statistics."),
    data_dir: Path = typer.Option(DEFAULT_DATA_DIR, "--data-dir", help="Persistent store directory."),
) -> None:
    """Import UMich Atlas course statistics (median grade, workload %, major take %) into data/atlas_stats.json."""
    import json

    if not json_path.exists():
        console.print(f"[red]File not found:[/red] {json_path}")
        raise typer.Exit(code=1)
    raw = json.loads(json_path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        console.print("[red]Expected a JSON object mapping course codes to stat objects.[/red]")
        raise typer.Exit(code=1)
    store = DataStore(data_dir)
    total = store.merge_atlas_stats(raw)
    console.print(f"[green]Imported Atlas stats[/green] ({len(raw)} entries merged; {total} total stored).")


@app.command("parse-atlas-html")
def parse_atlas_html_cmd(
    paths: list[Path] = typer.Argument(..., help="Saved UMich Atlas .html course/major profile file(s)."),
    major: Optional[str] = typer.Option(
        None, "--major", help="Optional program key (e.g. ce, cs_lsa) for major profile HTML pages."
    ),
    output: Optional[Path] = typer.Option(
        None, "-o", "--output", help="Optional output JSON path instead of merging into data/atlas_stats.json."
    ),
    data_dir: Path = typer.Option(DEFAULT_DATA_DIR, "--data-dir", help="Persistent store directory."),
) -> None:
    """Parse one or more saved UMich Atlas HTML pages (#cached-course-data / major pages)."""
    import json
    from umflow.parser.atlas_parser import parse_atlas_html

    merged: dict[str, dict] = {}
    for p in paths:
        if not p.exists():
            console.print(f"[yellow]Skipping missing file:[/yellow] {p}")
            continue
        html = p.read_text(encoding="utf-8", errors="ignore")
        parsed = parse_atlas_html(html, major_key=major)
        for code, stats in parsed.items():
            cur = dict(merged.get(code, {}))
            prev_m = dict(cur.get("major_take_pct") or {})
            inc_m = stats.get("major_take_pct")
            cur.update(stats)
            if isinstance(inc_m, dict):
                prev_m.update(inc_m)
                cur["major_take_pct"] = prev_m
            merged[code] = cur

    if output is not None:
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(json.dumps(merged, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        console.print(f"[green]Wrote[/green] {output} ({len(merged)} courses parsed).")
    else:
        store = DataStore(data_dir)
        total = store.merge_atlas_stats(merged)
        console.print(
            f"[green]Parsed & imported Atlas HTML[/green] ({len(merged)} courses from {len(paths)} files; {total} total stored)."
        )


@app.command()
def status(
    data_dir: Path = typer.Option(DEFAULT_DATA_DIR, "--data-dir", help="Persistent store directory."),
) -> None:
    """Show what data is currently persisted locally."""
    store = DataStore(data_dir)
    meta = store.get_meta()
    terms = store.get_terms()
    bulletin = store.get_bulletin_courses()
    catalogs = store.get_all_subject_catalogs()
    sections = store.get_all_section_summaries()

    table = Table(title=f"Local Store Status ({store.data_dir})")
    table.add_column("Dataset", style="cyan")
    table.add_column("Items", justify="right", style="bold")
    table.add_column("Last Fetched (UTC)", style="dim")

    table.add_row(
        "SOC Terms",
        str(len(terms)),
        str(meta.get("soc_terms", {}).get("fetched_at", "not synced")),
    )
    table.add_row(
        "SOC Subject Catalogs",
        str(len(catalogs)),
        str(meta.get("soc_catalogs", {}).get("fetched_at", "not synced")),
    )
    table.add_row(
        "SOC Course Section Summaries",
        str(len(sections)),
        str(meta.get("soc_sections", {}).get("fetched_at", "not synced")),
    )
    table.add_row(
        "CoE Bulletin Courses",
        str(len(bulletin)),
        ", ".join(
            f"{slug} ({info.get('count', 0)})"
            for slug, info in sorted(meta.get("bulletin_slugs", {}).items())
        )
        or "not synced",
    )
    console.print(table)

    # Check UMICH_API_EXPIRES if present in .env
    load_dotenv()
    expires_raw = os.getenv("UMICH_API_EXPIRES", "").strip()
    if expires_raw:
        _warn_if_key_expiring(expires_raw)


def _warn_if_key_expiring(expires_raw: str) -> None:
    try:
        if expires_raw.isdigit():
            val = int(expires_raw)
            # Handle milliseconds vs seconds epoch
            if val > 10**12:
                val //= 1000
            exp_dt = datetime.fromtimestamp(val, tz=timezone.utc)
        else:
            exp_dt = datetime.fromisoformat(expires_raw.replace("Z", "+00:00"))
            if exp_dt.tzinfo is None:
                exp_dt = exp_dt.replace(tzinfo=timezone.utc)
        days_left = (exp_dt - datetime.now(timezone.utc)).days
        if days_left <= 0:
            console.print(
                f"[bold red]Warning:[/bold red] UMICH_API_EXPIRES ({exp_dt.date()}) has expired! Rotate your UMich API key before running `umflow sync --refresh`."
            )
        elif days_left <= 14:
            console.print(
                f"[bold yellow]Warning:[/bold yellow] UMICH_API_EXPIRES ({exp_dt.date()}) expires in {days_left} days."
            )
    except ValueError:
        pass


@app.command(name="export-bundle")
def export_bundle(
    output: Path = typer.Option(
        Path("output/catalog_bundle.json"),
        "-o",
        "--output",
        help="Destination path for the self-contained multi-major JSON catalog bundle.",
    ),
    program: Optional[str] = typer.Option(
        None,
        "--program",
        help="Optional single program key to export (default: all programs in config/programs/).",
    ),
    config: Path = typer.Option(DEFAULT_CONFIG_PATH, "--config"),
    data_dir: Path = typer.Option(DEFAULT_DATA_DIR, "--data-dir"),
) -> None:
    """Export a self-contained catalog JSON bundle for edge/SvelteKit runtimes."""
    store = DataStore(data_dir)
    if program or config != DEFAULT_CONFIG_PATH:
        cfg = resolve_program_config(program=program, config_path=config)
        bundle = export_catalog_bundle(CourseCatalog(cfg, store))
    else:
        programs = load_all_programs(DEFAULT_PROGRAMS_DIR)
        bundle = export_multi_program_bundle(programs, store)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(bundle, separators=(",", ":"), ensure_ascii=False),
        encoding="utf-8",
    )
    size_kb = output.stat().st_size / 1024
    n_progs = len(bundle.get("programs", [1]))
    console.print(
        f"[green]Wrote[/green] {output} ({n_progs} programs, {len(bundle['courses'])} courses, {size_kb:.1f} KB)"
    )


@app.command()
def programs(
    programs_dir: Path = typer.Option(DEFAULT_PROGRAMS_DIR, "--programs-dir"),
) -> None:
    """List all configured UMich degree programs / majors."""
    all_progs = load_all_programs(programs_dir)
    table = Table(title="Configured UMich Programs")
    table.add_column("Key", style="cyan bold")
    table.add_column("Program")
    table.add_column("School", style="dim")
    table.add_column("Tracks", justify="right")
    for key, cfg in all_progs.items():
        table.add_row(key, cfg.program_name, cfg.school, str(len(cfg.tracks)))
    console.print(table)


@app.command()
def serve(
    host: str = typer.Option("127.0.0.1", "--host", help="Bind host."),
    port: int = typer.Option(8000, "--port", help="Bind port."),
    data_dir: Path = typer.Option(DEFAULT_DATA_DIR, "--data-dir"),
) -> None:
    """Run the strictly-offline FastAPI BFF server for the Svelte UI."""
    import uvicorn
    from umflow.server import create_app

    fastapi_app = create_app(data_dir=data_dir)
    console.print(f"[bold green]Serving umflow BFF[/bold green] on http://{host}:{port}")
    uvicorn.run(fastapi_app, host=host, port=port)


@app.command()
def tracks(
    program: Optional[str] = typer.Option(None, "--program", "-p", help="Program key (run `umflow programs`)."),
    config: Path = typer.Option(DEFAULT_CONFIG_PATH, "--config", help="Path to YAML config."),
) -> None:
    """List all configured specialization tracks for a program."""
    cfg = resolve_program_config(program=program, config_path=config)
    table = Table(title=f"{cfg.program_name} Tracks")
    table.add_column("Key", style="cyan bold")
    table.add_column("Label")
    table.add_column("Courses")
    for key, trk in cfg.tracks.items():
        table.add_row(key, trk.label, ", ".join(trk.courses))
    console.print(table)


@app.command()
def inspect(
    course_code: str = typer.Argument(..., help="Course code to inspect, e.g. 'EECS 370' or 'ECON 401'."),
    program: Optional[str] = typer.Option(None, "--program", "-p", help="Program key (run `umflow programs`)."),
    raw_prereqs: bool = typer.Option(False, "--raw-prereqs", help="Skip scope pruning."),
    config: Path = typer.Option(DEFAULT_CONFIG_PATH, "--config", help="Path to YAML config."),
    data_dir: Path = typer.Option(DEFAULT_DATA_DIR, "--data-dir", help="Persistent store directory."),
) -> None:
    """Inspect stored metadata, parsed prerequisites, and unlocks for any course."""
    catalog, _ = _load_catalog(config, data_dir, program=program)
    norm = normalize_course_code(course_code)
    if not catalog.has_course(norm):
        console.print(f"[red]Course {norm!r} not found in local store.[/red]")
        raise typer.Exit(code=1)

    rec = catalog.get_course(norm)
    scope = catalog.default_simplification_scope({norm})
    enf_s, adv_s = catalog.resolve_prereqs(norm, scope, raw_prereqs=raw_prereqs)
    unlocks = catalog.courses_unlocked_by(norm, raw_prereqs=raw_prereqs)

    body = (
        f"[bold]{rec.code}[/bold] — {rec.title or '(no title)'}\n"
        f"Category:       {rec.category_label or 'Additional / Non-CE Core'}"
        + (" [bold magenta]★ MDE[/bold magenta]" if rec.is_mde else "")
        + "\n"
        f"Credits:        {rec.credits or 'unknown'}\n"
        f"Offered Terms:  {', '.join(rec.offered_terms) or 'not listed in synced terms'}\n"
        f"Standing Note:  {rec.standing_note or 'None'}\n\n"
        f"[bold]Enforced (raw):[/bold]      {rec.enforced_raw or 'None'}\n"
        f"[bold]Enforced (parsed):[/bold]   {rec.enforced_expr.format_human() if rec.enforced_expr else 'None'}\n"
        f"[bold]Enforced (diagram):[/bold]  {enf_s.format_human() if enf_s else 'None'}\n\n"
        f"[bold]Advisory (raw):[/bold]      {rec.advisory_raw or 'None'}\n"
        f"[bold]Advisory (parsed):[/bold]   {rec.advisory_expr.format_human() if rec.advisory_expr else 'None'}\n"
        f"[bold]Advisory (diagram):[/bold]  {adv_s.format_human() if adv_s else 'None'}\n\n"
        f"[bold]Unlocks ({len(unlocks)}):[/bold]        {', '.join(unlocks[:25]) or 'None'}"
        + (" …" if len(unlocks) > 25 else "")
    )
    console.print(Panel(body, title=f"Course Inspector: {rec.code}"))


# --- ON-DEMAND SINGLE-COURSE SHORTCUT & RENDER SUBCOMMANDS ---


def _render_single_course(
    course_code: str,
    output: Path | None,
    fmt: str | None,
    direction: str,
    no_advisory: bool,
    unlocks: bool,
    depth: int | None,
    raw_prereqs: bool,
    no_legend: bool,
    offline: bool,
    config: Path,
    data_dir: Path,
    program: str | None = None,
) -> None:
    cfg = resolve_program_config(program=program, config_path=config)
    store = DataStore(data_dir)
    norm = normalize_course_code(course_code)

    # Optional lazy one-time fetch of live SOC credits if not yet stored (unless --offline)
    if not offline and store.has_terms():
        terms = store.get_terms()
        school = subject_school_for(cfg, norm)
        missing_terms = [
            t for t in terms if not store.has_course_section_summary(t.term_code, norm)
        ]
        # Only call API if the course is actually offered in that term according to stored catalog
        to_fetch = []
        for t in missing_terms:
            cat_items = store.get_subject_catalog(t.term_code, school, norm.split()[0]) or []
            offered_nums = {str(i.get("catalog_number", "")).strip() for i in cat_items}
            if norm.split()[1] in offered_nums:
                to_fetch.append(t)
        if to_fetch:
            try:
                with SOCClient(store) as client:
                    for t in to_fetch:
                        client.get_course_section_summary(t.term_code, school, norm)
            except Exception:
                # Never block offline rendering if network/env is unavailable
                pass

    catalog = CourseCatalog(cfg, store)
    try:
        graph = catalog.build_course_graph(
            norm,
            include_advisory=not no_advisory,
            include_unlocks=unlocks,
            max_depth=depth,
            raw_prereqs=raw_prereqs,
        )
    except KeyError as exc:
        console.print(f"[red]{exc}[/red]")
        raise typer.Exit(code=1)

    mermaid_code = export_mermaid(
        graph, direction=direction, include_legend=not no_legend
    )
    resolved_fmt = _infer_format(output, fmt)
    _write_or_print(mermaid_code, graph.title, output, resolved_fmt)


@app.command(name="course")
def course_shortcut(
    course_code: str = typer.Argument(..., help="Course code, e.g. 'EECS 473' or 'EECS 445'."),
    output: Optional[Path] = typer.Option(None, "-o", "--output", help="Output file (.mmd or .md). Prints to stdout if omitted."),
    fmt: Optional[str] = typer.Option(None, "--format", help="Output format: mmd or md."),
    direction: str = typer.Option("TD", "--direction", help="Mermaid direction: TD or LR."),
    no_advisory: bool = typer.Option(False, "--no-advisory", help="Exclude advisory prerequisites."),
    unlocks: bool = typer.Option(False, "--unlocks", help="Also show courses unlocked by this class."),
    depth: Optional[int] = typer.Option(None, "--depth", help="Limit prerequisite traversal depth."),
    raw_prereqs: bool = typer.Option(False, "--raw-prereqs", help="Keep all external/honors OR-alternatives."),
    no_legend: bool = typer.Option(False, "--no-legend", help="Omit legend subgraph."),
    offline: bool = typer.Option(False, "--offline", help="Never attempt any network call."),
    program: Optional[str] = typer.Option(None, "--program", "-p", help="Program key (run `umflow programs`)."),
    config: Path = typer.Option(DEFAULT_CONFIG_PATH, "--config"),
    data_dir: Path = typer.Option(DEFAULT_DATA_DIR, "--data-dir"),
) -> None:
    """On-demand prerequisite flowchart for ANY specific class (shortcut for `render course`)."""
    _render_single_course(
        course_code=course_code,
        output=output,
        fmt=fmt,
        direction=direction,
        no_advisory=no_advisory,
        unlocks=unlocks,
        depth=depth,
        raw_prereqs=raw_prereqs,
        no_legend=no_legend,
        offline=offline,
        config=config,
        data_dir=data_dir,
        program=program,
    )


@render_app.command(name="course")
def render_course(
    course_code: str = typer.Argument(..., help="Course code, e.g. 'EECS 473' or 'ECON 401'."),
    output: Optional[Path] = typer.Option(None, "-o", "--output", help="Output file (.mmd or .md)."),
    fmt: Optional[str] = typer.Option(None, "--format", help="Output format: mmd or md."),
    direction: str = typer.Option("TD", "--direction", help="Mermaid direction: TD or LR."),
    no_advisory: bool = typer.Option(False, "--no-advisory", help="Exclude advisory prerequisites."),
    unlocks: bool = typer.Option(False, "--unlocks", help="Also show courses unlocked by this class."),
    depth: Optional[int] = typer.Option(None, "--depth", help="Limit prerequisite traversal depth."),
    raw_prereqs: bool = typer.Option(False, "--raw-prereqs", help="Keep all external/honors OR-alternatives."),
    no_legend: bool = typer.Option(False, "--no-legend", help="Omit legend subgraph."),
    offline: bool = typer.Option(False, "--offline", help="Never attempt any network call."),
    program: Optional[str] = typer.Option(None, "--program", "-p", help="Program key (run `umflow programs`)."),
    config: Path = typer.Option(DEFAULT_CONFIG_PATH, "--config"),
    data_dir: Path = typer.Option(DEFAULT_DATA_DIR, "--data-dir"),
) -> None:
    """Render an on-demand prerequisite flowchart for ANY specific class."""
    _render_single_course(
        course_code=course_code,
        output=output,
        fmt=fmt,
        direction=direction,
        no_advisory=no_advisory,
        unlocks=unlocks,
        depth=depth,
        raw_prereqs=raw_prereqs,
        no_legend=no_legend,
        offline=offline,
        config=config,
        data_dir=data_dir,
        program=program,
    )


@render_app.command(name="full")
def render_full(
    output: Optional[Path] = typer.Option(None, "-o", "--output", help="Output file (.mmd or .md)."),
    fmt: Optional[str] = typer.Option(None, "--format", help="Output format: mmd or md."),
    direction: str = typer.Option("TD", "--direction", help="Mermaid direction: TD or LR."),
    no_advisory: bool = typer.Option(False, "--no-advisory", help="Exclude advisory prerequisites."),
    raw_prereqs: bool = typer.Option(False, "--raw-prereqs", help="Keep all external/honors OR-alternatives."),
    no_legend: bool = typer.Option(False, "--no-legend", help="Omit legend subgraph."),
    program: Optional[str] = typer.Option(None, "--program", "-p", help="Program key (run `umflow programs`)."),
    config: Path = typer.Option(DEFAULT_CONFIG_PATH, "--config"),
    data_dir: Path = typer.Option(DEFAULT_DATA_DIR, "--data-dir"),
) -> None:
    """Render the full degree flowchart for a program."""
    catalog, _ = _load_catalog(config, data_dir, program=program)
    graph = catalog.build_full_graph(
        include_advisory=not no_advisory, raw_prereqs=raw_prereqs
    )
    mermaid_code = export_mermaid(
        graph, direction=direction, include_legend=not no_legend
    )
    _write_or_print(mermaid_code, graph.title, output, _infer_format(output, fmt))


@render_app.command(name="track")
def render_track(
    track_name: str = typer.Argument(..., help="Track key (run `umflow tracks` to list)."),
    output: Optional[Path] = typer.Option(None, "-o", "--output", help="Output file (.mmd or .md)."),
    fmt: Optional[str] = typer.Option(None, "--format", help="Output format: mmd or md."),
    direction: str = typer.Option("TD", "--direction", help="Mermaid direction: TD or LR."),
    no_advisory: bool = typer.Option(False, "--no-advisory", help="Exclude advisory prerequisites."),
    raw_prereqs: bool = typer.Option(False, "--raw-prereqs", help="Keep all external/honors OR-alternatives."),
    no_legend: bool = typer.Option(False, "--no-legend", help="Omit legend subgraph."),
    program: Optional[str] = typer.Option(None, "--program", "-p", help="Program key (run `umflow programs`)."),
    config: Path = typer.Option(DEFAULT_CONFIG_PATH, "--config"),
    data_dir: Path = typer.Option(DEFAULT_DATA_DIR, "--data-dir"),
) -> None:
    """Render a focused flowchart for one specialization track."""
    catalog, _ = _load_catalog(config, data_dir, program=program)
    try:
        graph = catalog.build_track_graph(
            track_name,
            include_advisory=not no_advisory,
            raw_prereqs=raw_prereqs,
        )
    except KeyError as exc:
        console.print(f"[red]{exc}[/red]")
        raise typer.Exit(code=1)

    mermaid_code = export_mermaid(
        graph, direction=direction, include_legend=not no_legend
    )
    _write_or_print(mermaid_code, graph.title, output, _infer_format(output, fmt))


@render_app.command(name="all")
def render_all(
    output_dir: Path = typer.Option(Path("output"), "-o", "--output-dir", help="Output directory."),
    direction: str = typer.Option("TD", "--direction", help="Mermaid direction: TD or LR."),
    no_advisory: bool = typer.Option(False, "--no-advisory", help="Exclude advisory prerequisites."),
    raw_prereqs: bool = typer.Option(False, "--raw-prereqs", help="Keep all external/honors OR-alternatives."),
    no_legend: bool = typer.Option(False, "--no-legend", help="Omit legend subgraph."),
    program: Optional[str] = typer.Option(None, "--program", "-p", help="Program key (run `umflow programs`)."),
    config: Path = typer.Option(DEFAULT_CONFIG_PATH, "--config"),
    data_dir: Path = typer.Option(DEFAULT_DATA_DIR, "--data-dir"),
) -> None:
    """Render full program flowchart, all tracks, and a combined output/README.md."""
    catalog, _ = _load_catalog(config, data_dir, program=program)
    output_dir.mkdir(parents=True, exist_ok=True)

    readme_sections: list[str] = [
        f"# {catalog.config.program_name} — Course & Prerequisite Flowcharts",
        "",
        "Generated offline from persisted UMich `UMScheduleOfClasses` offerings and CoE Bulletin prerequisites.",
        "",
        "- **Solid arrows (`-->`)**: Enforced prerequisites",
        "- **Dashed arrows (`-.->`)**: Advisory prerequisites",
        "- **`co-req` label**: Preceded or accompanied by (co-requisite)",
        "- **`OR` hexagons**: Choose any incoming branch",
        "- **`★ MDE`**: Approved Computer Engineering Major Design Experience capstone",
        "",
    ]

    # Full degree diagram
    full_graph = catalog.build_full_graph(
        include_advisory=not no_advisory, raw_prereqs=raw_prereqs
    )
    full_mmd = export_mermaid(
        full_graph, direction=direction, include_legend=not no_legend
    )
    full_path = output_dir / "ce_full.mmd"
    full_path.write_text(full_mmd, encoding="utf-8")
    console.print(f"[green]Wrote[/green] {full_path}")

    readme_sections.extend(
        [
            f"## {full_graph.title}",
            "",
            "```mermaid",
            full_mmd.rstrip(),
            "```",
            "",
        ]
    )

    # Per-track diagrams
    for key, trk in catalog.config.tracks.items():
        t_graph = catalog.build_track_graph(
            key, include_advisory=not no_advisory, raw_prereqs=raw_prereqs
        )
        t_mmd = export_mermaid(
            t_graph, direction=direction, include_legend=not no_legend
        )
        t_path = output_dir / f"track_{key}.mmd"
        t_path.write_text(t_mmd, encoding="utf-8")
        console.print(f"[green]Wrote[/green] {t_path}")

        readme_sections.extend(
            [
                f"## {trk.label}",
                "",
                "```mermaid",
                t_mmd.rstrip(),
                "```",
                "",
            ]
        )

    readme_path = output_dir / "README.md"
    readme_path.write_text("\n".join(readme_sections), encoding="utf-8")
    console.print(f"[green]Wrote[/green] {readme_path}")


@app.command("export-sharded")
def export_sharded(
    output_dir: Path = typer.Option(
        Path("output/courses-data"),
        "-o",
        "--output-dir",
        help="Output directory for programs.json, index.json, and subjects/<SUBJ>.json.",
    ),
    data_dir: Path = typer.Option(DEFAULT_DATA_DIR, "--data-dir"),
) -> None:
    """Export sharded static catalog assets for Cloudflare Workers (env.ASSETS)."""
    from umflow.export.json_export import export_sharded_catalog

    programs = load_all_programs(DEFAULT_PROGRAMS_DIR)
    store = DataStore(data_dir)
    stats = export_sharded_catalog(programs, store, output_dir)
    console.print(
        f"[green]Exported sharded catalog[/green] to {output_dir} "
        f"({stats['programs']} programs, {stats['schools']} schools, "
        f"{stats['subjects']} subjects, {stats['courses']} courses)"
    )


if __name__ == "__main__":
    app()
