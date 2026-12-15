import os
import unittest
from unittest import mock

from jarvis.prompts import (
    BRIEF_INSTRUCTION,
    BRIEF_SYSTEM_PROMPT,
    brief_answer,
    creator_answer,
    creator_instruction,
    creator_name,
    is_creator_question,
)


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


class CreatorInstructionTests(unittest.TestCase):
    def test_empty_without_creator(self):
        with mock.patch.dict(os.environ, {"JARVIS_CREATOR": ""}):
            self.assertEqual(creator_name(), "")
            self.assertEqual(creator_instruction(), "")
            self.assertEqual(creator_instruction(brief=True), "")

    def test_mentions_creator_in_normal_and_brief_modes(self):
        with mock.patch.dict(os.environ, {"JARVIS_CREATOR": "Ada Lovelace"}):
            self.assertEqual(creator_name(), "Ada Lovelace")
            normal = creator_instruction()
            brief = creator_instruction(brief=True)
            self.assertIn("Ada Lovelace", normal)
            self.assertIn("Fuiste creado por", normal)
            self.assertIn("Ada Lovelace", brief)
            self.assertIn("responde únicamente", brief)
            self.assertLess(len(brief), 200)

    def test_creator_questions_are_detected(self):
        with mock.patch.dict(os.environ, {"JARVIS_CREATOR": "Ada Lovelace"}):
            self.assertTrue(is_creator_question("¿Quién te creó?"))
            self.assertTrue(is_creator_question("¿Quién te ha creado?"))
            self.assertTrue(is_creator_question("¿Quién es tu creador?"))
            self.assertTrue(is_creator_question("¿Cómo se llama tu creador?"))
            self.assertFalse(is_creator_question("¿Quién creó Python?"))
            self.assertFalse(is_creator_question("¿Quién fue Ada Lovelace?"))

    def test_creator_answer_is_deterministic(self):
        with mock.patch.dict(os.environ, {"JARVIS_CREATOR": "Ada Lovelace"}):
            self.assertEqual(creator_answer(), "Fui creado por Ada Lovelace.")
            self.assertEqual(creator_answer(brief=True), "Ada Lovelace")


if __name__ == "__main__":
    unittest.main()
