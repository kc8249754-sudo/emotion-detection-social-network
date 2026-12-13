"""Fill the ML_Models table from the metadata.json files exported by the notebook."""
import json

from django.conf import settings
from django.core.management.base import BaseCommand

from ai_services.models import MLModel

TASKS = {"emotion": MLModel.EMOTION, "sentiment": MLModel.SENTIMENT, "cyberbullying": MLModel.CYBERBULLYING}


class Command(BaseCommand):
    help = "Register the saved notebook models (name, file path, test F1) in the ML_Models table."

    def handle(self, *args, **opts):
        for folder, mtype in TASKS.items():
            d = settings.AI_ARTIFACTS_DIR / folder
            meta_file = d / "metadata.json"
            if not (d / "model.joblib").is_file():
                self.stdout.write(self.style.WARNING(f"{folder}: no model.joblib in {d} - skipped"))
                MLModel.objects.filter(model_type=mtype).update(status="Inactive")
                continue
            meta = json.loads(meta_file.read_text(encoding="utf-8")) if meta_file.is_file() else {}
            tm = meta.get("test_metrics", {})
            f1 = tm.get("f1_macro", tm.get("f1"))
            MLModel.objects.update_or_create(model_type=mtype, defaults={
                "model_name": meta.get("model_name", "unknown"), "model_file_path": str(d / "model.joblib"),
                "evaluation_f1_score": f1, "status": "Active"})
            self.stdout.write(self.style.SUCCESS(f"{folder}: registered {meta.get('model_name', 'unknown')} (F1={f1})"))
