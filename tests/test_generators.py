import unittest
from fuzr.core.generators import generate_inputs


class GeneratorTests(unittest.TestCase):
    def test_generates_requested_count(self):
        self.assertEqual(len(list(generate_inputs(25))), 25)

    def test_is_reproducible(self):
        self.assertEqual(list(generate_inputs(20)), list(generate_inputs(20)))


if __name__ == "__main__":
    unittest.main()
