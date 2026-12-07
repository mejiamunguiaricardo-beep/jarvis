import unittest

from jarvis.calc import Calculation, detect_calculation, evaluate, format_number


class EvaluateTests(unittest.TestCase):
    def test_basic_operations(self):
        self.assertEqual(evaluate("17 * 24"), 408)
        self.assertEqual(evaluate("17 × 24"), 408)
        self.assertEqual(evaluate("(2 + 3) * 4"), 20)
        self.assertEqual(evaluate("2 ^ 10"), 1024)
        self.assertEqual(evaluate("20 / 4"), 5)

    def test_spanish_numbers(self):
        self.assertEqual(evaluate("1.234,5 + 0,5"), 1235)
        self.assertEqual(evaluate("1,5 * 2"), 3)
        self.assertEqual(evaluate("3,14"), 3.14)

    def test_square_root(self):
        self.assertEqual(evaluate("sqrt(144)"), 12)
        self.assertEqual(evaluate("√81"), 9)

    def test_rejects_unsafe_expressions(self):
        for expression in ("__import__('os')", "2 ** 1000", "1 / 0", "open('x')", "2 +", "'a' * 3"):
            with self.subTest(expression=expression):
                with self.assertRaises(ValueError):
                    evaluate(expression)


class FormatNumberTests(unittest.TestCase):
    def test_integers(self):
        self.assertEqual(format_number(408), "408")
        self.assertEqual(format_number(1234567), "1.234.567")
        self.assertEqual(format_number(-12), "-12")

    def test_decimals_use_comma(self):
        self.assertEqual(format_number(1234.5), "1.234,5")
        self.assertEqual(format_number(0.5), "0,5")
        self.assertEqual(format_number(1 / 3), "0,3333333333")


class DetectCalculationTests(unittest.TestCase):
    def test_detects_quick_questions(self):
        cases = {
            "¿Cuánto es 17 × 24?": "408",
            "Cuanto es 17*24": "408",
            "calcula 2+2": "4",
            "el 15% de 200": "30",
            "¿Cuál es el 15% de 200?": "30",
            "2 elevado a 10": "1.024",
            "raíz cuadrada de 144": "12",
            "suma 5 y 7": "12",
            "resta 9 menos 4": "5",
            "multiplica 6 por 7": "42",
            "divide 20 entre 4": "5",
        }
        for question, expected in cases.items():
            with self.subTest(question=question):
                result = detect_calculation(question)
                self.assertIsInstance(result, Calculation)
                assert result is not None
                self.assertEqual(result.answer, expected)

    def test_ignores_non_arithmetic_text(self):
        for question in (
            "¿Cuál es la capital de Francia?",
            "¿Cuándo se descubrió América?",
            "El 12/10/1492 llegó Colón.",
            "Tengo 17 cajas y 24 bolsas.",
            "¿Cuánto es 17 × 24 cajas?",
            "Resume este documento.",
            "",
        ):
            with self.subTest(question=question):
                self.assertIsNone(detect_calculation(question))


if __name__ == "__main__":
    unittest.main()
