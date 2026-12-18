import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

import fuzr.core.results as results_module
from fuzr.core.runner import (
    _analyze_response,
    _detect_error_signatures,
    run_http,
    validate_target_url,
)
from fuzr.core.results import build_summary, save_report


def make_response(status=200, content=b"normal response", text=None):
    response = MagicMock()
    response.status_code = status
    response.content = content
    response.text = text if text is not None else content.decode("utf-8", errors="replace")
    response.headers = {"Content-Type": "text/plain"}
    return response


class DetectionTests(unittest.TestCase):
    def test_detects_common_sql_database_errors(self):
        cases = [
            "You have an error in your SQL syntax; check MySQL manual",
            "PostgreSQL ERROR: syntax error at or near SELECT",
            "sqlite3.OperationalError: no such table: users",
            "Unclosed quotation mark after the character string",
            "ORA-00933: SQL command not properly ended",
        ]
        for body in cases:
            with self.subTest(body=body):
                self.assertIn("sql_error", _detect_error_signatures(body))

    def test_detects_stack_trace_families(self):
        cases = [
            "Traceback (most recent call last):\\n File 'app.py', line 12",
            "at Example.Controller.run(Example.java:42)",
            "goroutine 1 [running]:\\nmain.main()",
            "thread 'main' panicked at 'bad input', src/main.rs:9:2",
            "#0 /var/www/index.php(14): run()",
        ]
        for body in cases:
            with self.subTest(body=body):
                self.assertIn("stack_trace", _detect_error_signatures(body))

    def test_detects_application_exception(self):
        for body in (
            "System.NullReferenceException: Object reference not set",
            "java.lang.NullPointerException: missing object",
            "TypeError: cannot read properties of undefined",
            "Unhandled Exception: invalid operation",
        ):
            with self.subTest(body=body):
                self.assertIn("application_exception", _detect_error_signatures(body))

    def test_detects_template_errors(self):
        for body in (
            "jinja2.exceptions.TemplateSyntaxError: unexpected token",
            "Twig\\Error\\SyntaxError: unexpected end",
            "freemarker.core.ParseException: template invalid",
            "Smarty error: unable to compile template",
        ):
            with self.subTest(body=body):
                detected = _detect_error_signatures(body)
                self.assertIn("template_error", detected)
                self.assertNotIn("application_exception", detected)

    def test_detects_parser_errors(self):
        for body in (
            "JSONDecodeError: Expecting value",
            "Unexpected end of JSON input",
            "XMLSyntaxError: Opening and ending tag mismatch",
            "YAMLParserError: mapping values are not allowed",
        ):
            with self.subTest(body=body):
                self.assertIn("parser_error", _detect_error_signatures(body))

    def test_detects_filesystem_errors(self):
        for body in (
            "FileNotFoundError: [Errno 2] No such file or directory",
            "java.io.FileNotFoundException: /tmp/missing",
            "failed to open stream: Permission denied",
        ):
            with self.subTest(body=body):
                self.assertIn("filesystem_error", _detect_error_signatures(body))

    def test_detects_ldap_errors(self):
        self.assertIn("ldap_error", _detect_error_signatures("LDAP_INVALID_CREDENTIALS: code 49"))

    def test_detects_debug_and_configuration_disclosure(self):
        self.assertIn("debug_disclosure", _detect_error_signatures("You're seeing this error because you have DEBUG = True"))
        self.assertIn("configuration_disclosure", _detect_error_signatures("DB_PASSWORD=example-secret"))

    def test_does_not_flag_generic_error_word(self):
        self.assertEqual(_detect_error_signatures("The error was corrected. Everything is working normally."), [])

    def test_html_encoded_signature_is_detected(self):
        self.assertIn("sql_error", _detect_error_signatures("You have an error in your SQL syntax &amp; invalid query"))

    def test_response_analysis_reports_time_and_size(self):
        response = make_response(content=b"test-reflection" + (b"B" * 400))
        result = _analyze_response(response, "test-reflection", 100, 0.1, 2.0)
        self.assertIn("response_length_anomaly", result["findings"])
        self.assertIn("input_reflection", result["findings"])
        self.assertIn("timing_anomaly", result["findings"])
        self.assertTrue(result["timing_anomaly"])
        self.assertEqual(result["raw_baseline_length_delta"], 315)
        self.assertEqual(result["baseline_length_delta"], 300)
        self.assertEqual(result["echoed_input_bytes_removed"], len("test-reflection"))
        self.assertEqual(len(result["response_hash"]), 64)

    def test_reflected_input_alone_does_not_create_size_anomaly(self):
        fuzz_input = "ordinary-reflected-value"
        prefix = b'{"value":"'
        suffix = b'"}'
        baseline_length = len(prefix + suffix)
        body = prefix + fuzz_input.encode("utf-8") + suffix
        result = _analyze_response(
            make_response(content=body), fuzz_input, baseline_length, 0.01, 0.02
        )

        self.assertTrue(result["reflected"])
        self.assertNotIn("response_length_anomaly", result["findings"])
        self.assertEqual(result["raw_baseline_length_delta"], len(fuzz_input))
        self.assertEqual(result["baseline_length_delta"], 0)
        self.assertEqual(result["echoed_input_bytes_removed"], len(fuzz_input))
        self.assertEqual(result["echoed_input_occurrences"], 1)

    def test_json_escaped_unicode_echo_does_not_create_size_anomaly(self):
        import json

        fuzz_input = '<tag attr="value"> ☺'
        baseline_body = json.dumps({"value": ""}).encode("utf-8")
        response_body = json.dumps({"value": fuzz_input}).encode("utf-8")
        result = _analyze_response(
            make_response(content=response_body),
            fuzz_input,
            len(baseline_body),
            0.01,
            0.02,
        )

        self.assertTrue(result["reflected"])
        self.assertNotIn("response_length_anomaly", result["findings"])
        self.assertEqual(result["baseline_length_delta"], 0)
        self.assertGreater(result["echoed_input_bytes_removed"], 0)

    def test_url_encoded_echo_does_not_create_size_anomaly(self):
        from urllib.parse import quote_plus

        fuzz_input = "name with spaces & symbols/+"
        prefix, suffix = "value=", "&status=ok"
        encoded = quote_plus(fuzz_input, safe="")
        baseline_length = len((prefix + suffix).encode("utf-8"))
        body = (prefix + encoded + suffix).encode("utf-8")
        result = _analyze_response(
            make_response(content=body), fuzz_input, baseline_length, 0.01, 0.02
        )

        self.assertTrue(result["reflected"])
        self.assertNotIn("response_length_anomaly", result["findings"])
        self.assertEqual(result["baseline_length_delta"], 0)
        self.assertGreater(result["echoed_input_bytes_removed"], 0)

    def test_html_escaped_echo_does_not_create_size_anomaly(self):
        import html

        fuzz_input = '<script>alert("x")</script>'
        prefix, suffix = "<div>", "</div>"
        baseline_length = len((prefix + suffix).encode("utf-8"))
        body = (prefix + html.escape(fuzz_input, quote=True) + suffix).encode("utf-8")
        result = _analyze_response(
            make_response(content=body), fuzz_input, baseline_length, 0.01, 0.02
        )

        self.assertTrue(result["reflected"])
        self.assertNotIn("response_length_anomaly", result["findings"])
        self.assertEqual(result["baseline_length_delta"], 0)

    def test_unrelated_response_growth_remains_anomaly_after_echo_adjustment(self):
        fuzz_input = "reflected-value-123"
        prefix, suffix = b"<p>", b"</p>"
        baseline_length = len(prefix + suffix)
        body = prefix + fuzz_input.encode("utf-8") + (b"X" * 160) + suffix
        result = _analyze_response(
            make_response(content=body), fuzz_input, baseline_length, 0.01, 0.02
        )

        self.assertTrue(result["reflected"])
        self.assertIn("response_length_anomaly", result["findings"])
        self.assertEqual(result["echoed_input_bytes_removed"], len(fuzz_input))
        self.assertEqual(result["baseline_length_delta"], 160)


