import unittest

from jarvis.prompts import BRIEF_INSTRUCTION, BRIEF_SYSTEM_PROMPT, brief_answer


class BriefAnswerTests(unittest.TestCase):
    def test_returns_first_non_empty_line(self):
        self.assertEqual(brief_answer("\n1492\n\nColón llegó a América."), "1492")

    def test_removes_list_markers(self):
        self.assertEqual(brief_answer("- 12 de octubre de 1492"), "12 de octubre de 1492")
        self.assertEqual(brief_answer("1) París"), "París")

    def test_empty_text(self):
        self.assertEqual(brief_answer("  \n\n "), "")

    def test_limits_to_first_sentence_when_very_long(self):
        text = "Doce de octubre de 1492. " + "contexto " * 40
        self.assertEqual(brief_answer(text), "Doce de octubre de 1492.")

    def test_instruction_is_explicit(self):
        self.assertIn("MODO RESPUESTA DIRECTA", BRIEF_INSTRUCTION)
        self.assertIn("una sola línea", BRIEF_INSTRUCTION)

    def test_brief_system_prompt_is_compact(self):
        self.assertIn("Responde únicamente con el dato exacto", BRIEF_SYSTEM_PROMPT)
        self.assertNotIn("SQL", BRIEF_SYSTEM_PROMPT)
        self.assertLess(len(BRIEF_SYSTEM_PROMPT), len(BRIEF_INSTRUCTION) + 700)


if __name__ == "__main__":
    unittest.main()
