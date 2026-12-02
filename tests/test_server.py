"""Unit & integration tests for progress evaluation, JSON export, and FastAPI BFF."""

from pathlib import Path
from fastapi.testclient import TestClient

from umflow.config import load_all_programs, load_degree_config
from umflow.export.json_export import (
    export_catalog_bundle,
    export_graph_json,
    export_multi_program_bundle,
)
from umflow.graph.builder import CourseCatalog
from umflow.graph.progress import evaluate_degree_progress
from umflow.models import RawBulletinCourse, TermInfo
from umflow.server import create_app
from umflow.storage.store import DataStore


def _seed_store(data_dir: Path) -> DataStore:
    store = DataStore(data_dir)
    store.save_terms([TermInfo("2610", "Fall 2026", "FA 2026")])
    store.save_subject_catalog(
        "2610",
        "ENG",
        "EECS",
        [
            {"catalog_number": "203", "short_title": "Discrete Math"},
            {"catalog_number": "215", "short_title": "Intro Circuits"},
            {"catalog_number": "270", "short_title": "Intro Logic Design"},
            {"catalog_number": "280", "short_title": "Prog & Data Struct"},
            {"catalog_number": "281", "short_title": "Data Struct & Alg"},
            {"catalog_number": "370", "short_title": "Intro Computer Org"},
            {"catalog_number": "373", "short_title": "Embedded Systems"},
            {"catalog_number": "473", "short_title": "Adv Embedded Systems"},
            {"catalog_number": "479", "short_title": "Quantum Computing"},
        ],
    )
    store.save_bulletin_slug_courses(
        "eecs",
        [
            RawBulletinCourse("EECS 203", "Discrete Math", "4", "None", "MATH 115"),
            RawBulletinCourse(
                "EECS 215",
                "Intro Electronic Circuits",
                "4",
                "None",
                "MATH 116 and ENGR 101 and (preceded or accompanied by: PHYSICS 240)",
            ),
            RawBulletinCourse(
                "EECS 270",
                "Intro Logic Design",
                "4",
                "None",
                "ENGR 101 or (preceded or accompanied by EECS 280)",
            ),
            RawBulletinCourse("EECS 280", "Programming & Intro Data Struct", "4", "None", "ENGR 101"),
            RawBulletinCourse(
                "EECS 281", "Data Structures & Algorithms", "4", "None", "EECS 203 and EECS 280"
            ),
            RawBulletinCourse(
                "EECS 370",
                "Intro Computer Organization",
                "4",
                "None",
                "(EECS 203 or EECS 270) and EECS 280",
            ),
            RawBulletinCourse("EECS 373", "Embedded Systems", "4", "None", "EECS 270 and EECS 370"),
            RawBulletinCourse(
                "EECS 473", "Advanced Embedded Systems", "4", "None", "EECS 373 and (EECS 215 or EECS 281)"
            ),
            RawBulletinCourse(
                "EECS 479", "Introduction to Quantum Computing", "4", "MATH 214", "EECS 280 and EECS 370"
            ),
        ],
    )
    return store


def test_progress_evaluation_and_coreq(tmp_path: Path):
    store = _seed_store(tmp_path / "data")
    cfg = load_degree_config("config/ce_program.yaml")
    catalog = CourseCatalog(cfg, store)

    report = evaluate_degree_progress(
        catalog,
        completed_codes=["MATH 115", "MATH 116", "ENGR 101", "EECS 280", "EECS 270"],
        in_progress_codes=["EECS 370"],
    )
    assert report.courses["EECS 280"].status == "completed"
    assert report.courses["EECS 370"].status == "in_progress"
    # EECS 215 needs PHYSICS 240 as co-req -> eligible_with_coreq!
    assert report.courses["EECS 215"].status == "eligible_with_coreq"
    assert report.courses["EECS 215"].needed_coreqs == ("PHYSICS 240",)
    # EECS 203 needs MATH 115 (completed) -> eligible!
    assert report.courses["EECS 203"].status == "eligible"
    # EECS 373 needs EECS 370 completed (currently only in_progress) -> locked
    assert report.courses["EECS 373"].status == "locked"


