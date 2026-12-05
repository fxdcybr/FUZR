import unittest

from fuzr.core.generators import generate_inputs


class GeneratorTests(unittest.TestCase):

    def test_generates_requested_count(self):
        inputs = generate_inputs(50)
        self.assertEqual(len(inputs), 50)

    def test_generates_reproducible_inputs(self):
        first = generate_inputs(30, seed=123)
        second = generate_inputs(30, seed=123)
        self.assertEqual(first, second)

    def test_different_seeds_change_random_inputs(self):
        first = generate_inputs(100, seed=1)
        second = generate_inputs(100, seed=2)
        self.assertNotEqual(first, second)

    def test_rejects_invalid_count(self):
        with self.assertRaises(ValueError):
            generate_inputs(0)


if __name__ == "__main__":
    unittest.main()