import unittest

from app import create_app


class AirGuardDashboardAPITests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = create_app()
        cls.app.config.update(TESTING=True)
        cls.client = cls.app.test_client()

    def test_dashboard_loads(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Exposure Calendar", response.data)

    def test_latest_reading_has_project_score(self):
        response = self.client.get("/api/latest-reading")
        self.assertEqual(response.status_code, 200)
        payload = response.get_json()
        self.assertTrue(payload["success"])
        reading = payload["reading"]
        if reading:
            score = reading.get("exposure_score")
            self.assertIsNotNone(score)
            self.assertGreaterEqual(float(score), 0)
            self.assertLessEqual(float(score), 100)

    def test_accumulation_response_matches_frontend_fields(self):
        response = self.client.get("/api/exposure-accumulation")
        self.assertEqual(response.status_code, 200)
        payload = response.get_json()
        self.assertTrue(payload["success"])
        result = payload["accumulation"]
        self.assertIn("budget_used", result)
        self.assertIn("budget_remaining", result)
        self.assertIn("reading_count", result)

    def test_fingerprint_includes_averages(self):
        response = self.client.get("/api/exposure-fingerprint")
        self.assertEqual(response.status_code, 200)
        payload = response.get_json()
        self.assertTrue(payload["success"])
        fingerprint = payload["fingerprint"]
        for field in ("average_pm25", "average_pm10", "average_co", "average_co2"):
            self.assertIn(field, fingerprint)

    def test_monitoring_duration_handles_timestamp_offsets(self):
        response = self.client.get("/api/exposure-monitoring-duration")
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.get_json()["success"])

    def test_calendar_returns_actual_reading_fields(self):
        response = self.client.get("/api/exposure-calendar")
        self.assertEqual(response.status_code, 200)
        payload = response.get_json()
        self.assertTrue(payload["success"])
        for day in payload["calendar"]:
            self.assertIn("date", day)
            self.assertIn("reading_count", day)
            self.assertIn("average_exposure", day)


if __name__ == "__main__":
    unittest.main()
