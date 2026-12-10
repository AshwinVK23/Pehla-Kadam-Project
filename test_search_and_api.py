from http.server import HTTPServer
import json
import threading
from urllib.error import HTTPError
from urllib.request import urlopen

from jobfeed.api import JobFeedHandler
from jobfeed.feed import dedupe, min_years, normalize_city, search


SAMPLE_JOBS = [
    {
        "id": "1",
        "title": "Data Analyst",
        "company": "Acme",
        "city": "pune",
        "experience": "0-2 yrs",
        "posted_on": "2026-11-10",
    },
    {
        "id": "2",
        "title": "Senior Data Analyst",
        "company": "Beta",
        "city": "Pune",
        "experience": "4-6 years",
        "posted_on": "2026-11-25",
    },
    {
        "id": "3",
        "title": "Junior Analyst",
        "company": "Gamma",
        "city": "bangalore",
        "experience": "1-3 years",
        "posted_on": "2026-11-20",
    },
    {
        "id": "4",
        "title": "Backend Intern",
        "company": "Delta",
        "city": "PUNE",
        "experience": "Internship",
        "posted_on": "2026-11-22",
    },
    {
        "id": "5",
        "title": None,
        "company": "Epsilon",
        "city": None,
        "experience": None,
    },
]


def test_experience_variations():
    assert min_years("0-2 yrs") == 0
    assert min_years("0 - 1 yr") == 0
    assert min_years("0 to 1 year") == 0
    assert min_years("1-3 years") == 1
    assert min_years("2+ years") == 2
    assert min_years("Fresher") == 0
    assert min_years("Freshers welcome") == 0
    assert min_years("Summer Internship") == 0
    assert min_years(None) is None
    assert min_years("") is None
    assert min_years(123) is None
    assert min_years([]) is None


def test_city_normalization_edge_cases():
    assert normalize_city("  PUNE ") == "Pune"
    assert normalize_city("bengaluru") == "Bengaluru"
    assert normalize_city("Bangalore") == "Bengaluru"
    assert normalize_city("blr") == "Bengaluru"
    assert normalize_city("Delhi") == "New Delhi"
    assert normalize_city("navi  mumbai") == "Mumbai"
    assert normalize_city("") == ""
    assert normalize_city(None) == ""
    assert normalize_city(123) == ""


def test_dedupe_edge_cases():
    jobs = [
        {"company": "Acme Labs", "title": "Data Analyst", "city": "bangalore", "url": "https://x/1"},
        {"company": "  acme   labs ", "title": "DATA   ANALYST", "city": "Bengaluru", "url": "https://x/1?utm_source=feed"},
        {"company": "Acme Labs", "title": "Data Analyst", "city": "BLR", "url": "https://x/1?ref=jobboard"},
        {},
        {"company": None, "title": None, "city": None},
    ]
    deduped = dedupe(jobs)
    assert len(deduped) == 2
    assert deduped[0]["url"] == "https://x/1"


def test_search_filters_and_sorts_newest_first():
    res = search(SAMPLE_JOBS, city="pune")
    assert [j["id"] for j in res] == ["4", "1"]

    res_q = search(SAMPLE_JOBS, city="PUNE", role_contains="ANALYST")
    assert [j["id"] for j in res_q] == ["1"]

    res_all = search(SAMPLE_JOBS, city="Pune", role_contains="analyst", fresher_only=False)
    assert [j["id"] for j in res_all] == ["2", "1"]

    res_blr = search(SAMPLE_JOBS, city="Bengaluru")
    assert [j["id"] for j in res_blr] == ["3"]


def test_search_handles_empty_and_malformed_inputs():
    assert search([]) == []
    malformed = [
        {},
        {"title": None, "company": None, "city": None, "experience": None, "posted_on": None},
        {"title": "Analyst", "company": "Co", "city": "Pune", "experience": "0-1 yr", "posted_on": "2026-11-01"},
        {"title": 123, "company": 456, "city": 789, "experience": 0, "posted_on": 20261202},
    ]
    res = search(malformed, city=123, role_contains=456)
    assert len(res) == 1
    assert res[0]["title"] == "Analyst"


def test_http_api_endpoints():
    JobFeedHandler.jobs_data = SAMPLE_JOBS
    server = HTTPServer(("127.0.0.1", 0), JobFeedHandler)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()

    try:
        with urlopen(f"http://127.0.0.1:{port}/jobs") as resp:
            assert resp.status == 200
            assert resp.headers.get("Content-Type", "").startswith("application/json")
            data = json.loads(resp.read().decode("utf-8"))
            assert data["count"] == 3
            assert [j["id"] for j in data["jobs"]] == ["4", "3", "1"]

        with urlopen(f"http://127.0.0.1:{port}/jobs?city=&q=") as resp:
            assert resp.status == 200
            empty_data = json.loads(resp.read().decode("utf-8"))
            assert [j["id"] for j in empty_data["jobs"]] == ["4", "3", "1"]

        with urlopen(f"http://127.0.0.1:{port}/jobs?q=data%20analyst") as resp:
            assert resp.status == 200
            encoded_data = json.loads(resp.read().decode("utf-8"))
            assert encoded_data["count"] == 1
            assert encoded_data["jobs"][0]["id"] == "1"

        with urlopen(f"http://127.0.0.1:{port}/jobs?city=Pune&q=analyst") as resp:
            assert resp.status == 200
            assert resp.headers.get("Content-Type", "").startswith("application/json")
            data = json.loads(resp.read().decode("utf-8"))
            assert data["count"] == 1
            assert data["jobs"][0]["id"] == "1"

        try:
            urlopen(f"http://127.0.0.1:{port}/unknown")
            assert False, "Expected 404"
        except HTTPError as err:
            assert err.code == 404

        try:
            urlopen(f"http://127.0.0.1:{port}/jobs?fresher_only=maybe")
            assert False, "Expected 400"
        except HTTPError as err:
            assert err.code == 400
    finally:
        JobFeedHandler.jobs_data = None
        server.shutdown()
        server.server_close()
