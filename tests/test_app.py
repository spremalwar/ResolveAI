import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import app
from engine import GUIDES, predict, read, search, triage


class ResolveTests(unittest.TestCase):
    def test_data(self):
        self.assertEqual(len({g["id"] for g in GUIDES}), len(GUIDES))
        self.assertEqual(
            {g["queue"] for g in GUIDES}, {x["queue"] for x in read("train.csv")}
        )

    def test_classify(self):
        self.assertEqual(predict("outlook outbox"), "Email")

    def test_unknown(self):
        self.assertEqual(triage("broken coffee machine")["action"], "review")

    def test_rank(self):
        self.assertEqual(search("VPN error 809")[0]["id"], "VPN-809")

    def test_draft(self):
        self.assertEqual(triage("VPN error 809")["source"], "VPN-809")

    def test_impact(self):
        self.assertEqual(triage("printer offline", "team")["priority"], "P2")

    @patch("engine.generate")
    def test_bypass(self, mock):
        for text, impact in [
            ("VPN error 809", "outage"),
            ("something", "single"),
            ("phishing email", "single"),
        ]:
            self.assertEqual(triage(text, impact, True)["action"], "review")
        mock.assert_not_called()

    @patch("engine.generate")
    def test_generated(self, mock):
        mock.return_value = {
            "action": "draft",
            "source": "VPN-809",
            "answer": "Check connectivity.",
        }
        self.assertEqual(triage("VPN error 809", llm=True)["mode"], "Ollama v1")

    @patch("engine.generate")
    def test_bad_citation(self, mock):
        mock.return_value = {"action": "draft", "source": "fake", "answer": "test"}
        self.assertEqual(triage("VPN error 809", llm=True)["action"], "review")

    @patch("engine.generate", side_effect=TimeoutError())
    def test_timeout(self, mock):
        self.assertIsNone(triage("VPN error 809", llm=True)["source"])

    def test_validation(self):
        for value in ["", None, 12, "ab", "x" * 3001]:
            with self.assertRaises(ValueError):
                triage(value)

    def test_prompt(self):
        with self.assertRaises(ValueError):
            triage("VPN error 809", version="../foo")

    def test_storage(self):
        with (
            tempfile.TemporaryDirectory() as d,
            patch.object(app, "DB", Path(d) / "a.db"),
        ):
            res = app.handle("/triage", b'{"text":"VPN error 809"}')
            app.handle(
                "/rate", json.dumps({"id": res["id"], "helpful": False}).encode()
            )
            row = app.handle("/history")["rows"][0]
            self.assertEqual(row["helpful"], 0)
            self.assertNotIn("text", row)

    def test_bad_image(self):
        with self.assertRaises(ValueError):
            app.handle("/ocr", b"bad")
