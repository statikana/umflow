"""Loader for single and multi-major UMich degree configurations."""

from __future__ import annotations

from pathlib import Path
import yaml

from umflow.models import (
    CategoryConfig,
    DegreeConfig,
    RequirementRule,
    SupplementalCourseConfig,
    TrackConfig,
    normalize_course_code,
)

DEFAULT_CONFIG_PATH = Path("config/ce_program.yaml")
DEFAULT_PROGRAMS_DIR = Path("config/programs")
DEFAULT_COMMON_PREREQS_PATH = Path("config/common_prereqs.yaml")


def _load_common_prereqs(
    common_path: Path = DEFAULT_COMMON_PREREQS_PATH,
) -> tuple[dict[str, str], dict[str, str], dict[str, SupplementalCourseConfig]]:
    if not common_path.exists():
        return {}, {}, {}

    raw = yaml.safe_load(common_path.read_text(encoding="utf-8")) or {}
    bulletin_subjects = {
        str(slug): str(subj).upper()
        for slug, subj in (raw.get("bulletin_subjects") or {}).items()
    }
    soc_schools = {
        str(subj).upper(): str(school).upper()
        for subj, school in (raw.get("soc_schools") or {}).items()
    }
    courses: dict[str, SupplementalCourseConfig] = {}
    for code, sdata in (raw.get("courses") or {}).items():
        norm = normalize_course_code(code)
        courses[norm] = SupplementalCourseConfig(
            code=norm,
            title=str(sdata.get("title", "")),
            credits=str(sdata.get("credits", "")),
            description=str(sdata.get("description", "")),
            enforced=str(sdata.get("enforced", "")),
            advisory=str(sdata.get("advisory", "")),
            override_prereqs=bool(sdata.get("override_prereqs", False)),
        )
    return bulletin_subjects, soc_schools, courses


def load_degree_config(
    path: Path | str = DEFAULT_CONFIG_PATH,
    common_path: Path | str = DEFAULT_COMMON_PREREQS_PATH,
) -> DegreeConfig:
    """Load and normalize a degree configuration YAML file, merged with common_prereqs."""
    cfg_path = Path(path)
    if not cfg_path.exists():
        raise FileNotFoundError(f"Degree config not found at {cfg_path}")

    common_bul, common_soc, common_courses = _load_common_prereqs(Path(common_path))
    raw = yaml.safe_load(cfg_path.read_text(encoding="utf-8")) or {}
    program = raw.get("program", {})

    categories: dict[str, CategoryConfig] = {}
    for key, cdata in (raw.get("categories") or {}).items():
        req_c = cdata.get("required_courses")
        req_cr = cdata.get("required_credits")
        categories[key] = CategoryConfig(
            key=key,
            label=str(cdata.get("label", key)),
            style_class=str(cdata.get("style_class", "otherCourse")),
            courses=[normalize_course_code(c) for c in (cdata.get("courses") or [])],
            required_courses=int(req_c) if req_c is not None else None,
            required_credits=int(req_cr) if req_cr is not None else None,
        )

    tracks: dict[str, TrackConfig] = {}
    for key, tdata in (raw.get("tracks") or {}).items():
        cnotes = {
            normalize_course_code(c): str(n)
            for c, n in (tdata.get("course_notes") or {}).items()
        }
        tracks[key] = TrackConfig(
            key=key,
            label=str(tdata.get("label", key)),
            courses=[normalize_course_code(c) for c in (tdata.get("courses") or [])],
            course_notes=cnotes,
        )

    mde_courses = {
        normalize_course_code(c)
        for c in (raw.get("mde_courses") or raw.get("capstone_courses") or [])
    }

    requirement_rules: list[RequirementRule] = []
    for rdata in raw.get("requirement_rules") or []:
        req_cnt = rdata.get("required_count")
        req_cr = rdata.get("required_credits")
        requirement_rules.append(
            RequirementRule(
                id=str(rdata["id"]),
                label=str(rdata.get("label", rdata["id"])),
                kind=str(rdata.get("kind", "required_all")),
                courses=[normalize_course_code(c) for c in (rdata.get("courses") or [])],
                required_count=int(req_cnt) if req_cnt is not None else None,
                required_credits=int(req_cr) if req_cr is not None else None,
                min_grade=str(rdata.get("min_grade", "")),
                note=str(rdata.get("note", "")),
                rollover_note=str(rdata.get("rollover_note", "")),
                concurrent_with=[
                    normalize_course_code(c) for c in (rdata.get("concurrent_with") or [])
                ],
            )
        )

    # Synthesize fallback rules from categories when a YAML omits explicit requirement_rules
    if not requirement_rules:
        for ckey, cat in categories.items():
            if cat.required_courses is not None:
                kind = "choose_n"
            elif cat.required_credits is not None:
                kind = "min_credits"
            else:
                kind = "required_all"
            requirement_rules.append(
                RequirementRule(
                    id=f"cat_{ckey}",
                    label=cat.label,
                    kind=kind,
                    courses=list(cat.courses),
                    required_count=cat.required_courses,
                    required_credits=cat.required_credits,
                    note=cat.label,
                )
            )

    supplemental: dict[str, SupplementalCourseConfig] = dict(common_courses)
    for code, sdata in (raw.get("supplemental_courses") or {}).items():
        norm = normalize_course_code(code)
        supplemental[norm] = SupplementalCourseConfig(
            code=norm,
            title=str(sdata.get("title", "")),
            credits=str(sdata.get("credits", "")),
            description=str(sdata.get("description", "")),
            enforced=str(sdata.get("enforced", "")),
            advisory=str(sdata.get("advisory", "")),
            override_prereqs=bool(sdata.get("override_prereqs", False)),
        )

    bulletin_subjects = dict(common_bul)
    for slug, subj in (raw.get("bulletin_subjects") or {}).items():
        bulletin_subjects[str(slug)] = str(subj).upper()

    soc_schools = dict(common_soc)
    for subj, school in (raw.get("soc_schools") or {}).items():
        soc_schools[str(subj).upper()] = str(school).upper()

    default_key = cfg_path.stem.replace("_program", "")
    return DegreeConfig(
        program_key=str(program.get("key", default_key)),
        program_name=str(program.get("name", "B.S.E. Computer Engineering")),
        school=str(program.get("school", "College of Engineering")),
        institution=str(program.get("institution", "University of Michigan")),
        total_credits=int(program.get("total_credits", 128)),
        capstone_badge=str(program.get("capstone_badge", "★ MDE")),
        bulletin_subjects=bulletin_subjects,
        soc_schools=soc_schools,
        categories=categories,
        mde_courses=mde_courses,
        tracks=tracks,
        supplemental_courses=supplemental,
        requirement_rules=requirement_rules,
    )