def test_custom_graph_and_json_bundle(tmp_path: Path):
    store = _seed_store(tmp_path / "data")
    cfg = load_degree_config("config/ce_program.yaml")
    catalog = CourseCatalog(cfg, store)

    graph = catalog.build_custom_graph(["EECS 473", "EECS 479"], include_advisory=False)
    assert graph.target_courses == {"EECS 473", "EECS 479"}
    assert {"EECS 473", "EECS 479", "EECS 373", "EECS 370", "EECS 280"}.issubset(
        graph.courses.keys()
    )

    gjson = export_graph_json(graph)
    node_codes = {n["code"] for n in gjson["nodes"] if n["kind"] == "course"}
    assert "EECS 473" in node_codes and "EECS 479" in node_codes
    assert any(n["kind"] == "or" for n in gjson["nodes"])

    bundle = export_catalog_bundle(catalog)
    assert bundle["schema_version"] == 1
    assert "EECS 479" in bundle["courses"]
    assert "MATH 215" in bundle["courses"]
    assert bundle["courses"]["MATH 215"]["description"] != ""


def test_fastapi_server_endpoints(tmp_path: Path):
    data_dir = tmp_path / "data"
    _seed_store(data_dir)
    app = create_app(config_path="config/ce_program.yaml", data_dir=data_dir)
    client = TestClient(app)

    r_health = client.get("/api/health")
    assert r_health.status_code == 200
    assert r_health.json()["status"] == "ok"

    r_boot = client.get("/api/bootstrap")
    assert r_boot.status_code == 200
    boot = r_boot.json()
    assert any(t["key"] == "quantum" for t in boot["tracks"])
    assert any(t["key"] == "senior_design" for t in boot["tracks"])

    r_search = client.get("/api/courses", params={"q": "quantum"})
    assert r_search.status_code == 200
    assert any(c["code"] == "EECS 479" for c in r_search.json()["courses"])

    r_detail = client.get("/api/courses/EECS%20370")
    assert r_detail.status_code == 200
    assert "EECS 373" in r_detail.json()["unlocks"]

    r_flow = client.post(
        "/api/flowchart",
        json={
            "mode": "custom",
            "courses": ["EECS 479", "EECS 473"],
            "completed": ["MATH 115", "ENGR 101", "EECS 280", "EECS 270"],
            "direction": "LR",
        },
    )
    assert r_flow.status_code == 200
    payload = r_flow.json()
    assert "flowchart LR" in payload["mermaid"]
    assert "completedCourse" in payload["mermaid"]
    assert payload["progress"]["courses"]["EECS 370"]["status"] == "eligible"


def test_multi_major_programs_and_non_eng_flowcharts(tmp_path: Path):
    data_dir = tmp_path / "data"
    _seed_store(data_dir)
    app = create_app(data_dir=data_dir)
    client = TestClient(app)

    r_progs = client.get("/api/programs")
    assert r_progs.status_code == 200
    keys = {p["key"] for p in r_progs.json()["programs"]}
    assert {"ce", "cs_lsa", "ds_lsa", "econ", "si", "ross_bba", "math"}.issubset(keys)

    # Non-engineering major: Economics (LSA)
    r_econ = client.post(
        "/api/flowchart",
        json={"program": "econ", "mode": "track", "track": "econometrics"},
    )
    assert r_econ.status_code == 200
    econ_data = r_econ.json()
    assert "ECON_401" in econ_data["mermaid"]
    assert "ECON_452" in econ_data["mermaid"]

    # Non-engineering major: Ross BBA
    r_ross = client.post(
        "/api/flowchart",
        json={"program": "ross_bba", "mode": "track", "track": "finance"},
    )
    assert r_ross.status_code == 200
    assert "FIN_300" in r_ross.json()["mermaid"]
    assert "ACC_300" in r_ross.json()["mermaid"]

    # Non-engineering major: School of Information (BSI)
    r_si = client.post(
        "/api/flowchart",
        json={"program": "si", "mode": "track", "track": "ux_design"},
    )
    assert r_si.status_code == 200
    assert "SI_487" in r_si.json()["mermaid"]


