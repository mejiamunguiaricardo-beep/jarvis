import importlib.util
import unittest

from jarvis.graphing import detect_graph_request, find_gnuplot, render_plot, render_plot_gnuplot

HAS_MATPLOTLIB = importlib.util.find_spec("matplotlib") is not None


class DetectGraphRequestTest(unittest.TestCase):
    def test_detects_with_range(self):
        request = detect_graph_request("grafica x^2 de -5 a 5")
        self.assertIsNotNone(request)
        self.assertEqual(request.expression, "x^2")
        self.assertEqual((request.xmin, request.xmax), (-5.0, 5.0))

    def test_detects_natural_phrases(self):
        self.assertEqual(detect_graph_request("Graficar la función sin(x)").expression, "sin(x)")
        self.assertEqual(detect_graph_request("dibuja la gráfica de ln(x)").expression, "ln(x)")
        self.assertEqual(detect_graph_request("haz una gráfica de x^3-3x").expression, "x^3-3x")

    def test_no_intent_returns_none(self):
        self.assertIsNone(detect_graph_request("cuál es la derivada de x^2"))
        self.assertIsNone(detect_graph_request(""))


@unittest.skipUnless(HAS_MATPLOTLIB, "matplotlib no instalado")
class RenderPlotTest(unittest.TestCase):
    def test_renders_png(self):
        data = render_plot("x**2", xmin=-5, xmax=5)
        self.assertTrue(data.startswith(b"\x89PNG\r\n\x1a\n"))
        self.assertGreater(len(data), 1000)

    def test_renders_trig_function(self):
        data = render_plot("sin(x)")
        self.assertTrue(data.startswith(b"\x89PNG\r\n\x1a\n"))

    def test_rejects_unsafe_expression(self):
        with self.assertRaises(ValueError):
            render_plot("__import__('os')")

    def test_rejects_multi_variable(self):
        with self.assertRaises(ValueError):
            render_plot("x + y")

    def test_rejects_reversed_range(self):
        with self.assertRaises(ValueError):
            render_plot("x^2", xmin=5, xmax=-5)


@unittest.skipUnless(find_gnuplot() is not None, "gnuplot no instalado")
class RenderPlotGnuplotTest(unittest.TestCase):
    def test_renders_png_with_gnuplot(self):
        data = render_plot_gnuplot("x**2", xmin=-5, xmax=5)
        self.assertTrue(data.startswith(b"\x89PNG\r\n\x1a\n"))
        self.assertGreater(len(data), 1000)

    def test_dispatch_engine_gnuplot(self):
        data = render_plot("sin(x)", engine="gnuplot")
        self.assertTrue(data.startswith(b"\x89PNG\r\n\x1a\n"))


if __name__ == "__main__":
    unittest.main()
