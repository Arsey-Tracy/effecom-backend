from rest_framework.test import APITestCase


class SignTranslationApiTests(APITestCase):
    def test_status_reports_model_as_under_development(self):
        response = self.client.get("/api/v1/slt/status/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["status"], "under_development")
        self.assertFalse(response.data["model_available"])
        self.assertEqual(response.data["target_language"]["code"], "usl")

    def test_translation_request_validates_and_reports_unavailable_model(self):
        response = self.client.post(
            "/api/v1/slt/translate/",
            {"text": "Hello", "source_language": "eng"},
            format="json",
        )

        self.assertEqual(response.status_code, 503)
        self.assertEqual(
            response.data["error"]["code"],
            "sign_model_unavailable",
        )
        self.assertEqual(
            response.data["error"]["details"]["status"],
            "under_development",
        )

    def test_translation_request_rejects_unsupported_source_language(self):
        response = self.client.post(
            "/api/v1/slt/translate/",
            {"text": "Hello", "source_language": "fra"},
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.data["error"]["code"], "validation_error")

    def test_translation_request_rejects_unsupported_target_language(self):
        response = self.client.post(
            "/api/v1/slt/translate/",
            {
                "text": "Hello",
                "source_language": "eng",
                "target_language": "eng",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.data["error"]["code"], "validation_error")
