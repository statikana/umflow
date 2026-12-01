"""Unit tests for the UMich prerequisite AST parser & scope simplifier."""

from umflow.models import AndExpr, CourseRef, OrExpr
from umflow.parser.prereq_parser import parse_prerequisite, simplify_expr_for_scope

CE_SCOPE = {
    "MATH 115",
    "MATH 116",
    "MATH 215",
    "MATH 216",
    "MATH 214",
    "MATH 217",
    "PHYSICS 140",
    "PHYSICS 240",
    "ENGR 101",
    "EECS 203",
    "EECS 215",
    "EECS 216",
    "EECS 270",
    "EECS 280",
    "EECS 281",
    "EECS 301",
    "EECS 312",
    "EECS 370",
    "EECS 373",
    "EECS 427",
    "EECS 470",
    "EECS 473",
    "EECS 482",
    "TCHNCLCM 300",
}


def test_eecs_203_implicit_math_inheritance_and_ladder_collapse():
    raw = (
        "MATH 115 or 116 or 119 or 120 or 121 or 156 or 175 or 176 or 185 or 186 "
        "or 214 or 215 or 216 or 217 or 255 or 256 or 285 or 286 or 295 or 296 "
        "or 417 or 419 or ROB 201; (C or better, No OP/F). "
        "Minimum grade requirement of 'C' for enforced prerequisite."
    )
    parsed = parse_prerequisite(raw)
    assert parsed.expr is not None
    refs = parsed.expr.referenced_courses()
    assert {"MATH 115", "MATH 116", "MATH 215", "ROB 201"}.issubset(refs)

    simplified = simplify_expr_for_scope(parsed.expr, CE_SCOPE)
    assert simplified == CourseRef("MATH 115")


def test_eecs_215_coreq_propagation_and_and_or():
    raw = (
        "(MATH 116 or MATH 121 or MATH 156) and "
        "(ENGR 101 or ENGR 151 or EECS 180 or EECS 183 or preceded or accompanied by EECS 280) and "
        "(preceded or accompanied by: PHYSICS 240 or PHYSICS 260); No OP/F."
    )
    parsed = parse_prerequisite(raw)
    assert isinstance(parsed.expr, AndExpr)

    simplified = simplify_expr_for_scope(parsed.expr, CE_SCOPE)
    assert simplified == AndExpr(
        (
            CourseRef("MATH 116", coreq=False),
            OrExpr((CourseRef("ENGR 101", coreq=False), CourseRef("EECS 280", coreq=True))),
            CourseRef("PHYSICS 240", coreq=True),
        )
    )


def test_eecs_216_advisory_coreq_and_enforced():
    adv = parse_prerequisite("Preceded or accompanied by MATH 216.")
    assert adv.expr == CourseRef("MATH 216", coreq=True)

    enf = parse_prerequisite("EECS 215 or EECS 314 or BIOMEDE 211; No OP/F.")
    simplified = simplify_expr_for_scope(enf.expr, CE_SCOPE)
    assert simplified == CourseRef("EECS 215")


def test_eecs_370_parenthesized_or_and():
    raw = (
        "(EECS 203 or EECS 270 or MATH 465 or MATH 565) and EECS 280; No OP/F. "
        'Minimum grade requirement of "C" for enforced prerequisite.'
    )
    parsed = parse_prerequisite(raw)
    simplified = simplify_expr_for_scope(parsed.expr, CE_SCOPE)
    assert simplified == AndExpr(
        (
            OrExpr((CourseRef("EECS 203"), CourseRef("EECS 270"))),
            CourseRef("EECS 280"),
        )
    )


def test_eecs_373_legacy_alias_pruned_and_standing_note():
    raw = (
        "(EECS 270 or CMPTRSC 270) and (EECS 370 or CMPTRSC 370) "
        "and junior or above; No OP/F."
    )
    parsed = parse_prerequisite(raw)
    assert parsed.standing_note == "Junior or above"
    simplified = simplify_expr_for_scope(parsed.expr, CE_SCOPE)
    assert simplified == AndExpr((CourseRef("EECS 270"), CourseRef("EECS 370")))


def test_eecs_473_and_or_combo():
    raw = "EECS 373 and (EECS 215 or EECS 281); No OP/F; or graduate standing."
    parsed = parse_prerequisite(raw)
    simplified = simplify_expr_for_scope(parsed.expr, CE_SCOPE)
    assert simplified == AndExpr(
        (
            CourseRef("EECS 373"),
            OrExpr((CourseRef("EECS 215"), CourseRef("EECS 281"))),
        )
    )


def test_negative_exclusions_ignored():
    raw = "No credit in EECS 280 or EECS 281."
    parsed = parse_prerequisite(raw)
    assert parsed.expr is None

    raw2 = "Cannot receive credit for both EECS 314 and EECS 215."
    parsed2 = parse_prerequisite(raw2)
    assert parsed2.expr is None


def test_eecs_496_standing_only():
    raw = "Senior and above."
    parsed = parse_prerequisite(raw)
    assert parsed.expr is None
    assert parsed.standing_note == "Senior and above"


def test_out_of_scope_course_preserves_unknown_or_branches():
    raw = "ROB 204 or ROB 311"
    parsed = parse_prerequisite(raw)
    simplified = simplify_expr_for_scope(parsed.expr, CE_SCOPE)
    assert simplified == OrExpr((CourseRef("ROB 204"), CourseRef("ROB 311")))


def test_eecs_476_semicolon_or_and_grade_parenthetical():
    raw = (
        "(EECS 281 or EECS 291) and "
        "(EECS 245 or MATH 214 or MATH 217 or MATH 296 or MATH 417 or MATH 419 or ROB 101) "
        "(minimum grade of C or better, No OP/F); or EECS 403 (minimum grade of B or better, No OP/F); "
        "or graduate standing in CSE."
    )
    parsed = parse_prerequisite(raw)
    assert isinstance(parsed.expr, OrExpr)
    assert "EECS 403" in parsed.expr.referenced_courses()

    simplified = simplify_expr_for_scope(parsed.expr, CE_SCOPE)
    assert simplified == AndExpr(
        (
            CourseRef("EECS 281"),
            OrExpr((CourseRef("MATH 214"), CourseRef("MATH 217"))),
        )
    )


def test_ece_549_square_brackets_quantum():
    raw = '[(MATH 214 or EECS 245) and (EECS 301 or 203)] or Graduate Standing. Minimum grade requirement of "C"'
    parsed = parse_prerequisite(raw)
    simplified = simplify_expr_for_scope(parsed.expr, CE_SCOPE)
    assert simplified == AndExpr(
        (
            CourseRef("MATH 214"),
            OrExpr((CourseRef("EECS 301"), CourseRef("EECS 203"))),
        )
    )
