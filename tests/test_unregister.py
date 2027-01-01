import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

from src.app import activities, app


class UnregisterTests(unittest.TestCase):
    def setUp(self):
        self.activities_patch = patch.dict(
            activities,
            {
                "Chess Club": {
                    "description": "Chess",
                    "schedule": "Fridays",
                    "max_participants": 2,
                    "participants": ["student@example.com", "other@example.com"],
                }
            },
            clear=True,
        )
        self.activities_patch.start()
        self.addCleanup(self.activities_patch.stop)
        self.client = TestClient(app)

    def test_unregister_removes_only_the_requested_participant(self):
        response = self.client.delete(
            "/activities/Chess%20Club/signup", params={"email": "student@example.com"}
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            self.client.get("/activities").json()["Chess Club"]["participants"],
            ["other@example.com"],
        )

    def test_unknown_activity_and_participant_return_not_found(self):
        missing_activity = self.client.delete(
            "/activities/Unknown/signup", params={"email": "student@example.com"}
        )
        missing_participant = self.client.delete(
            "/activities/Chess%20Club/signup", params={"email": "absent@example.com"}
        )

        self.assertEqual(missing_activity.status_code, 404)
        self.assertEqual(missing_participant.status_code, 404)
        self.assertEqual(
            self.client.get("/activities").json()["Chess Club"]["participants"],
            ["student@example.com", "other@example.com"],
        )

    def test_removing_last_participant_leaves_activity_empty(self):
        for email in ("student@example.com", "other@example.com"):
            response = self.client.delete(
                "/activities/Chess%20Club/signup", params={"email": email}
            )
            self.assertEqual(response.status_code, 200)

        self.assertEqual(
            self.client.get("/activities").json()["Chess Club"]["participants"], []
        )
        response = self.client.delete(
            "/activities/Chess%20Club/signup", params={"email": "other@example.com"}
        )
        self.assertEqual(response.status_code, 404)


if __name__ == "__main__":
    unittest.main()
