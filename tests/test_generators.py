import unittest

from fuzr.core.generators import FIXED_PAYLOADS, generate_inputs


class GeneratorTests(unittest.TestCase):
    def test_count_and_reproducibility(self):
        self.assertEqual(generate_inputs(30, seed=7), generate_inputs(30, seed=7))
        self.assertEqual(len(generate_inputs(30, seed=7)), 30)

    def test_seed_changes_randomized_values(self):
        self.assertNotEqual(generate_inputs(100, seed=1), generate_inputs(100, seed=2))

    def test_count_limit(self):
        with self.assertRaises(ValueError):
            generate_inputs(0)

    def test_max_length_limit(self):
        with self.assertRaises(ValueError):
            generate_inputs(5, max_length=5000)

    def test_generated_inputs_respect_max_length(self):
        inputs = generate_inputs(100, seed=10, max_length=32)
        self.assertTrue(all(len(value) <= 32 for value in inputs))

    def test_count_is_respected(self):
        self.assertEqual(len(generate_inputs(75)), 75)

    def test_local_test_server_fixtures_are_in_default_corpus(self):
        inputs = generate_inputs(50)
        self.assertIn("TRIGGER_SQL_ERROR", inputs)
        self.assertIn("TRIGGER_APP_EXCEPTION", inputs)
        self.assertIn("TRIGGER_TEMPLATE_ERROR", inputs)
        self.assertIn("TRIGGER_PARSER_ERROR", inputs)
        self.assertIn("TRIGGER_FILESYSTEM_ERROR", inputs)
        self.assertIn("TRIGGER_LDAP_ERROR", inputs)
        self.assertIn("TRIGGER_DEBUG_DISCLOSURE", inputs)

    def test_boolean_values_are_not_accepted_as_integer_settings(self):
        with self.assertRaises(ValueError):
            generate_inputs(True)
        with self.assertRaises(ValueError):
            generate_inputs(5, max_length=True)
        with self.assertRaises(ValueError):
            generate_inputs(5, seed=True)


if __name__ == "__main__":
    unittest.main()