def test_requirement_rules_and_course_notes_exported(tmp_path: Path):
    data_dir = tmp_path / "data"
    store = _seed_store(data_dir)
    programs = load_all_programs()
    assert "ce" in programs
    ce = programs["ce"]
    rule_ids = {r.id for r in ce.requirement_rules}
    assert {
        "ce_program_core",
        "ce_prob_stats",
        "ce_core_electives",
        "ce_mde_capstone",
        "ce_senior_design_companions",
        "ce_upper_ce",
    }.issubset(rule_ids)
    assert "EECS 479" in ce.tracks["quantum"].course_notes

    bundle = export_multi_program_bundle(programs, store)
    ce_prog = next(p for p in bundle["programs"] if p["key"] == "ce")
    prob_rule = next(r for r in ce_prog["requirement_rules"] if r["id"] == "ce_prob_stats")
    assert prob_rule["kind"] == "choose_n"
    assert prob_rule["required_count"] == 1
    assert set(prob_rule["courses"]) == {"EECS 301", "MATH 425", "STATS 412"}
    q_track = next(t for t in ce_prog["tracks"] if t["key"] == "quantum")
    assert "EECS 479" in q_track["course_notes"]


def test_atlas_stats_merge_and_bundle_export(tmp_path: Path):
    data_dir = tmp_path / "data"
    store = _seed_store(data_dir)
    store.merge_atlas_stats(
        {
            "eecs281": {
                "median_grade": "B+",
                "workload_pct": 89,
                "major_take_pct": {"ce": 91},
            }
        }
    )
    programs = load_all_programs()
    bundle = export_multi_program_bundle(programs, store)
    assert bundle["courses"]["EECS 281"]["atlas_stats"]["median_grade"] == "B+"
    assert bundle["courses"]["EECS 281"]["atlas_stats"]["major_take_pct"]["ce"] == 91


def test_parse_atlas_html_course_and_major():
    from umflow.parser.atlas_parser import parse_atlas_html

    sample_course_html = """
    <html><body>
      <script id="cached-course-data" type="application/json">
      {
        "course_codes": ["EECS 281"],
        "grades": {"median_grade": ["B", "B"], "withdraw_rate": 7.64},
        "eval_summary": {"responses": {"q4": 79.0, "q891": 71.0, "q1631": 92.0, "q1632": 83.0, "q1633": 89.0}},
        "yearly_enrollment": 1702,
        "totalenrollment": 10214
      }
      </script>
    </body></html>
    """
    parsed = parse_atlas_html(sample_course_html)
    assert "EECS 281" in parsed
    assert parsed["EECS 281"]["median_grade"] == "B"
    assert parsed["EECS 281"]["workload_pct"] == 71
    assert parsed["EECS 281"]["understanding_pct"] == 92
    assert parsed["EECS 281"]["withdraw_rate"] == 7.64
    assert parsed["EECS 281"]["yearly_enrollment"] == 1702

    sample_major_html = """
    <html><head><title>Bachelor of Science in Engineering in Computer Engineering</title></head><body>
      <div class="completion-rate">
        <span class="bookmark-container"><a class="course-card-code" href="/courses/EECS281/">EECS 281</a></span>
        <span class="course-card-percentage-students">94%</span>
      </div>
    </body></html>
    """
    m_parsed = parse_atlas_html(sample_major_html, major_key="ce")
    assert m_parsed["EECS 281"]["major_take_pct"]["ce"] == 94


