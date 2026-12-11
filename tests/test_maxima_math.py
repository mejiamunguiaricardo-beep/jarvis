import unittest

from jarvis.maxima_math import MAXIMA_AVAILABLE, run_maxima


@unittest.skipUnless(MAXIMA_AVAILABLE, "maxima no instalado")
class MaximaMathTest(unittest.TestCase):
    def test_derivative(self):
        result = run_maxima("derivative", "x^3")
        self.assertEqual(result["result"], "3*x^2")
        self.assertEqual(result["engine"], "maxima")

    def test_integrate_returns_tex(self):
        result = run_maxima("integrate", "x^2")
        self.assertIn("x^3", result["result"])
        self.assertIn("x^3", result["tex"])

    def test_rejects_unsafe_expression(self):
        with self.assertRaises(ValueError):
            run_maxima("derivative", "__import__('os')")

    def test_rejects_unknown_operation(self):
        with self.assertRaises(ValueError):
            run_maxima("hack", "x^2")


if __name__ == "__main__":
    unittest.main()
