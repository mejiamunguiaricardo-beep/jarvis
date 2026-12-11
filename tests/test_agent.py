import unittest
from pathlib import Path
from unittest import mock

from jarvis.agent import (
    DISPATCH,
    PROJECT_ROOT,
    TOOLS,
    _blocked,
    _norm,
    _safe_target,
    tool_calculate,
    tool_calculus,
    tool_graph,
    tool_maxima,
)


class AgentSafePathTest(unittest.TestCase):
    def test_tools_are_only_safe_set(self):
        self.assertEqual(
            set(DISPATCH),
            {"list_files", "read_file", "search_text", "web_search", "calculate", "calculus", "graph", "maxima", "search_memory", "write_memory"},
        )
        names = {t["function"]["name"] for t in TOOLS}
        self.assertEqual(names, set(DISPATCH))
        self.assertNotIn("shell", names)
        self.assertNotIn("run_shell", names)
        self.assertNotIn("execute", names)
        self.assertNotIn("delete_file", names)
        self.assertNotIn("write_file", names)

    def test_blocks_parent_and_absolute(self):
        for bad in ("..", "../x", "a/../..", "/etc/passwd", "/home/ricardo", "~/x"):
            with self.assertRaises(ValueError):
                _norm(bad)
        self.assertEqual(_norm("a/b/./c"), "a/b/c")

    def test_blocks_secrets_and_git_and_venv(self):
        ws = PROJECT_ROOT.resolve()
        blocked = [
            ".env", ".env.example", ".env.local", "searxng/.env", ".git/config",
            ".git", ".venv/bin/python", "node_modules", "__pycache__",
            ".jarvis-profile.json", ".jarvis-memory.json", ".jarvis-web.log",
            "id_rsa", "key.pem", "x.key", ".npmrc", "FISH_API_KEY.txt",
        ]
        for rel in blocked:
            self.assertTrue(_blocked(ws / rel), rel)
            with self.assertRaises(ValueError, msg=rel):
                _safe_target(ws, rel)

    def test_safe_relative_target_stays_inside(self):
        target = _safe_target(PROJECT_ROOT, "README.md")
        self.assertEqual(target.name, "README.md")
        self.assertTrue(str(target).startswith(str(PROJECT_ROOT.resolve())))


class AgentCalculateToolTest(unittest.TestCase):
    def test_calculate_returns_exact_result(self):
        result = tool_calculate(PROJECT_ROOT, {"expression": "17*24"})
        self.assertEqual(result["result"], "408")

    def test_calculate_accepts_percentage(self):
        result = tool_calculate(PROJECT_ROOT, {"expression": "15% de 200"})
        self.assertEqual(result["result"], "30")

    def test_calculate_rejects_unsafe_expression(self):
        with self.assertRaises(ValueError):
            tool_calculate(PROJECT_ROOT, {"expression": "__import__('os')"})


class AgentCalculusToolTest(unittest.TestCase):
    def test_derivative_tool(self):
        result = tool_calculus(PROJECT_ROOT, {"operation": "derivative", "expression": "x^3"})
        self.assertEqual(result["result"], "3·x^2")
        self.assertTrue(result["steps"])

    def test_limit_tool(self):
        result = tool_calculus(PROJECT_ROOT, {
            "operation": "limit", "expression": "sin(x)/x", "variable": "x", "point": "0",
        })
        self.assertEqual(result["result"], "1")

    def test_tool_rejects_unsafe_expression(self):
        with self.assertRaises(ValueError):
            tool_calculus(PROJECT_ROOT, {"operation": "derivative", "expression": "__import__('os')"})

    def test_gradient_tool(self):
        result = tool_calculus(PROJECT_ROOT, {
            "operation": "gradient", "expression": "x^2+y^2", "variable": "x,y",
        })
        self.assertEqual(result["result"], "(2·x, 2·y)")

    def test_ode_tool(self):
        result = tool_calculus(PROJECT_ROOT, {"operation": "ode", "expression": "y' = 2x"})
        self.assertIn("x^2", result["result"])


class AgentGraphToolTest(unittest.TestCase):
    def test_graph_tool_renders_and_saves(self):
        with mock.patch("jarvis.agent.render_plot", return_value=b"png-bytes") as render, \
                mock.patch("jarvis.agent.save_plot_png", return_value=Path("/tmp/grafica_x_2.png")) as save:
            result = tool_graph(PROJECT_ROOT, {"expression": "x^2", "xmin": -5, "xmax": 5})
        render.assert_called_once_with("x^2", variable=None, xmin=-5, xmax=5)
        save.assert_called_once_with(b"png-bytes", "x^2")
        self.assertEqual(result["file"], "/tmp/grafica_x_2.png")
        self.assertEqual(result["bytes"], 9)

    def test_graph_tool_propagates_render_errors(self):
        with mock.patch("jarvis.agent.render_plot", side_effect=ValueError("no permitido")):
            with self.assertRaises(ValueError):
                tool_graph(PROJECT_ROOT, {"expression": "__import__('os')"})


class AgentMaximaToolTest(unittest.TestCase):
    def test_maxima_tool_delegates(self):
        fake = {"engine": "maxima", "operation": "derivative", "result": "3*x^2", "tex": "3x^2"}
        with mock.patch("jarvis.agent.run_maxima", return_value=fake) as run:
            result = tool_maxima(PROJECT_ROOT, {"operation": "derivative", "expression": "x^3"})
        run.assert_called_once_with("derivative", "x^3", variable="x", point=None)
        self.assertEqual(result["result"], "3*x^2")


if __name__ == "__main__":
    unittest.main()
