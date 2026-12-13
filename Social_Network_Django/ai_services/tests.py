import tempfile
from pathlib import Path

from django.test import SimpleTestCase, override_settings

from . import predict
from .cyberbullying_service import check_cyberbullying
from .emotion_service import detect_emotions
from .sentiment_service import analyze_sentiment
from ._core import AIUnavailable
from .testing import build_stub_artifacts

STUB = build_stub_artifacts()


@override_settings(AI_ARTIFACTS_DIR=STUB)
class ServiceTests(SimpleTestCase):
    def test_emotion_returns_multiple_labels_with_scores(self):
        out = detect_emotions("so happy and excited but also scared and terrified")
        labels = {e["label"] for e in out}
        self.assertTrue({"joy", "fear"} <= labels, out)
        self.assertTrue(all(0 <= e["score"] <= 1 for e in out))
        self.assertEqual(out, sorted(out, key=lambda e: -e["score"]))

    def test_emotion_applies_saved_thresholds(self):
        rows = {r["label"]: r for r in predict.predict_emotions("so happy and excited", return_all=True)}
        for lab, thr in (("joy", 0.5), ("fear", 0.4), ("anger", 0.5)):
            self.assertEqual(rows[lab]["predicted"], rows[lab]["score"] >= thr)

    def test_emotion_empty_text_returns_nothing(self):
        self.assertEqual(detect_emotions("   https://example.com   "), [])

    def test_sentiment_labels_and_scores(self):
        pos = analyze_sentiment("i love this great wonderful thing")
        neg = analyze_sentiment("awful terrible hate this")
        self.assertEqual((pos["label"], neg["label"]), ("Positive", "Negative"))
        self.assertTrue(0 < pos["score"] <= 1)
        with self.assertRaises(ValueError):
            analyze_sentiment("   ")

    def test_cyberbullying_flag_and_threshold(self):
        bad = check_cyberbullying("you are stupid and ugly loser")
        ok = check_cyberbullying("have a nice day friend")
        self.assertEqual((bad["label"], ok["label"]), ("Flagged", "Safe"))
        self.assertEqual(bad["threshold"], 0.5)
        self.assertGreater(bad["score"], ok["score"])

    def test_preprocessing_keeps_negation_and_punctuation(self):
        c = predict.clean_text("I am NOT happy!!! <b>see</b> https://x.io @bob")
        self.assertIn("not happy!!!", c); self.assertNotIn("http", c); self.assertIn("@user", c)


class MissingModelTests(SimpleTestCase):
    def test_missing_artifacts_raise_clear_error(self):
        with override_settings(AI_ARTIFACTS_DIR=Path(tempfile.mkdtemp())):
            for fn, arg in ((detect_emotions, "hello"), (analyze_sentiment, "hello"), (check_cyberbullying, "hello")):
                with self.assertRaises(AIUnavailable) as cm:
                    fn(arg)
                self.assertIn("not available", str(cm.exception))
