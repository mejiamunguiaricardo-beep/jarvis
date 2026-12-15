import unittest

from jarvis.latex_export import build_pdf, build_tex, escape_tex, find_tectonic


class LatexEscapeTest(unittest.TestCase):
    def test_escapes_special_characters(self):
        self.assertEqual(escape_tex("100% & $x_1 #"), r"100\% \& \$x\_1 \#")
        self.assertIn(r"\textbackslash{}", escape_tex("\\"))
        self.assertIn(r"\textasciicircum{}", escape_tex("^"))

    def test_keeps_spanish_accents(self):
        self.assertEqual(escape_tex("función método"), "función método")


class LatexExportTest(unittest.TestCase):
    def test_title_headings_and_math(self):
        tex = build_tex("# Mi informe\n\n## Análisis\n\nLa función $x^2$ crece.\n")
        self.assertIn(r"\title{Mi informe}", tex)
        self.assertIn(r"\section{Análisis}", tex)
        self.assertIn(r"La función $x^2$ crece.", tex)
        self.assertTrue(tex.rstrip().endswith(r"\end{document}"))

    def test_lists_and_table(self):
        tex = build_tex("## Datos\n\n- uno\n- dos\n\n| f | valor |\n|---|---|\n| x | 1 |\n")
        self.assertIn(r"\begin{itemize}", tex)
        self.assertIn(r"\item uno", tex)
        self.assertIn(r"\begin{tabular}{ll}", tex)
        self.assertIn(r"\toprule", tex)

    def test_bold_and_code(self):
        tex = build_tex("Texto **importante** con `x^2`.\n")
        self.assertIn(r"\textbf{importante}", tex)
        self.assertIn(r"\texttt{x\textasciicircum{}2}", tex)

    def test_image_is_included_safely(self):
        tex = build_tex("Contenido.\n", image_name="../grafica_x_2.png")
        self.assertIn(r"\includegraphics[width=\linewidth]{grafica_x_2.png}", tex)

    def test_empty_content_rejected(self):
        with self.assertRaises(ValueError):
            build_tex("   \n")

    def test_brand_author_is_escaped(self):
        tex = build_tex("# Informe\n\nContenido.\n",
                        brand={"company": "Acme & Co", "sector": "Servicios"})
        self.assertIn(r"\author{Acme \& Co \\ Servicios}", tex)
        self.assertIn(r"\author{}", build_tex("# Informe\n\nContenido.\n"))


@unittest.skipUnless(find_tectonic() is not None, "tectonic no instalado")
class LatexPdfTest(unittest.TestCase):
    def test_build_pdf_compiles(self):
        data = build_pdf("# Prueba\n\nLa función $x^2$ crece.\n")
        self.assertTrue(data.startswith(b"%PDF"))
        self.assertGreater(len(data), 1000)


if __name__ == "__main__":
    unittest.main()