def test_export_sharded_catalog(tmp_path: Path):
    import json
    from umflow.export.json_export import export_sharded_catalog

    data_dir = tmp_path / "data"
    store = _seed_store(data_dir)
    store.save_schools("2610", [{"school_code": "ENG", "school_descr": "Engineering"}])
    programs = load_all_programs()
    out_dir = tmp_path / "sharded"
    stats = export_sharded_catalog(programs, store, out_dir)
    assert stats["programs"] >= 9
    assert (out_dir / "programs.json").exists()
    assert (out_dir / "index.json").exists()
    assert (out_dir / "subjects" / "EECS.json").exists()

    idx = json.loads((out_dir / "index.json").read_text(encoding="utf-8"))
    assert len(idx) == stats["courses"]
    eecs_shard = json.loads((out_dir / "subjects" / "EECS.json").read_text(encoding="utf-8"))
    assert "EECS 370" in eecs_shard
    assert eecs_shard["EECS 370"]["school"] == "ENG"


def test_soc_course_description_parsing_and_hydration(tmp_path: Path):
    import json
    import httpx
    from umflow.api.soc_client import SOCClient, parse_soc_course_descr
    from umflow.export.json_export import export_sharded_catalog

    parsed = parse_soc_course_descr(
        "Introduction to Cognitive Psychology --- This is a general introduction to cognitive psychology."
    )
    assert parsed["title"] == "Introduction to Cognitive Psychology"
    assert parsed["description"] == "This is a general introduction to cognitive psychology."

    data_dir = tmp_path / "data"
    store = _seed_store(data_dir)
    store.save_subject_catalog(
        "2610",
        "LSA",
        "PSYCH",
        [{"catalog_number": "240", "short_title": "Intro to Cog Psych"}],
    )

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("/oauth2/token"):
            return httpx.Response(200, json={"access_token": "tok", "expires_in": 3600})
        if request.url.path.endswith("/Terms/2610/Schools/LSA/Subjects/PSYCH/CatalogNbrs/240"):
            return httpx.Response(
                200,
                json={
                    "getSOCCourseDescrResponse": {
                        "CourseDescr": "Introduction to Cognitive Psychology --- Study of perception, memory, and reasoning."
                    }
                },
            )
        return httpx.Response(404)

    http_client = httpx.Client(transport=httpx.MockTransport(handler))
    with SOCClient(store, api_key="k", api_secret="s", http_client=http_client) as client:
        res = client.get_course_description("2610", "LSA", "PSYCH 240")
        assert res["title"] == "Introduction to Cognitive Psychology"
        assert "perception" in res["description"]
        assert client.api_calls_made == 1
        # Second call must be served from cache (0 extra API calls)
        res2 = client.get_course_description("2610", "LSA", "PSYCH 240")
        assert res2 == res
        assert client.api_calls_made == 1

    out_dir = tmp_path / "sharded"
    export_sharded_catalog(load_all_programs(), store, out_dir)
    psych_shard = json.loads((out_dir / "subjects" / "PSYCH.json").read_text(encoding="utf-8"))
    assert psych_shard["PSYCH 240"]["title"] == "Introduction to Cognitive Psychology"
    assert "perception, memory" in psych_shard["PSYCH 240"]["description"]


