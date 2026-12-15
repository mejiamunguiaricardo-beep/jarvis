import unittest

from jarvis.business import (
    BUSINESS_TEMPLATES,
    brand_from_profile,
    brand_label,
    list_templates,
    template_by_id,
)


class BusinessTemplatesTest(unittest.TestCase):
    def test_templates_have_required_fields(self):
        templates = list_templates()
        self.assertEqual(len(templates), len(BUSINESS_TEMPLATES))
        self.assertGreaterEqual(len(templates), 7)
        ids = [template["id"] for template in templates]
        self.assertEqual(len(ids), len(set(ids)))
        for template in templates:
            self.assertTrue(template["name"])
            self.assertTrue(template["description"])
            self.assertIn("Markdown", template["prompt"])
            self.assertGreater(len(template["prompt"]), 100)

    def test_template_by_id_is_case_insensitive(self):
        template = template_by_id("COTIZACION")
        self.assertIsNotNone(template)
        self.assertEqual(template["id"], "cotizacion")
        self.assertIsNone(template_by_id("no-existe"))

    def test_list_returns_copies(self):
        template = list_templates()[0]
        template["name"] = "cambiado"
        self.assertNotEqual(list_templates()[0]["name"], "cambiado")


class BrandProfileTest(unittest.TestCase):
    def test_extracts_only_company_fields(self):
        profile = {
            "company": "  Comercializadora del Norte ",
            "sector": "Comercio",
            "position": "Administración",
            "currency": "MXN",
            "name": "Ricardo",
            "preferences": "paso a paso",
        }
        self.assertEqual(brand_from_profile(profile), {
            "company": "Comercializadora del Norte",
            "sector": "Comercio",
            "position": "Administración",
            "currency": "MXN",
        })

    def test_ignores_empty_and_non_text(self):
        self.assertEqual(brand_from_profile({"company": "  ", "sector": 3}), {})
        self.assertEqual(brand_from_profile(None), {})
        self.assertEqual(brand_from_profile([]), {})

    def test_brand_label(self):
        self.assertEqual(brand_label({"company": "Acme", "sector": "Servicios"}), "Acme · Servicios")
        self.assertEqual(brand_label({"company": "Acme"}), "Acme")
        self.assertEqual(brand_label({"sector": "Servicios"}), "Servicios")
        self.assertEqual(brand_label({}), "")
        self.assertEqual(brand_label(None), "")


if __name__ == "__main__":
    unittest.main()
