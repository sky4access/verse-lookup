import json
import unittest

from lambda_app import handler


class LambdaHandlerTests(unittest.TestCase):
    def test_health(self):
        response = handler(_event("GET", "/health"))
        self.assertEqual(response["statusCode"], 200)
        self.assertEqual(json.loads(response["body"]), {"ok": True})

    def test_page(self):
        response = handler(_event("GET", "/"))
        self.assertEqual(response["statusCode"], 200)
        self.assertIn("text/html", response["headers"]["content-type"])
        self.assertIn("Verse lookup", response["body"])

    def test_lookup(self):
        response = handler(_event("POST", "/api/lookup", {"text": "John 1:1"}))
        self.assertEqual(response["statusCode"], 200)
        data = json.loads(response["body"])
        self.assertTrue(data["results"][0]["ok"])
        self.assertIn("In the beginning", data["results"][0]["text"])

    def test_missing_path(self):
        response = handler(_event("GET", "/missing"))
        self.assertEqual(response["statusCode"], 404)


def _event(method: str, path: str, payload: dict | None = None) -> dict:
    body = json.dumps(payload) if payload is not None else None
    return {
        "rawPath": path,
        "requestContext": {"http": {"method": method, "path": path}},
        "body": body,
        "isBase64Encoded": False,
    }


if __name__ == "__main__":
    unittest.main()