class RunnerTests(unittest.TestCase):
    @patch("fuzr.core.runner.time.sleep")
    @patch("fuzr.core.runner.validate_target_url")
    @patch("fuzr.core.runner.requests.Session")
    def test_get_parameter_and_classification(self, session_class, validate, sleep):
        session = MagicMock()
        session_class.return_value = session
        session.get.side_effect = [make_response(), make_response(status=500, content=b"server failure")]
        result = run_http("http://127.0.0.1/search", "q", ["x"], delay=0.1)
        self.assertEqual(result[0]["status"], "server_error")
        self.assertEqual(session.get.call_count, 2)
        self.assertFalse(session.get.call_args.kwargs["allow_redirects"])
        validate.assert_called_once()

    @patch("fuzr.core.runner.time.sleep")
    @patch("fuzr.core.runner.validate_target_url")
    @patch("fuzr.core.runner.requests.Session")
    def test_post_form(self, session_class, validate, sleep):
        session = MagicMock()
        session_class.return_value = session
        session.post.side_effect = [make_response(), make_response()]
        result = run_http(
            "http://127.0.0.1/form", "name", ["x"], method="POST",
            body_mode="form", base_data={"submit": "yes"}, delay=0.1,
        )
        self.assertEqual(result[0]["status"], "ok")
        self.assertEqual(session.post.call_args.kwargs["data"], {"submit": "yes", "name": "x"})

    @patch("fuzr.core.runner.time.sleep")
    @patch("fuzr.core.runner.validate_target_url")
    @patch("fuzr.core.runner.requests.Session")
    def test_post_json(self, session_class, validate, sleep):
        session = MagicMock()
        session_class.return_value = session
        session.post.side_effect = [make_response(), make_response()]
        run_http(
            "http://127.0.0.1/api", "username", ["x"], method="POST",
            body_mode="json", base_data={"role": "user"}, delay=0.1,
        )
        self.assertEqual(session.post.call_args.kwargs["json"], {"role": "user", "username": "x"})

    @patch("fuzr.core.runner.time.sleep")
    @patch("fuzr.core.runner.validate_target_url")
    @patch("fuzr.core.runner.requests.Session")
    def test_reflection_and_error_signature_are_reported(self, session_class, validate, sleep):
        session = MagicMock()
        session_class.return_value = session
        session.get.side_effect = [
            make_response(content=b"baseline"),
            make_response(status=500, content=b"fuzr_case You have an error in your SQL syntax; check MySQL manual"),
        ]
        result = run_http("http://127.0.0.1/", "input", ["fuzr_case"], delay=0.1)[0]
        self.assertTrue(result["reflected"])
        self.assertIn("sql_error", result["error_signatures"])
        self.assertIn("error_signature", result["findings"])

    @patch("fuzr.core.runner.time.sleep")
    @patch("fuzr.core.runner.time.perf_counter", side_effect=[0.0, 0.1, 1.0, 4.0])
    @patch("fuzr.core.runner.validate_target_url")
    @patch("fuzr.core.runner.requests.Session")
    def test_timing_anomaly(self, session_class, validate, perf_counter, sleep):
        session = MagicMock()
        session_class.return_value = session
        session.get.side_effect = [make_response(), make_response()]
        result = run_http("http://127.0.0.1/", "input", ["timing-test"], delay=0.1)[0]
        self.assertTrue(result["timing_anomaly"])
        self.assertIn("timing_anomaly", result["findings"])

    @patch("fuzr.core.runner.time.sleep")
    @patch("fuzr.core.runner.validate_target_url")
    @patch("fuzr.core.runner.requests.Session")
    def test_timeout_is_classified(self, session_class, validate, sleep):
        session = MagicMock()
        session_class.return_value = session
        session.get.side_effect = [make_response(), __import__("requests").Timeout("timeout")]
        result = run_http("http://127.0.0.1/", "q", ["slow"], delay=0.1)[0]
        self.assertEqual(result["status"], "timeout")
        self.assertIn("5.0 seconds", result["error"])

    @patch("fuzr.core.runner.time.sleep")
    @patch("fuzr.core.runner.validate_target_url")
    @patch("fuzr.core.runner.requests.Session")
    def test_baseline_failure_does_not_abort_run(self, session_class, validate, sleep):
        session = MagicMock()
        session_class.return_value = session
        session.get.side_effect = [
            __import__("requests").ConnectionError("baseline unavailable"),
            make_response(content=b"normal response"),
        ]
        result = run_http("http://127.0.0.1/", "q", ["value"], delay=0.1)[0]
        self.assertEqual(result["status"], "ok")
        self.assertIn("baseline unavailable", result["baseline_error"])
        self.assertIsNone(result["baseline_length_delta"])

    def test_invalid_configuration_is_rejected(self):
        with self.assertRaises(ValueError):
            run_http("ftp://127.0.0.1/", "q", ["x"])
        with patch("fuzr.core.runner.validate_target_url"):
            with self.assertRaises(ValueError):
                run_http("http://127.0.0.1/", "q", ["x"], timeout=0.5)
            with self.assertRaises(ValueError):
                run_http("http://127.0.0.1/", "q", ["x"], delay=0)

    def test_reject_invalid_url_scheme(self):
        with self.assertRaises(ValueError):
            validate_target_url("ftp://127.0.0.1")

    def test_summary_includes_detection_breakdown(self):
        summary = build_summary([
            {"status": "ok", "findings": ["input_reflection", "error_signature"], "error_signatures": ["sql_error"]},
            {"status": "client_error"},
            {"status": "server_error", "findings": ["error_signature"], "error_signatures": ["stack_trace", "application_exception"]},
            {"status": "timeout"},
            {"status": "request_error"},
        ])
        self.assertEqual(summary["total"], 5)
        self.assertEqual(summary["passed"], 1)
        self.assertEqual(summary["client_errors"], 1)
        self.assertEqual(summary["server_errors"], 1)
        self.assertEqual(summary["timeouts"], 1)
        self.assertEqual(summary["other_errors"], 1)
        self.assertEqual(summary["signature_counts"]["sql_error"], 1)
        self.assertEqual(summary["signature_counts"]["stack_trace"], 1)

    def test_pdf_report_is_created(self):
        fake_results = [{
            "case": 1, "input": "sample", "status": "server_error", "http_status": 500,
            "response_length": 82, "elapsed_seconds": 0.2, "error": "",
            "findings": ["error_signature"], "error_signatures": ["sql_error"],
            "reflected": False, "baseline_length_delta": 30,
        }]
        with tempfile.TemporaryDirectory() as temp_dir:
            with patch.object(results_module, "REPORTS_DIR", Path(temp_dir)), \
                 patch.object(results_module, "LOGO_PATH", Path(temp_dir) / "missing.png"):
                path, summary = save_report("http_get_query", "http://127.0.0.1/", fake_results, {"method": "GET"})
                self.assertTrue(path.is_file())
                self.assertEqual(path.read_bytes()[:4], b"%PDF")
                self.assertEqual(summary["server_errors"], 1)
                self.assertEqual(summary["signature_counts"]["sql_error"], 1)


if __name__ == "__main__":
    unittest.main()
