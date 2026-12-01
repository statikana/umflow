"""Unit tests for CourseCatalog graph building and Mermaid flowchart export."""

from pathlib import Path

from umflow.config import load_degree_config
from umflow.export.mermaid import export_mermaid
from umflow.graph.builder import CourseCatalog
from umflow.models import RawBulletinCourse, TermInfo
from umflow.storage.store import DataStore


def _make_seeded_catalog(tmp_path: Path) -> CourseCatalog:
    cfg = load_degree_config("config/ce_program.yaml")
    store = DataStore(tmp_path / "data")
    store.save_terms(
        [
            TermInfo("2610", "Fall 2026", "FA 2026"),
            TermInfo("2620", "Winter 2027", "WN 2027"),
        ]
    )
    store.save_subject_catalog(
        "2610",
        "ENG",
        "EECS",
        [
            {"catalog_number": "203", "short_title": "Discrete Math"},
            {"catalog_number": "270", "short_title": "Intro Logic Design"},
            {"catalog_number": "280", "short_title": "Prog & Intro Data Struct"},
            {"catalog_number": "281", "short_title": "Data Struct & Alg"},
            {"catalog_number": "370", "short_title": "Intro Computer Org"},
            {"catalog_number": "373", "short_title": "Intro Embedded Sys"},
            {"catalog_number": "473", "short_title": "Adv Embedded Sys"},
            {"catalog_number": "445", "short_title": "Intro Machine Learning"},
        ],
    )
    store.save_bulletin_slug_courses(
        "eecs",
        [
            RawBulletinCourse(
                "EECS 203",
                "Discrete Mathematics",
                "4",
                "None",
                "MATH 115 or 116 or 215",
            ),
            RawBulletinCourse(
                "EECS 215",
                "Intro to Electronic Circuits",
                "4",
                "None",
                "MATH 116 and ENGR 101 and (preceded or accompanied by: PHYSICS 240)",
            ),
            RawBulletinCourse(
                "EECS 270",
                "Intro to Logic Design",
                "4",
                "None",
                "ENGR 101 or (preceded or accompanied by EECS 280)",
            ),
            RawBulletinCourse(
                "EECS 280",
                "Programming & Intro Data Structures",
                "4",
                "None",
                "ENGR 101 or EECS 183",
            ),
            RawBulletinCourse(
                "EECS 281",
                "Data Structures & Algorithms",
                "4",
                "EECS 201",
                "(EECS 203 or MATH 465) and EECS 280",
            ),
            RawBulletinCourse(
                "EECS 370",
                "Intro to Computer Organization",
                "4",
                "None",
                "(EECS 203 or EECS 270 or MATH 465) and EECS 280",
            ),
            RawBulletinCourse(
                "EECS 373",
                "Intro to Embedded System Design",
                "4",
                "None",
                "(EECS 270 or CMPTRSC 270) and (EECS 370 or CMPTRSC 370) and junior or above",
            ),
            RawBulletinCourse(
                "EECS 473",
                "Advanced Embedded Systems",
                "4",
                "None",
                "EECS 373 and (EECS 215 or EECS 281)",
            ),
            # Arbitrary course NOT in config/ce_program.yaml
            RawBulletinCourse(
                "EECS 445",
                "Introduction to Machine Learning",
                "4",
                "None",
                "EECS 281 and (MATH 214 or MATH 217 or MATH 417)",
            ),
        ],
    )
    return CourseCatalog(cfg, store)


def test_on_demand_course_graph_for_ce_mde_course(tmp_path: Path):
    catalog = _make_seeded_catalog(tmp_path)
    graph = catalog.build_course_graph("eecs 473")
    assert graph.target_course == "EECS 473"
    assert {"EECS 473", "EECS 373", "EECS 370", "EECS 270", "EECS 280", "EECS 215", "EECS 281", "ENGR 101"}.issubset(
        graph.courses.keys()
    )

    mmd = export_mermaid(graph, direction="TD", include_legend=True)
    assert "flowchart TD" in mmd
    assert "EECS_473" in mmd and "targetCourse" in mmd
    assert "★ MDE" in mmd
    assert "FA26" in mmd
    # Enforced OR choice between EECS 203 and EECS 270 -> EECS 370
    assert '{{"OR"}}:::orNode' in mmd
    # Enforced co-req edge for PHYSICS 240 -> EECS 215
    assert "PHYSICS_240 -->|co-req| EECS_215" in mmd
    # Advisory edge EECS 201 -.-> EECS 281
    assert "EECS_201 -.-> EECS_281" in mmd


def test_on_demand_course_graph_for_arbitrary_non_ce_course(tmp_path: Path):
    catalog = _make_seeded_catalog(tmp_path)
    graph = catalog.build_course_graph("EECS 445", include_advisory=False)
    assert graph.target_course == "EECS 445"
    assert {"EECS 445", "EECS 281", "EECS 203", "EECS 280", "MATH 214", "MATH 217"}.issubset(
        graph.courses.keys()
    )
    # MATH 417 should be pruned because MATH 214 and MATH 217 are in scope
    assert "MATH 417" not in graph.courses

    mmd = export_mermaid(graph, include_legend=False)
    assert "EECS_445" in mmd
    assert "targetCourse" in mmd
    assert "legend" not in mmd


def test_course_graph_with_unlocks(tmp_path: Path):
    catalog = _make_seeded_catalog(tmp_path)
    graph = catalog.build_course_graph("EECS 373", include_unlocks=True, include_advisory=False)
    assert "EECS 473" in graph.courses
    assert "EECS 370" in graph.courses