def load_all_programs(
    programs_dir: Path | str = DEFAULT_PROGRAMS_DIR,
    common_path: Path | str = DEFAULT_COMMON_PREREQS_PATH,
) -> dict[str, DegreeConfig]:
    """Load all major YAML files from config/programs/ in deterministic order."""
    pdir = Path(programs_dir)
    if not pdir.exists():
        if DEFAULT_CONFIG_PATH.exists():
            cfg = load_degree_config(DEFAULT_CONFIG_PATH, common_path=common_path)
            return {cfg.program_key: cfg}
        return {}

    preferred_order = [
        "ce",
        "cs_lsa",
        "cs_eng",
        "ds_lsa",
        "ee",
        "math",
        "econ",
        "si",
        "ross_bba",
    ]
    loaded: dict[str, DegreeConfig] = {}
    for yml in sorted(pdir.glob("*.yaml")):
        cfg = load_degree_config(yml, common_path=common_path)
        loaded[cfg.program_key] = cfg

    ordered: dict[str, DegreeConfig] = {}
    for key in preferred_order:
        if key in loaded:
            ordered[key] = loaded.pop(key)
    for key in sorted(loaded.keys()):
        ordered[key] = loaded[key]
    return ordered


def resolve_program_config(
    program: str | None = None,
    config_path: Path | str | None = None,
    programs_dir: Path | str = DEFAULT_PROGRAMS_DIR,
) -> DegreeConfig:
    """Resolve a program by key (e.g. 'cs_lsa', 'econ') or explicit YAML path."""
    if config_path is not None and Path(config_path) != DEFAULT_CONFIG_PATH:
        return load_degree_config(config_path)
    if program:
        all_progs = load_all_programs(programs_dir)
        key = program.strip().lower()
        if key in all_progs:
            return all_progs[key]
        valid = ", ".join(all_progs.keys())
        raise KeyError(f"Unknown program {program!r}. Available: {valid}")
    if config_path is not None and Path(config_path).exists():
        return load_degree_config(config_path)
    all_progs = load_all_programs(programs_dir)
    if "ce" in all_progs:
        return all_progs["ce"]
    return next(iter(all_progs.values()))
