import unittest

from jarvis.calculus import SYMPY_AVAILABLE, run_calculus, solve_calculus


@unittest.skipUnless(SYMPY_AVAILABLE, "SymPy no está instalado")
class CalculusDetectionTests(unittest.TestCase):
    def assertAnswer(self, question, expected, operation=None):
        result = solve_calculus(question)
        self.assertIsNotNone(result, question)
        assert result is not None
        self.assertEqual(result.result, expected, question)
        if operation is not None:
            self.assertEqual(result.operation, operation, question)

    def test_derivatives(self):
        cases = {
            "Calcula la derivada de x^3 - 3x^2 + 2x": "3·x^2 - 6·x + 2",
            "derivada de sen(x)": "cos(x)",
            "derivada de x*ln(x)": "ln(x) + 1",
            "derivada de (x^2+1)/(x-1)": "(x^2 - 2·x - 1)/(x - 1)^2",
            "derivada de cos(x^2)": "-2·x·sen(x^2)",
            "derivada de sqrt(x)": "1/(2·√(x))",
            "segunda derivada de sin(x)": "-sen(x)",
            "tercera derivada de x^6": "120·x^3",
            "derivada de x^2 en x=3": "6",
            "derivada parcial de x^2*y respecto a y": "x^2",
        }
        for question, expected in cases.items():
            with self.subTest(question=question):
                self.assertAnswer(question, expected)

    def test_questions_with_closing_question_mark(self):
        self.assertAnswer("¿Cuál es la derivada de x^3?", "3·x^2", "Derivada")
        self.assertAnswer("¿Cuál es la integral de x^2?", "x^3/3 + C", "Integral")
        self.assertAnswer("¿Cuánto vale el límite de sin(x)/x cuando x tiende a 0?", "1", "Límite")

    def test_implicit_derivative(self):
        self.assertAnswer("derivada implícita de x^2+y^2=25", "-x/y", "Derivada implícita")
        self.assertAnswer("derivada implícita dy/dx de x^2+y^2=25", "-x/y", "Derivada implícita")

    def test_limits(self):
        cases = {
            "límite de sin(x)/x cuando x tiende a 0": "1",
            "límite de (x^2-1)/(x-1) cuando x tiende a 1": "2",
            "límite de 1/x cuando x tiende a infinito": "0",
            "límite de 1/x cuando x tiende a 0 por la derecha": "∞",
            "límite de 1/x cuando x tiende a 0 por la izquierda": "-∞",
            "límite cuando x tiende a 0 de sin(x)/x": "1",
            "límite de sin(x)/x con x tendiendo a 0": "1",
            "límite de x^2 en x=2": "4",
        }
        for question, expected in cases.items():
            with self.subTest(question=question):
                self.assertAnswer(question, expected)

    def test_nonexistent_bilateral_limit(self):
        result = solve_calculus("límite de 1/x cuando x tiende a 0")
        self.assertIsNotNone(result)
        assert result is not None
        self.assertEqual(result.result, "no existe (±∞)")
        self.assertIn("laterales", result.note)

    def test_tangent_and_critical_points(self):
        self.assertAnswer("recta tangente a x^2 en x=3", "y = 6·x - 9")
        self.assertAnswer("recta normal a x^2 en x=3", "y = 19/2 - x/6")
        self.assertAnswer("puntos críticos de x^2 - 4x + 3", "x = 2 (mínimo)")
        self.assertAnswer("máximos y mínimos de x^3 - 3x", "x = -1 (máximo); x = 1 (mínimo)")

    def test_equations(self):
        self.assertAnswer("resuelve x^2 - 4 = 0", "{-2, 2}")
        self.assertAnswer("resuelve la ecuación x^2 + 1 = 0", "∅")

    def test_other_operations(self):
        cases = {
            "simplifica (x^2-1)/(x-1)": "x + 1",
            "factoriza x^2 - 5x + 6": "(x - 3)·(x - 2)",
            "expande (x+1)^2": "x^2 + 2·x + 1",
            "integra 2x": "x^2 + C",
            "serie de Taylor de e^x en x=0 hasta orden 4": "x^4/24 + x^3/6 + x^2/2 + x + 1",
            "serie de Taylor de e^x alrededor de x=0 hasta orden 4": "x^4/24 + x^3/6 + x^2/2 + x + 1",
            "serie de Maclaurin de sin(x) hasta orden 5": "x^5/120 - x^3/6 + x",
            "evalúa x^2 + 1 en x=3": "10",
        }
        for question, expected in cases.items():
            with self.subTest(question=question):
                self.assertAnswer(question, expected)

    def test_gradient_and_ode(self):
        self.assertAnswer("gradiente de x^2 + y^2", "(2·x, 2·y)", "Gradiente")
        self.assertAnswer("gradiente de x^2*y*z respecto a x,y,z",
                          "(2·x·y·z, x^2·z, x^2·y)", "Gradiente")
        self.assertAnswer("resuelve la ecuación diferencial y' = 2x",
                          "y(x) = C1 + x^2", "Ecuación diferencial")
        self.assertAnswer("y'' + y = 0",
                          "y(x) = C1·sen(x) + C2·cos(x)", "Ecuación diferencial")
        self.assertAnswer("resuelve y' = y con y(0)=1",
                          "y(x) = e^(x)", "Ecuación diferencial")

    def test_advanced_analysis(self):
        self.assertAnswer("derivada por definición de x^2", "2·x", "Derivada por definición")
        self.assertAnswer("calcula la derivada por definición de sin(x)",
                          "cos(x)", "Derivada por definición")
        self.assertAnswer("puntos de inflexión de x^3 - 3x", "x = 0 (inflexión)",
                          "Puntos de inflexión")
        self.assertAnswer("puntos de inflexión de x^4",
                          "x = 0 (no es inflexión: la concavidad no cambia)",
                          "Puntos de inflexión")
        self.assertAnswer("asíntotas de 1/x", "x = 0; y = 0", "Asíntotas")
        self.assertAnswer("asíntotas de (x^2+1)/(x-1)", "x = 1; y = x + 1", "Asíntotas")
        self.assertAnswer("puntos críticos de x^3", "x = 0 (no es extremo; posible inflexión)",
                          "Puntos críticos")

    def test_analysis_intervals(self):
        result = solve_calculus("analiza la función x^3 - 3x")
        self.assertIsNotNone(result)
        assert result is not None
        self.assertEqual(result.operation, "Análisis de la función")
        self.assertIn("Crece en (-∞, -1) ∪ (1, ∞)", result.result)
        self.assertIn("decrece en (-1, 1)", result.result)
        self.assertIn("Puntos de inflexión: x = 0 (inflexión)", result.result)

    def test_unicode_superscripts(self):
        self.assertAnswer("derivada de x² + 3x", "2·x + 3")
        self.assertAnswer("derivada de x²y³ respecto a y", "3·x^2·y^2")

    def test_ignores_normal_conversation(self):
        for question in (
            "¿Qué es una derivada?",
            "La derivada es un concepto del cálculo.",
            "Resuelve el problema del proyecto.",
            "La tangente del círculo mide 3.",
            "Investiga sobre derivadas en la web.",
            "",
        ):
            with self.subTest(question=question):
                self.assertIsNone(solve_calculus(question))

    def test_rejects_unsafe_expressions(self):
        self.assertIsNone(solve_calculus("derivada de __import__('os')"))
        with self.assertRaises(ValueError):
            run_calculus("derivative", "__import__('os')")


@unittest.skipUnless(SYMPY_AVAILABLE, "SymPy no está instalado")
class CalculusOperationTests(unittest.TestCase):
    def test_direct_operations(self):
        self.assertEqual(run_calculus("derivative", "x^2").result, "2·x")
        self.assertEqual(run_calculus("limit", "sin(x)/x", point="0").result, "1")
        self.assertEqual(run_calculus("evaluate", "x^2", point="4").result, "16")
        self.assertEqual(run_calculus("simplify", "(x^2-1)/(x-1)").result, "x + 1")

    def test_order_is_capped(self):
        self.assertEqual(run_calculus("derivative", "x^3", order=99).result, "0")

    def test_unknown_operation(self):
        with self.assertRaises(ValueError):
            run_calculus("hack", "x^2")


if __name__ == "__main__":
    unittest.main()
