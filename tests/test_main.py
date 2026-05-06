import json
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_screen_resume():
    requirements = {
        "required_skills": ["python", "machine learning"],
        "min_years_experience": 3,
        "education": ["bachelor", "master"],
    }
    response = client.post(
        "/screen",
        data={"requirements": json.dumps(requirements)},
        files={"resume": ("resume.txt", "Python developer with 5 years experience in machine learning and a Master degree.", "text/plain")},
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["score"] >= 0
    assert payload["details"]["required_skill_count"] == 2
    assert "python" in payload["details"]["matched_skills"]