def test_ro_csv_parser_and_export_hydration(tmp_path: Path):
    import json
    from umflow.export.json_export import export_sharded_catalog
    from umflow.parser.ro_csv_parser import parse_ro_csv_files

    fa24 = tmp_path / "FA2024.csv"
    wn25 = tmp_path / "WN2025.csv"
    fa25 = tmp_path / "FA2025.csv"
    wn26 = tmp_path / "WN2026.csv"

    header = "Term,Subject,Catalog Nbr,Course Title,Prereq\n"
    fa24.write_text(
        header
        + "Fall 2024,PSYCH,240,Introduction to Cognitive Psychology,Enforced\n"
        + "Fall 2024,EECS,473,Advanced Embedded Systems,Enforced\n",
        encoding="utf-8",
    )
    wn25.write_text(
        header + "Winter 2025,PSYCH,240,Introduction to Cognitive Psychology,Enforced\n",
        encoding="utf-8",
    )
    fa25.write_text(
        header
        + "Fall 2025,PSYCH,240,Introduction to Cognitive Psychology,Advisory\n"
        + "Fall 2025,EECS,473,Advanced Embedded Systems,Enforced\n",
        encoding="utf-8",
    )
    wn26.write_text(
        header + "Winter 2026,PSYCH,240,Introduction to Cognitive Psychology,Enforced\n",
        encoding="utf-8",
    )

    parsed = parse_ro_csv_files([fa24, wn25, fa25, wn26])
    assert parsed["PSYCH 240"]["offering_cadence"] == "Every Fall & Winter"
    assert parsed["PSYCH 240"]["prereq_flag"] == "both"
    assert parsed["PSYCH 240"]["historical_terms"] == ["FA24", "WN25", "FA25", "WN26"]
    assert parsed["EECS 473"]["offering_cadence"] == "Usually Fall only"
    assert parsed["EECS 473"]["prereq_flag"] == "enforced"

    data_dir = tmp_path / "data"
    store = _seed_store(data_dir)
    store.save_subject_catalog(
        "2610", "LSA", "PSYCH", [{"catalog_number": "240", "short_title": "Intro Cog Psych"}]
    )
    store.save_ro_schedule(parsed)

    out_dir = tmp_path / "sharded"
    export_sharded_catalog(load_all_programs(), store, out_dir)
    psych_shard = json.loads((out_dir / "subjects" / "PSYCH.json").read_text(encoding="utf-8"))
    assert psych_shard["PSYCH 240"]["offering_cadence"] == "Every Fall & Winter"
    assert psych_shard["PSYCH 240"]["prereq_flag"] == "both"
    assert psych_shard["PSYCH 240"]["historical_terms"] == ["FA24", "WN25", "FA25", "WN26"]


def test_compare_atlas_prereqs(tmp_path: Path):
    from umflow.graph.builder import CourseCatalog
    from umflow.parser.atlas_parser import compare_atlas_prereqs

    data_dir = tmp_path / "data"
    store = _seed_store(data_dir)
    store.save_subject_catalog(
        "2610", "LSA", "PSYCH", [{"catalog_number": "240", "short_title": "Intro Cog Psych"}]
    )
    catalog = CourseCatalog(load_all_programs()["ce"], store)

    atlas_payload = {
        "EECS 370": {
            "enforced_raw": "(EECS 203 or EECS 270) and EECS 280"
        },
        "EECS 281": {
            "enforced_raw": "EECS 280 and EECS 203 and EECS 270"
        },
        "PSYCH 240": {
            "enforced_raw": "PSYCH 111 or PSYCH 112"
        },
    }
    report = compare_atlas_prereqs(catalog.all_courses(), atlas_payload)
    assert report["checked"] == 3
    assert [m["code"] for m in report["matches"]] == ["EECS 370"]
    assert [d["code"] for d in report["discrepancies"]] == ["EECS 281"]
    assert report["discrepancies"][0]["only_in_atlas"] == ["EECS 270"]
    assert [n["code"] for n in report["newly_enriched"]] == ["PSYCH 240"]


