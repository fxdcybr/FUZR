
import unittest
from unittest.mock import MagicMock, patch

from fuzr.core.runner import run_http, validate_target_url
from fuzr.core.results import build_summary


class RunnerTests(unittest.TestCase):
    @patch("fuzr.core.runner.validate_target_url")
    @patch("fuzr.core.runner.requests.Session")
    def test_get_parameter_and_classification(self, session_class, validate):
        session = MagicMock()
        session_class.return_value = session
        response = MagicMock()
        response.status_code = 500
        response.content = b"error"
        session.get.return_value = response

        result = run_http(
            "http://127.0.0.1/search",
            "q",
            ["x"],
            delay=0.1,
        )

        self.assertEqual(result[0]["status"], "server_error")
        session.get.assert_called_once()
        validate.assert_called_once()

    @patch("fuzr.core.runner.validate_target_url")
    @patch("fuzr.core.runner.requests.Session")
    def test_post_form(self, session_class, validate):
        session = MagicMock()
        session_class.return_value = session
        response = MagicMock()
        response.status_code = 200
        response.content = b"ok"
        session.post.return_value = response

        result = run_http(
            "http://127.0.0.1/form",
            "name",
            ["x"],
            method="POST",
            body_mode="form",
            base_data={"submit": "yes"},
            delay=0.1,
        )

        self.assertEqual(result[0]["status"], "ok")
        self.assertEqual(
            session.post.call_args.kwargs["data"],
            {"submit": "yes", "name": "x"},
        )

    @patch("fuzr.core.runner.validate_target_url")
    @patch("fuzr.core.runner.requests.Session")
    def test_post_json(self, session_class, validate):
        session = MagicMock()
        session_class.return_value = session
        response = MagicMock()
        response.status_code = 201
        response.content = b"ok"
        session.post.return_value = response

        run_http(
            "http://127.0.0.1/api",
            "username",
            ["x"],
            method="POST",
            body_mode="json",
            base_data={"role": "user"},
            delay=0.1,
        )

        self.assertEqual(
            session.post.call_args.kwargs["json"],
            {"role": "user", "username": "x"},
        )

    def test_reject_invalid_url_scheme(self):
        with self.assertRaises(ValueError):
            validate_target_url("ftp://127.0.0.1")

    def test_summary(self):
        summary = build_summary([
            {"status": "ok"},
            {"status": "client_error"},
            {"status": "server_error"},
            {"status": "timeout"},
            {"status": "request_error"},
        ])

        self.assertEqual(summary["total"], 5)
        self.assertEqual(summary["passed"], 1)
        self.assertEqual(summary["client_errors"], 1)
        self.assertEqual(summary["server_errors"], 1)
        self.assertEqual(summary["timeouts"], 1)
        self.assertEqual(summary["other_errors"], 1)


if __name__ == "__main__":
    unittest.main()
