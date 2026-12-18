
import unittest

from fuzr.core.generators import generate_inputs


class GeneratorTests(unittest.TestCase):
    def test_count_and_reproducibility(self):
        first = generate_inputs(30, seed=7)
        second = generate_inputs(30, seed=7)
        self.assertEqual(first, second)
        self.assertEqual(len(first), 30)

    def test_seed_changes_randomized_values(self):
        self.assertNotEqual(
            generate_inputs(100, seed=1),
            generate_inputs(100, seed=2),
        )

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


if __name__ == "__main__":
    unittest.main()
