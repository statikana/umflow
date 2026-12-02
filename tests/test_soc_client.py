"""Unit tests for SOCClient OAuth, fetch-once persistent storage, and refresh behavior."""

from pathlib import Path
import httpx

from umflow.api.soc_client import SOCClient
from umflow.storage.store import DataStore


def test_soc_client_fetch_once_and_refresh(tmp_path: Path):
    calls: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(f"{request.method} {request.url.path}")
        if request.url.path.endswith("/oauth2/token"):
            return httpx.Response(
                200,
                json={"access_token": "tok-123", "expires_in": 3600, "scope": "umscheduleofclasses"},
            )
        if request.url.path.endswith("/Terms"):
            return httpx.Response(
                200,
                json={
                    "getSOCTermsResponse": {
                        "Term": [
                            {
                                "TermCode": 2620,
                                "TermDescr": "Winter 2027",
                                "TermShortDescr": "WN 2027",
                            },
                            {
                                "TermCode": 2610,
                                "TermDescr": "Fall 2026",
                                "TermShortDescr": "FA 2026",
                            },
                        ]
                    }
                },
            )
        if request.url.path.endswith("/CatalogNbrs"):
            return httpx.Response(
                200,
                json={
                    "getSOCCtlgNbrsResponse": {
                        "ClassOffered": [
                            {"CatalogNumber": 370, "CourseDescr": "Intro Computer Org"}
                        ]
                    }
                },
            )
        if request.url.path.endswith("/Sections"):
            return httpx.Response(
                200,
                json={
                    "getSOCSectionsResponse": {
                        "Section": {
                            "SectionNumber": "001",
                            "SectionType": "LEC",
                            "CreditHours": 4,
                            "EnrollmentStatus": "Open",
                            "EnrollmentCapacity": 240,
                            "EnrollmentTotal": 225,
                            "WaitTotal": 5,
                        }
                    }
                },
            )
        return httpx.Response(404)

    transport = httpx.MockTransport(handler)
    store = DataStore(tmp_path / "data")

    # First run fetches and persists
    with httpx.Client(transport=transport) as http_client:
        client = SOCClient(
            store, api_key="k", api_secret="s", http_client=http_client
        )
        terms = client.get_terms()
        assert [t.term_code for t in terms] == ["2610", "2620"]
        assert terms[0].badge() == "FA26"

        cat = client.get_subject_catalog("2610", "ENG", "EECS")
        assert cat == [{"catalog_number": "370", "short_title": "Intro Computer Org"}]

        sec = client.get_course_section_summary("2610", "ENG", "EECS 370")
        assert sec == {
            "offered": True,
            "credits": "4",
            "sections": 1,
            "open_sections": 1,
            "lecture_sections": 1,
            "enrollment_capacity": 240,
            "enrollment_total": 225,
            "wait_total": 5,
            "combined_class_numbers": [],
        }
        assert client.api_calls_made == 3

    calls_after_first = len(calls)

    # Second run with a fresh client & same DataStore makes ZERO HTTP calls!
    with httpx.Client(transport=transport) as http_client:
        client2 = SOCClient(
            store, api_key="k", api_secret="s", http_client=http_client
        )
        assert [t.term_code for t in client2.get_terms()] == ["2610", "2620"]
        assert client2.get_subject_catalog("2610", "ENG", "EECS") == cat
        assert client2.get_course_section_summary("2610", "ENG", "EECS 370") == sec
        assert client2.api_calls_made == 0
        assert len(calls) == calls_after_first

        # Explicit refresh=True triggers network fetch
        client2.get_terms(refresh=True)
        assert client2.api_calls_made == 1
