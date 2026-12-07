import unittest

from jarvis.agent import DISPATCH, PROJECT_ROOT, TOOLS, _blocked, _norm, _safe_target, tool_calculate


class AgentSafePathTest(unittest.TestCase):
    def test_tools_are_only_safe_set(self):
        self.assertEqual(
            set(DISPATCH),
            {"list_files", "read_file", "search_text", "web_search", "calculate", "search_memory", "write_memory"},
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


if __name__ == "__main__":
    unittest.main()