def test_cross_listings_discovery_filters_cl_only_and_exports(tmp_path: Path):
    import json
    import httpx
    from umflow.api.soc_client import SOCClient
    from umflow.export.json_export import export_sharded_catalog

    data_dir = tmp_path / "data"
    store = _seed_store(data_dir)
    store.save_subject_catalog(
        "2610", "LSA", "MATH", [{"catalog_number": "425", "short_title": "Intro Probability"}]
    )
    store.save_subject_catalog(
        "2610", "LSA", "STATS", [{"catalog_number": "425", "short_title": "Intro Probability"}]
    )

    def handler(request: httpx.Request) -> httpx.Response:
        p = request.url.path
        if p.endswith("/oauth2/token"):
            return httpx.Response(200, json={"access_token": "tok", "expires_in": 3600})
        if p.endswith("/Subjects/MATH/CatalogNbrs/425/Sections"):
            return httpx.Response(
                200,
                json={
                    "getSOCSectionsResponse": {
                        "Section": [
                            {
                                "SectionNumber": "001",
                                "SectionType": "LEC",
                                "ClassNumber": 11380,
                                "CreditHours": 3,
                                "CombinedSectionID": "C",
                                "EnrollmentCapacity": 100,
                                "EnrollmentTotal": 90,
                            },
                            {
                                "SectionNumber": "002",
                                "SectionType": "LEC",
                                "ClassNumber": 11381,
                                "CreditHours": 3,
                                "CombinedSectionID": "C",
                                "EnrollmentCapacity": 100,
                                "EnrollmentTotal": 85,
                            },
                        ]
                    }
                },
            )
        if p.endswith("/Classes/11380/CombinedSections"):
            return httpx.Response(
                200,
                json={
                    "getSOCCombSctnsByNbrResponse": {
                        "CombinedType": "CL",
                        "CombinedTypeDescr": "Cross-listing",
                        "ClassCombined": [
                            {"ClassNumber": 11380, "SubjectCode": "MATH", "CatalogNumber": 425},
                            {"ClassNumber": 11588, "SubjectCode": "STATS", "CatalogNumber": 425},
                        ],
                    }
                },
            )
        if p.endswith("/Subjects/EECS/CatalogNbrs/281/Sections"):
            return httpx.Response(
                200,
                json={
                    "getSOCSectionsResponse": {
                        "Section": [
                            {
                                "SectionNumber": "004",
                                "SectionType": "LEC",
                                "ClassNumber": 29679,
                                "CreditHours": 4,
                                "CombinedSectionID": "C",
                                "EnrollmentCapacity": 50,
                                "EnrollmentTotal": 40,
                            }
                        ]
                    }
                },
            )
        if p.endswith("/Classes/29679/CombinedSections"):
            return httpx.Response(
                200,
                json={
                    "getSOCCombSctnsByNbrResponse": {
                        "CombinedType": "UG",
                        "CombinedTypeDescr": "Undergrad/Grad",
                        "ClassCombined": [
                            {"ClassNumber": 29679, "SubjectCode": "EECS", "CatalogNumber": 281},
                            {"ClassNumber": 30594, "SubjectCode": "EECS", "CatalogNumber": 403},
                        ],
                    }
                },
            )
        return httpx.Response(404)

    http_client = httpx.Client(transport=httpx.MockTransport(handler))
    with SOCClient(store, api_key="k", api_secret="s", http_client=http_client) as client:
        cl_math = client.discover_course_cross_listings("2610", "LSA", "MATH 425")
        assert cl_math == ["STATS 425"]
        # UG bridge must NOT be treated as a strict cross-listing
        cl_281 = client.discover_course_cross_listings("2610", "ENG", "EECS 281")
        assert cl_281 == []

    out_dir = tmp_path / "sharded"
    export_sharded_catalog(load_all_programs(), store, out_dir)
    math_shard = json.loads((out_dir / "subjects" / "MATH.json").read_text(encoding="utf-8"))
    stats_shard = json.loads((out_dir / "subjects" / "STATS.json").read_text(encoding="utf-8"))
    eecs_shard = json.loads((out_dir / "subjects" / "EECS.json").read_text(encoding="utf-8"))
    assert math_shard["MATH 425"]["cross_listed"] == ["STATS 425"]
    assert stats_shard["STATS 425"]["cross_listed"] == ["MATH 425"]
    assert "cross_listed" not in eecs_shard["EECS 281"]






