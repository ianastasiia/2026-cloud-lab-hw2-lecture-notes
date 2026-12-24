import json
import unittest
import tempfile
from pathlib import Path
from unittest.mock import patch

from app.worker.speechkit import parse_recognition
from app.worker.summarizer import split_text, summarize
from app.worker.pdf_generator import generate_pdf
from app.worker.errors import PermanentJobError


class ProcessingTests(unittest.TestCase):

    def test_split_short_text(self):
        self.assertEqual(
            split_text("Короткая лекция"),
            ["Короткая лекция"],
        )

    def test_split_long_text(self):
        text = "облачные технологии " * 100
        chunks = split_text(text, limit=100)

        self.assertGreater(len(chunks), 1)
        self.assertTrue(
            all(len(chunk) <= 100 for chunk in chunks)
        )

    def test_split_preserves_text(self):
        text = "Облачные сервисы и виртуализация"

        self.assertEqual(
            " ".join(split_text(text, limit=20)),
            text,
        )

    def test_empty_transcript(self):
        with self.assertRaises(PermanentJobError):
            summarize("")

    @patch("app.worker.summarizer.complete_text")
    def test_summarize_short(self, complete):
        complete.return_value = "Готовый конспект."

        self.assertEqual(
            summarize("Текст лекции."),
            "Готовый конспект.",
        )

        complete.assert_called_once()

    def test_parse_recognition(self):
        data = {
            "result": {
                "final": {
                    "alternatives": [
                        {
                            "text": "Облачные технологии.",
                            "startTimeMs": "0",
                        }
                    ]
                }
            }
        }

        self.assertEqual(
            parse_recognition(json.dumps(data)),
            "Облачные технологии.",
        )

    def test_empty_recognition(self):
        self.assertEqual(
            parse_recognition(""),
            "",
        )

    def test_generate_pdf(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "lecture.pdf"

            generate_pdf(
                "Лекция № 1",
                "Тестовый конспект на русском языке.",
                path,
            )

            self.assertTrue(path.exists())
            self.assertTrue(
                path.read_bytes().startswith(b"%PDF")
            )
