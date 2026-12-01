"""Unit tests for the UMich CoE Bulletin HTML parser."""

from umflow.scraper.bulletin import parse_bulletin_html

SAMPLE_HTML = """
<html><body>
<p class="wp-block-paragraph"><strong>EECS 281. Data Structures and Algorithms</strong><br>
<em><em>Advisory Prerequisite: EECS 201 and minimum GPA of 2.5 over the best grade for each enforced prerequisite. Enforced </em>Prerequisite: (EECS 203 or MATH 465 or MATH 565) and EECS 280; No OP/F. Minimum grade requirement of &#8220;C&#8221; for enforced prerequisite. (4 credits)</em><br>
Introduction to algorithm analysis and O-notation. <a href="https://atlas.ai.umich.edu/course/EECS%20281/">CourseProfile (ATLAS)</a></p>

<p class="wp-block-paragraph"><strong>EECS 370. Introduction to Computer Organization</strong><br>
<em>Advisory Prerequisite: None. Enforced Prerequisite: (EECS 203 or EECS 270 or MATH 465 or MATH 565) and EECS 280; No OP/F. (4 credits)</em><br>
Basic concepts of computer organization and hardware. <a href="https://atlas.ai.umich.edu/course/EECS%20370/">CourseProfile (ATLAS)</a></p>

<p class="wp-block-paragraph"><strong>EECS 183. Elementary Programming Concepts</strong><br>
<em>Advisory Prerequisite: None. Enforced Prerequisite: No credit in EECS 280 or EECS 281. Credit Exclusions: Student may only receive credit for one course, EECS 180 or EECS 183 or ENGR 101. (4 credits)</em><br>
Fundamental concepts of programming.</p>

<p>Unrelated paragraph mentioning <strong>EECS 280.</strong> in the middle of text.</p>
</body></html>
"""


def test_parse_bulletin_handles_nested_em_and_exclusions():
    courses = {c.code: c for c in parse_bulletin_html(SAMPLE_HTML, source_slug="eecs")}
    assert set(courses.keys()) == {"EECS 281", "EECS 370", "EECS 183"}

    c281 = courses["EECS 281"]
    assert c281.title == "Data Structures and Algorithms"
    assert c281.credits_text == "4"
    assert "EECS 201" in c281.advisory_raw
    assert "(EECS 203 or MATH 465 or MATH 565) and EECS 280" in c281.enforced_raw
    assert "O-notation" in c281.description
    assert "CourseProfile" not in c281.description

    c370 = courses["EECS 370"]
    assert c370.advisory_raw == "None"
    assert "EECS 270" in c370.enforced_raw

    c183 = courses["EECS 183"]
    assert "Credit Exclusions" not in c183.enforced_raw
