import pytest
from fastapi.testclient import TestClient
from main import app, jobs, jobs_lock

@pytest.fixture
def client():
    """
    TestClient is a testing tool provided by FastAPI.
    It allows us to make requests to our API without running a real server.
    """
    return TestClient(app)

@pytest.fixture(autouse=True)
def clear_jobs():
    """
    This is an automatic fixture that runs before EVERY test.
    It wipes the `jobs` dictionary clean so that one test's 
    data doesn't interfere with the next test's data.
    """
    with jobs_lock:
        jobs.clear()
