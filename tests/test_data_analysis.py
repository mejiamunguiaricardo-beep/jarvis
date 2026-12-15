import csv
import io
import unittest

from jarvis.data_analysis import DataError, analyze_table

try:
    import matplotlib  # noqa: F401
    HAS_MATPLOTLIB = True
except ImportError:
    HAS_MATPLOTLIB = False

try:
    from openpyxl import Workbook
    HAS_OPENPYXL = True
except ImportError:
    HAS_OPENPYXL = False


def make_csv(rows, delimiter=","):
    buffer = io.StringIO()
    writer = csv.writer(buffer, delimiter=delimiter)
    writer.writerows(rows)
    return buffer.getvalue().encode("utf-8")


class AnalyzeTableTest(unittest.TestCase):
    def test_detects_margin_with_units(self):
        data = make_csv([
            ["Producto", "Categoria", "Precio", "Costo", "Unidades"],
            ["A", "Bebidas", "10,50", "6,00", "100"],
            ["B", "Bebidas", "8,00", "5,50", "50"],
            ["C", "Snacks", "15,00", "9,00", "30"],
        ], delimiter=";")
        result = analyze_table("ventas.csv", data, currency="MXN")
        margin = result["margin"]
        self.assertIsNotNone(margin)
        self.assertEqual(result["rows"], 3)
        self.assertEqual(result["columns"], 5)
        self.assertAlmostEqual(margin["revenue"], 1900.0)
        self.assertAlmostEqual(margin["costs"], 1145.0)
        self.assertAlmostEqual(margin["margin"], 755.0)
        self.assertAlmostEqual(margin["units"], 180.0)
        self.assertEqual(margin["quantity_column"], "Unidades")
        self.assertIn("MXN 755", result["answer"])
        self.assertIn("Unidades consideradas", result["answer"])
        if HAS_MATPLOTLIB:
            self.assertTrue(result["chart_png"].startswith(b"\x89PNG"))

    def test_without_quantity_column_margin_is_per_row(self):
        data = make_csv([
            ["Concepto", "Precio", "Costo"],
            ["Servicio A", "100", "70"],
            ["Servicio B", "200", "150"],
        ])
        result = analyze_table("servicios.csv", data)
        self.assertAlmostEqual(result["margin"]["margin"], 80.0)
        self.assertIsNone(result["margin"]["quantity_column"])

    def test_text_only_file_has_no_margin_or_chart(self):
        data = make_csv([
            ["Nombre", "Ciudad"],
            ["Ana", "Monterrey"],
            ["Luis", "Guadalajara"],
        ])
        result = analyze_table("directorio.csv", data)
        self.assertIsNone(result["margin"])
        self.assertIsNone(result["chart_png"])
        self.assertIn("Valores frecuentes", result["answer"])

    def test_missing_values_are_reported(self):
        data = make_csv([
            ["Producto", "Precio"],
            ["A", ""],
            ["B", "10"],
            ["C", "N/A"],
        ])
        result = analyze_table("parcial.csv", data)
        self.assertIn("Celdas vacías", result["answer"])
        self.assertIn("Columnas con faltantes", result["answer"])

    def test_rejects_empty_file(self):
        with self.assertRaises(DataError):
            analyze_table("vacio.csv", b"")

    def test_rejects_unsupported_format(self):
        with self.assertRaises(DataError):
            analyze_table("datos.pdf", b"%PDF-1.4")

    def test_rejects_headers_only(self):
        with self.assertRaises(DataError):
            analyze_table("solo.csv", b"Producto,Precio\n")

    @unittest.skipUnless(HAS_OPENPYXL, "openpyxl no instalado")
    def test_reads_xlsx(self):
        workbook = Workbook()
        sheet = workbook.active
        sheet.append(["Producto", "Precio", "Costo", "Unidades"])
        sheet.append(["A", 10, 6, 2])
        sheet.append(["B", 20, 15, 1])
        buffer = io.BytesIO()
        workbook.save(buffer)
        result = analyze_table("ventas.xlsx", buffer.getvalue(), currency="MXN")
        self.assertEqual(result["rows"], 2)
        self.assertAlmostEqual(result["margin"]["revenue"], 40.0)
        self.assertAlmostEqual(result["margin"]["margin"], 13.0)


if __name__ == "__main__":
    unittest.main()
