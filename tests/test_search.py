import contextlib
import json
import os
import unittest
import urllib.error
from unittest import mock

from jarvis.search import SearchError, search_status, search_web

CLEAN_KEYS = ("TAVILY_API_KEY", "BRAVE_API_KEY", "JARVIS_SEARCH", "SEARXNG_URL")


@contextlib.contextmanager
def clean_env(**values):
    """Entorno determinista: sin claves de búsqueda reales, con las pedidas."""
    with mock.patch.dict(os.environ, {}, clear=False):
        for key in CLEAN_KEYS:
            os.environ.pop(key, None)
        os.environ.update(values)
        yield


class FakeResponse:
    def __init__(self, payload):
        self._data = json.dumps(payload).encode()

    def read(self):
        return self._data

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


class SearchParsingTest(unittest.TestCase):
    def test_searxng_parses_and_truncates(self):
        payload = {"results": [{"title": "Título", "url": "https://x.test/a",
                                "content": "x" * 1500},
                               {"title": "Sin URL", "content": "se ignora"}]}
        with clean_env(), mock.patch("jarvis.search.urllib.request.urlopen",
                                     return_value=FakeResponse(payload)) as opener:
            hits = search_web("hola", limit=4, searxng_url="http://searx.local")
        self.assertEqual(len(hits), 1)
        self.assertEqual(hits[0].title, "Título")
        self.assertEqual(hits[0].url, "https://x.test/a")
        self.assertEqual(len(hits[0].snippet), 1200)
        self.assertIn("searx.local/search", opener.call_args[0][0].full_url)

    def test_tavily_parses_and_sends_key(self):
        payload = {"results": [{"title": "A", "url": "https://a.test", "content": "texto"}]}
        with clean_env(TAVILY_API_KEY="tvly-test", JARVIS_SEARCH="tavily"), \
                mock.patch("jarvis.search.urllib.request.urlopen",
                           return_value=FakeResponse(payload)) as opener:
            hits = search_web("algo")
        self.assertEqual(hits[0].url, "https://a.test")
        request = opener.call_args[0][0]
        self.assertIn("tvly-test", request.data.decode())
        self.assertIn("tvly-test", str(request.headers))

    def test_brave_parses_web_results(self):
        payload = {"web": {"results": [{"title": "B", "url": "https://b.test",
                                        "description": "desc"}]}}
        with clean_env(BRAVE_API_KEY="brave-test", JARVIS_SEARCH="brave"), \
                mock.patch("jarvis.search.urllib.request.urlopen",
                           return_value=FakeResponse(payload)) as opener:
            hits = search_web("algo")
        self.assertEqual(hits[0].title, "B")
        self.assertEqual(hits[0].snippet, "desc")
        self.assertIn("brave-test", str(opener.call_args[0][0].headers))


class SearchFallbackTest(unittest.TestCase):
    def test_auto_falls_back_to_tavily_when_searxng_down(self):
        payload = {"results": [{"title": "A", "url": "https://a.test", "content": "ok"}]}
        with clean_env(TAVILY_API_KEY="tvly-test"), \
                mock.patch("jarvis.search.urllib.request.urlopen",
                           side_effect=[urllib.error.URLError("caído"),
                                        FakeResponse(payload)]) as opener:
            hits = search_web("algo")
        self.assertEqual(len(hits), 1)
        self.assertEqual(opener.call_count, 2)
        self.assertIn("127.0.0.1:8080", opener.call_args_list[0][0][0].full_url)

    def test_empty_results_return_empty_without_error(self):
        with clean_env(), mock.patch("jarvis.search.urllib.request.urlopen",
                                     return_value=FakeResponse({"results": []})):
            self.assertEqual(search_web("algo"), [])

    def test_all_providers_down_raises_actionable_error(self):
        with clean_env(), mock.patch("jarvis.search.urllib.request.urlopen",
                                     side_effect=urllib.error.URLError("caído")):
            with self.assertRaises(SearchError) as ctx:
                search_web("algo")
        message = str(ctx.exception)
        self.assertIn("TAVILY_API_KEY", message)
        self.assertIn("searxng", message)

    def test_off_mode_raises(self):
        with clean_env(JARVIS_SEARCH="off"):
            with self.assertRaisesRegex(SearchError, "desactivada"):
                search_web("algo")

    def test_invalid_mode_raises(self):
        with clean_env(JARVIS_SEARCH="google"):
            with self.assertRaisesRegex(SearchError, "inválido"):
                search_web("algo")

    def test_forced_provider_without_key_raises(self):
        with clean_env(JARVIS_SEARCH="tavily"):
            with self.assertRaisesRegex(SearchError, "TAVILY_API_KEY"):
                search_web("algo")

    def test_empty_query_raises(self):
        with clean_env():
            with self.assertRaisesRegex(SearchError, "vacía"):
                search_web("   ")


class SearchStatusTest(unittest.TestCase):
    def test_status_reports_config_without_secrets(self):
        with clean_env():
            status = search_status()
        self.assertEqual(status, {"mode": "auto", "searxng": True,
                                  "tavily": False, "brave": False})

    def test_status_reports_keys_presence(self):
        with clean_env(TAVILY_API_KEY="tvly-1", BRAVE_API_KEY="brv-1"):
            status = search_status()
        self.assertTrue(status["tavily"])
        self.assertTrue(status["brave"])
        self.assertNotIn("tvly-1", json.dumps(status))


if __name__ == "__main__":
    unittest.main()
