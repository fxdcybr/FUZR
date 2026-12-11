import unittest
from unittest.mock import MagicMock, patch

import requests

from fuzr.core.results import build_summary
from fuzr.core.runner import run_http


class HttpRunnerTests(unittest.TestCase):

    @patch("fuzr.core.runner._validate_lab_url")
    @patch("fuzr.core.runner.requests.Session")
    def test_preserves_fixed_parameters_and_fuzzes_selected_parameter(
        self, session_class, validate_url
    ):
        session = MagicMock()
        session_class.return_value = session
        response = MagicMock()
        response.status_code = 200
        response.content = b"OK"
        session.get.return_value = response

        results = run_http(
            "http://127.0.0.1/example?page=lookup",
            "username",
            ["fuzz-value"],
            delay=0,
            fixed_params={
                "password": "test",
                "submit": "View Account Details",
            },
        )

        validate_url.assert_called_once()
        session.get.assert_called_once_with(
            "http://127.0.0.1/example?page=lookup",
            params={
                "password": "test",
                "submit": "View Account Details",
                "username": "fuzz-value",
            },
            timeout=3.0,
            allow_redirects=False,
        )
        self.assertEqual(results[0]["status"], "ok")
        session.close.assert_called_once()

    @patch("fuzr.core.runner._validate_lab_url")
    @patch("fuzr.core.runner.requests.Session")
    def test_classifies_http_500_as_server_error(
        self, session_class, validate_url
    ):
        session = MagicMock()
        session_class.return_value = session
        response = MagicMock()
        response.status_code = 500
        response.content = b"Server error"
        session.get.return_value = response

        results = run_http(
            "http://127.0.0.1/",
            "input",
            ["test"],
            delay=0,
        )

        self.assertEqual(results[0]["status"], "server_error")
        self.assertEqual(results[0]["http_status"], 500)

    def test_rejects_fuzzed_parameter_as_fixed_parameter(self):
        with self.assertRaises(ValueError):
            run_http(
                "http://127.0.0.1/",
                "username",
                ["test"],
                delay=0,
                fixed_params={"username": "fixed"},
            )

    def test_rejects_negative_delay(self):
        with self.assertRaises(ValueError):
            run_http(
                "http://127.0.0.1/",
                "input",
                ["test"],
                delay=-0.1,
            )


class ResultSummaryTests(unittest.TestCase):

    def test_counts_execution_errors_as_other_errors(self):
        summary = build_summary([
            {"status": "ok"},
            {"status": "execution_error"},
            {"status": "request_error"},
            {"status": "crash"},
        ])

        self.assertEqual(summary["total"], 4)
        self.assertEqual(summary["passed"], 1)
        self.assertEqual(summary["crashes"], 1)
        self.assertEqual(summary["other_errors"], 2)


if __name__ == "__main__":
    unittest.main()
