import io
import unittest
import zipfile

from jarvis.docx_export import build_docx


class BuildDocxTest(unittest.TestCase):
    def test_returns_docx_zip(self):
        data = build_docx("# Título\n\nContenido.\n")
        self.assertIsInstance(data, bytes)
        self.assertTrue(data.startswith(b"PK"), "un .docx es un ZIP")
        self.assertIn(b"word/document.xml", data)
        self.assertGreater(len(data), 100)

    def test_renders_bold_and_tables(self):
        markdown = "# Informe\n\n**negrita**.\n\n| a | b |\n|---|---|\n| 1 | 2 |\n"
        data = build_docx(markdown)
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            document = archive.read("word/document.xml")
        self.assertIn(b"<w:b/>", document)
        self.assertIn(b"<w:tbl>", document)

    def test_handles_empty_and_plain_text(self):
        self.assertTrue(build_docx("").startswith(b"PK"))
        self.assertTrue(build_docx("solo texto").startswith(b"PK"))

    def test_brand_appears_on_cover_and_header(self):
        data = build_docx("# Informe\n\nContenido.\n",
                          brand={"company": "Acme & Co", "sector": "Servicios"})
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            document = archive.read("word/document.xml").decode("utf-8")
            header = archive.read("word/header1.xml").decode("utf-8")
        self.assertIn("Acme &amp; Co", document)
        self.assertIn("Servicios", document)
        self.assertIn("ACME &amp; CO", header)


if __name__ == "__main__":
    unittest.main()
