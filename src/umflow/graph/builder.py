"""Merges stored SOC API data, CoE Bulletin courses, and CE config into queryable graphs."""

from __future__ import annotations

from collections import deque

from umflow.models import (
    CourseGraph,
    CourseRecord,
    DegreeConfig,
    PrereqExpr,
    RawBulletinCourse,
    TermInfo,
    normalize_course_code,
    split_course_code,
)
from umflow.parser.prereq_parser import parse_prerequisite, simplify_expr_for_scope
from umflow.storage.store import DataStore


class CourseCatalog:
    """Unified offline view of all courses from DataStore + DegreeConfig."""

    def __init__(self, config: DegreeConfig, store: DataStore) -> None:
        self.config = config
        self.store = store
        self.terms: list[TermInfo] = store.get_terms()
        self._term_badge_by_code: dict[str, str] = {
            t.term_code: t.badge() for t in self.terms
        }
        self._bulletin: dict[str, RawBulletinCourse] = store.get_bulletin_courses()
        self._soc_titles: dict[str, str] = {}
        self._soc_schools: dict[str, str] = {}
        self._offered_terms: dict[str, list[str]] = {}
        self._section_credits: dict[str, str] = {}
        self._section_stats: dict[str, dict[str, int]] = {}
        self._soc_descriptions: dict[str, dict[str, str]] = store.get_all_course_descriptions()
        self._cross_listings: dict[str, list[str]] = self._build_symmetric_cross_listings(
            store.get_all_cross_listings()
        )
        self._ro_schedule: dict[str, dict[str, object]] = store.get_all_ro_schedule()
        self._atlas_stats: dict[str, dict[str, object]] = store.get_all_atlas_stats()
        self._courses: dict[str, CourseRecord] = {}

        self._index_soc_data()
        self._build_records()

    @staticmethod
    def _build_symmetric_cross_listings(
        raw: dict[str, list[str]],
    ) -> dict[str, list[str]]:
        sym: dict[str, set[str]] = {}
        for code, peers in raw.items():
            norm = normalize_course_code(code)
            for p in peers:
                np = normalize_course_code(p)
                if np and np != norm:
                    sym.setdefault(norm, set()).add(np)
                    sym.setdefault(np, set()).add(norm)
        return {k: sorted(v) for k, v in sym.items()}

    def _index_soc_data(self) -> None:
        term_order = [t.term_code for t in self.terms]
        catalogs = self.store.get_all_subject_catalogs()

        # Map each course_code -> set of term_codes where it appears in CatalogNbrs
        course_terms: dict[str, set[str]] = {}
        for key, items in catalogs.items():
            parts = key.split(":")
            if len(parts) != 3:
                continue
            term_code, school_code, subject = parts
            for item in items:
                num = str(item.get("catalog_number", "")).strip()
                if not num:
                    continue
                code = normalize_course_code(f"{subject} {num}")
                course_terms.setdefault(code, set()).add(term_code)
                if school_code and code not in self._soc_schools:
                    self._soc_schools[code] = school_code.upper()
                short_title = str(item.get("short_title", "")).strip()
                if short_title and code not in self._soc_titles:
                    self._soc_titles[code] = short_title

        for code, tcodes in course_terms.items():
            ordered = [tc for tc in term_order if tc in tcodes]
            # Include any extra stored term codes not in current term_order
            for tc in sorted(tcodes):
                if tc not in ordered:
                    ordered.append(tc)
            self._offered_terms[code] = [
                self._term_badge_by_code.get(tc, tc) for tc in ordered
            ]

        # Credits & enrollment scale from cached Sections summaries (pick largest offered term)
        sections = self.store.get_all_section_summaries()
        for key, summary in sections.items():
            if ":" not in key:
                continue
            _term_code, code = key.split(":", 1)
            norm = normalize_course_code(code)
            cred = str(summary.get("credits", "")).strip()
            if cred and norm not in self._section_credits:
                self._section_credits[norm] = cred
            cap = int(summary.get("enrollment_capacity", 0) or 0)
            enr = int(summary.get("enrollment_total", 0) or 0)
            wait = int(summary.get("wait_total", 0) or 0)
            lsec = int(summary.get("lecture_sections", 0) or 0)
            prev = self._section_stats.get(norm)
            if prev is None or cap > prev["enrollment_capacity"]:
                self._section_stats[norm] = {
                    "enrollment_capacity": cap,
                    "enrollment_total": enr,
                    "wait_total": wait,
                    "lecture_sections": lsec,
                }

    def _build_records(self) -> None:
        all_codes: set[str] = set()
        all_codes.update(self.config.all_program_courses())
        all_codes.update(self.config.supplemental_courses.keys())
        all_codes.update(self._bulletin.keys())
        all_codes.update(self._offered_terms.keys())

        for code in sorted(all_codes):
            self._courses[code] = self._build_single_record(code)

    def _build_single_record(self, code: str) -> CourseRecord:
        norm = normalize_course_code(code)
        bul = self._bulletin.get(norm)
        supp = self.config.supplemental_courses.get(norm)
        cat = self.config.category_for(norm)
        is_mde = norm in self.config.mde_courses

        atlas = self._atlas_stats.get(norm)
        soc_descr = self._soc_descriptions.get(norm) or {}
        ro_entry = self._ro_schedule.get(norm) or {}
        # Title priority: Bulletin > Supplemental > Atlas > MPathways full SoC title > RO CSV title > 20-char SoC short title
        soc_full_title = str(soc_descr.get("title", "") or "").strip()
        ro_title = str(ro_entry.get("ro_title", "") or "").strip()
        short_title = self._soc_titles.get(norm, "")
        title = ""
        if bul and bul.title:
            title = bul.title
        elif supp and supp.title:
            title = supp.title
        elif atlas and atlas.get("title"):
            title = str(atlas["title"])
        elif soc_full_title:
            title = soc_full_title
        elif ro_title and len(ro_title) >= len(short_title):
            title = ro_title
        elif short_title:
            title = short_title

        # Credits priority: live SOC sections > Bulletin > Supplemental > Atlas
        credits = (
            self._section_credits.get(norm)
            or (bul.credits_text if bul else "")
            or (supp.credits if supp else "")
            or (str(atlas.get("credits", "")) if atlas else "")
        )

        # Prerequisites: Bulletin by default, Supplemental for LSA/overrides, Atlas #course-props-data fallback
        if supp and (supp.override_prereqs or bul is None):
            enforced_raw = supp.enforced
            advisory_raw = supp.advisory
        elif bul is not None:
            enforced_raw = bul.enforced_raw
            advisory_raw = bul.advisory_raw
        elif atlas is not None:
            enforced_raw = str(atlas.get("enforced_raw", "") or "")
            advisory_raw = str(atlas.get("advisory_raw", "") or "")
        else:
            enforced_raw = ""
            advisory_raw = ""

        parsed_enf = parse_prerequisite(enforced_raw)
        parsed_adv = parse_prerequisite(advisory_raw)

        style_class = "otherCourse"
        if is_mde:
            style_class = "mde"
        elif cat is not None:
            style_class = cat.style_class

        sec_stat = self._section_stats.get(norm, {})
        subj = norm.split()[0] if " " in norm else ""
        school = self._soc_schools.get(norm) or self.config.soc_schools.get(subj, "")
        soc_full_descr = str(soc_descr.get("description", "") or "").strip()
        description = (
            bul.description
            if bul and bul.description
            else (
                supp.description
                if supp and supp.description
                else (
                    str(atlas.get("description", ""))
                    if atlas and atlas.get("description")
                    else soc_full_descr
                )
            )
        )
        raw_hist = ro_entry.get("historical_terms")
        historical_terms = (
            [str(t) for t in raw_hist if t]
            if isinstance(raw_hist, list)
            else []
        )
        offering_cadence = str(ro_entry.get("offering_cadence", "") or "")
        prereq_flag = str(ro_entry.get("prereq_flag", "") or "")
        return CourseRecord(
            code=norm,
            title=title,
            credits=credits,
            description=description,
            category_key=cat.key if cat else None,
            category_label=cat.label if cat else None,
            style_class=style_class,
            is_mde=is_mde,
            enforced_raw=enforced_raw,
            advisory_raw=advisory_raw,
            enforced_expr=parsed_enf.expr,
            advisory_expr=parsed_adv.expr,
            standing_note=parsed_enf.standing_note or parsed_adv.standing_note,
            school=school,
            offered_terms=list(self._offered_terms.get(norm, [])),
            cross_listed=list(self._cross_listings.get(norm, [])),
            historical_terms=historical_terms,
            offering_cadence=offering_cadence,
            prereq_flag=prereq_flag,
            enrollment_capacity=sec_stat.get("enrollment_capacity", 0),
            enrollment_total=sec_stat.get("enrollment_total", 0),
            wait_total=sec_stat.get("wait_total", 0),
            lecture_sections=sec_stat.get("lecture_sections", 0),
            atlas_stats=atlas,
        )

    def has_course(self, code: str) -> bool:
        return normalize_course_code(code) in self._courses

    def get_course(self, code: str) -> CourseRecord:
        norm = normalize_course_code(code)
        if norm in self._courses:
            return self._courses[norm]
        # Synthesize minimal placeholder record for external/unfetched prereqs
        return CourseRecord(code=norm, title="", style_class="otherCourse")

    def all_courses(self) -> dict[str, CourseRecord]:
        return dict(self._courses)

    def search_courses(
        self,
        q: str = "",
        subject: str = "",
        offered: str = "",
        category: str = "",
        limit: int = 100,
    ) -> list[CourseRecord]:
        """Filter and rank courses for UI autocomplete and search."""
        q_norm = q.strip().lower()
        q_compact = q_norm.replace(" ", "")
        subj_norm = subject.strip().upper()
        off_norm = offered.strip().upper()
        cat_norm = category.strip().lower()

        scored: list[tuple[int, str, CourseRecord]] = []
        for code, rec in self._courses.items():
            if subj_norm and not code.startswith(subj_norm + " "):
                continue
            if off_norm and off_norm not in [t.upper() for t in rec.offered_terms]:
                continue
            if cat_norm:
                if cat_norm == "mde":
                    if not rec.is_mde:
                        continue
                elif (rec.category_key or "").lower() != cat_norm:
                    continue

            rank = 3
            if q_norm:
                code_l = code.lower()
                code_compact = code_l.replace(" ", "")
                title_l = rec.title.lower()
                if code_l == q_norm or code_compact == q_compact:
                    rank = 0
                elif (
                    code_l.startswith(q_norm)
                    or code_compact.startswith(q_compact)
                    or q_norm in code_l
                    or q_compact in code_compact
                ):
                    rank = 1
                elif q_norm in title_l:
                    rank = 2
                elif q_norm in rec.description.lower():
                    rank = 3
                else:
                    continue
            else:
                # Prefer configured CE program courses before external catalog courses
                rank = 0 if rec.category_key is not None else 1

            scored.append((rank, code, rec))

        scored.sort(key=lambda item: (item[0], item[1]))
        return [rec for _, _, rec in scored[:limit]]

    def default_simplification_scope(self, extra: set[str] | None = None) -> set[str]:
        scope = self.config.all_program_courses() | set(
            self.config.supplemental_courses.keys()
        )
        if extra:
            scope |= extra
        return scope

    def resolve_prereqs(
        self,
        code: str,
        scope: set[str],
        raw_prereqs: bool = False,
        include_advisory: bool = True,
        preferred_scope: set[str] | None = None,
    ) -> tuple[PrereqExpr | None, PrereqExpr | None]:
        rec = self.get_course(code)
        if raw_prereqs:
            enf = rec.enforced_expr
            adv = rec.advisory_expr if include_advisory else None
        else:
            enf = simplify_expr_for_scope(
                rec.enforced_expr,
                scope,
                drop_self=rec.code,
                preferred_scope=preferred_scope,
            )
            adv = (
                simplify_expr_for_scope(
                    rec.advisory_expr,
                    scope,
                    drop_self=rec.code,
                    preferred_scope=preferred_scope,
                )
                if include_advisory
                else None
            )
        # Drop advisory prereqs that are already strictly enforced to avoid duplicate edges
        if enf is not None and adv is not None:
            enf_codes = enf.referenced_courses()
            if adv.referenced_courses().issubset(enf_codes):
                adv = None
        return enf, adv

    def courses_unlocked_by(
        self,
        source_code: str,
        include_advisory: bool = True,
        raw_prereqs: bool = False,
    ) -> list[str]:
        """Return all courses in the catalog that list `source_code` as a prerequisite."""
        norm = normalize_course_code(source_code)
        scope = self.default_simplification_scope({norm})
        unlocked: list[str] = []
        for code in sorted(self._courses.keys()):
            if code == norm:
                continue
            enf, adv = self.resolve_prereqs(
                code,
                scope | {code},
                raw_prereqs=raw_prereqs,
                include_advisory=include_advisory,
            )
            refs: set[str] = set()
            if enf is not None:
                refs.update(enf.referenced_courses())
            if adv is not None:
                refs.update(adv.referenced_courses())
            if norm in refs:
                unlocked.append(code)
        return unlocked

    # --- Graph Slicing Builders ---

    def build_full_graph(
        self,
        include_advisory: bool = True,
        raw_prereqs: bool = False,
    ) -> CourseGraph:
        """Build the full CE degree flowchart grouped by requirement category."""
        seed_courses = self.config.all_program_courses()
        scope = self.default_simplification_scope()
        return self._expand_and_package(
            title=f"{self.config.program_name} — Full Course & Prerequisite Flowchart",
            seeds=seed_courses,
            scope=scope,
            include_advisory=include_advisory,
            raw_prereqs=raw_prereqs,
            group_by_category=True,
        )

    def build_track_graph(
        self,
        track_key: str,
        include_advisory: bool = True,
        raw_prereqs: bool = False,
    ) -> CourseGraph:
        """Build a focused flowchart for one CE specialization track + its prereq closure."""
        key = track_key.lower().strip()
        if key not in self.config.tracks:
            valid = ", ".join(sorted(self.config.tracks.keys()))
            raise KeyError(f"Unknown track {track_key!r}. Available tracks: {valid}")

        track = self.config.tracks[key]
        seeds = set(track.courses)
        scope = self.default_simplification_scope(seeds)
        return self._expand_and_package(
            title=f"{self.config.program_name} — {track.label}",
            seeds=seeds,
            scope=scope,
            include_advisory=include_advisory,
            raw_prereqs=raw_prereqs,
            group_by_category=True,
            preferred_scope=seeds,
        )

    def build_course_graph(
        self,
        target_code: str,
        include_advisory: bool = True,
        include_unlocks: bool = False,
        max_depth: int | None = None,
        raw_prereqs: bool = False,
    ) -> CourseGraph:
        """Build an on-demand prerequisite flowchart for ANY specific course.

        Works even for courses not listed in config/ce_program.yaml (e.g., EECS 445,
        EECS 388, EECS 570, ROB 310), recursively traversing all stored prerequisites.
        """
        norm = normalize_course_code(target_code)
        if not self.has_course(norm):
            raise KeyError(
                f"Course {norm!r} not found in local store. "
                f"Run `umflow sync` first or check the course code."
            )

        scope = self.default_simplification_scope({norm})
        visited: set[str] = set()
        enforced_edges: dict[str, PrereqExpr | None] = {}
        advisory_edges: dict[str, PrereqExpr | None] = {}

        # Backward BFS from target_code to collect prerequisite chain
        queue: deque[tuple[str, int]] = deque([(norm, 0)])
        while queue:
            cur, depth = queue.popleft()
            if cur in visited:
                continue
            visited.add(cur)

            if max_depth is not None and depth >= max_depth:
                enforced_edges[cur] = None
                advisory_edges[cur] = None
                continue

            enf, adv = self.resolve_prereqs(
                cur,
                scope | {cur},
                raw_prereqs=raw_prereqs,
                include_advisory=include_advisory,
            )
            enforced_edges[cur] = enf
            advisory_edges[cur] = adv

            next_codes: set[str] = set()
            if enf is not None:
                next_codes.update(enf.referenced_courses())
            if adv is not None:
                next_codes.update(adv.referenced_courses())

            for prereq_code in sorted(next_codes):
                if prereq_code not in visited:
                    queue.append((prereq_code, depth + 1))

        # Optional forward expansion: courses directly unlocked by target_code
        if include_unlocks:
            unlocked = self.courses_unlocked_by(
                norm,
                include_advisory=include_advisory,
                raw_prereqs=raw_prereqs,
            )
            for ucode in unlocked:
                visited.add(ucode)
                enf, adv = self.resolve_prereqs(
                    ucode,
                    scope | {ucode},
                    raw_prereqs=raw_prereqs,
                    include_advisory=include_advisory,
                )
                enforced_edges[ucode] = enf
                advisory_edges[ucode] = adv
                # Ensure any sibling prereqs referenced by unlocked courses exist as nodes
                for expr in (enf, adv):
                    if expr is not None:
                        for ref in expr.referenced_courses():
                            if ref not in visited:
                                visited.add(ref)
                                enforced_edges.setdefault(ref, None)
                                advisory_edges.setdefault(ref, None)

        courses = {c: self.get_course(c) for c in sorted(visited)}
        categories_order = [
            (key, cat.label) for key, cat in self.config.categories.items()
        ]
        suffix = " (Prerequisites & Unlocks)" if include_unlocks else " — Prerequisite Path"
        return CourseGraph(
            title=f"{norm}{suffix}",
            courses=courses,
            enforced_edges=enforced_edges,
            advisory_edges=advisory_edges,
            categories_order=categories_order,
            target_course=norm,
            target_courses={norm},
            group_by_category=False,
            capstone_badge=self.config.capstone_badge,
        )

    def build_custom_graph(
        self,
        selected_courses: list[str],
        include_advisory: bool = True,
        include_unlocks: bool = False,
        max_depth: int | None = None,
        raw_prereqs: bool = False,
        group_by_category: bool = True,
    ) -> CourseGraph:
        """Build a combined prerequisite flowchart for any arbitrary set of courses."""
        normalized = [normalize_course_code(c) for c in selected_courses if c.strip()]
        if not normalized:
            raise ValueError("At least one course must be selected.")

        missing = [c for c in normalized if not self.has_course(c)]
        if missing:
            raise KeyError(
                f"Course(s) not found in local store: {', '.join(missing)}"
            )

        seeds = set(normalized)
        scope = self.default_simplification_scope(seeds)
        visited: set[str] = set()
        enforced_edges: dict[str, PrereqExpr | None] = {}
        advisory_edges: dict[str, PrereqExpr | None] = {}

        queue: deque[tuple[str, int]] = deque((c, 0) for c in sorted(seeds))
        while queue:
            cur, depth = queue.popleft()
            if cur in visited:
                continue
            visited.add(cur)

            if max_depth is not None and depth >= max_depth:
                enforced_edges[cur] = None
                advisory_edges[cur] = None
                continue

            enf, adv = self.resolve_prereqs(
                cur,
                scope | {cur},
                raw_prereqs=raw_prereqs,
                include_advisory=include_advisory,
                preferred_scope=seeds,
            )
            enforced_edges[cur] = enf
            advisory_edges[cur] = adv

            next_codes: set[str] = set()
            if enf is not None:
                next_codes.update(enf.referenced_courses())
            if adv is not None:
                next_codes.update(adv.referenced_courses())

            for prereq_code in sorted(next_codes):
                if prereq_code not in visited:
                    queue.append((prereq_code, depth + 1))

        if include_unlocks:
            for seed in sorted(seeds):
                for ucode in self.courses_unlocked_by(
                    seed, include_advisory=include_advisory, raw_prereqs=raw_prereqs
                ):
                    if ucode not in visited:
                        visited.add(ucode)
                        enf, adv = self.resolve_prereqs(
                            ucode,
                            scope | {ucode},
                            raw_prereqs=raw_prereqs,
                            include_advisory=include_advisory,
                        )
                        enforced_edges[ucode] = enf
                        advisory_edges[ucode] = adv
                        for expr in (enf, adv):
                            if expr is not None:
                                for ref in expr.referenced_courses():
                                    if ref not in visited:
                                        visited.add(ref)
                                        enforced_edges.setdefault(ref, None)
                                        advisory_edges.setdefault(ref, None)

        courses = {c: self.get_course(c) for c in sorted(visited)}
        categories_order = [
            (key, cat.label) for key, cat in self.config.categories.items()
        ]
        label = ", ".join(sorted(seeds)[:4]) + ("…" if len(seeds) > 4 else "")
        return CourseGraph(
            title=f"Custom Course Plan — {label}",
            courses=courses,
            enforced_edges=enforced_edges,
            advisory_edges=advisory_edges,
            categories_order=categories_order,
            target_course=normalized[0] if len(seeds) == 1 else None,
            target_courses=seeds,
            group_by_category=group_by_category,
            capstone_badge=self.config.capstone_badge,
        )

    def _expand_and_package(
        self,
        title: str,
        seeds: set[str],
        scope: set[str],
        include_advisory: bool,
        raw_prereqs: bool,
        group_by_category: bool,
        preferred_scope: set[str] | None = None,
    ) -> CourseGraph:
        visited: set[str] = set()
        enforced_edges: dict[str, PrereqExpr | None] = {}
        advisory_edges: dict[str, PrereqExpr | None] = {}
        queue: deque[str] = deque(sorted(seeds))

        while queue:
            cur = queue.popleft()
            if cur in visited:
                continue
            visited.add(cur)

            enf, adv = self.resolve_prereqs(
                cur,
                scope | {cur},
                raw_prereqs=raw_prereqs,
                include_advisory=include_advisory,
                preferred_scope=preferred_scope,
            )
            enforced_edges[cur] = enf
            advisory_edges[cur] = adv

            next_codes: set[str] = set()
            if enf is not None:
                next_codes.update(enf.referenced_courses())
            if adv is not None:
                next_codes.update(adv.referenced_courses())

            for prereq_code in sorted(next_codes):
                if prereq_code not in visited:
                    queue.append(prereq_code)

        courses = {c: self.get_course(c) for c in sorted(visited)}
        categories_order = [
            (key, cat.label) for key, cat in self.config.categories.items()
        ]
        return CourseGraph(
            title=title,
            courses=courses,
            enforced_edges=enforced_edges,
            advisory_edges=advisory_edges,
            categories_order=categories_order,
            target_course=None,
            group_by_category=group_by_category,
            capstone_badge=self.config.capstone_badge,
        )


def subject_school_for(config: DegreeConfig, course_code: str) -> str:
    """Resolve the UMScheduleOfClasses SchoolCode for a course code."""
    subject, _ = split_course_code(course_code)
    return config.soc_schools.get(subject, "ENG")
