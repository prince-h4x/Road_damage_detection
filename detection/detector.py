from pathlib import Path
from ultralytics import YOLO


class RoadDamageDetector:

    def __init__(self, model_path=None, confidence=0.25):
        self.model_path = Path(model_path) if model_path else None
        self.confidence = confidence
        self.model = None

    def load_model(self):
        if self.model_path is None:
            print("No AI model specified.")
            return False

        if not self.model_path.exists():
            print("Model file not found:", self.model_path)
            return False

        try:
            self.model = YOLO(str(self.model_path))
            print("AI model loaded:", self.model_path)
            return True
        except Exception as error:
            print("Could not load AI model:", error)
            return False

    def detect(self, image_path):
        if self.model is None:
            raise RuntimeError("AI model is not loaded.")

        image_file = Path(image_path)

        if not image_file.exists():
            raise FileNotFoundError(f"Image not found: {image_file}")

        results = self.model.predict(
            source=str(image_file),
            conf=self.confidence,
            device=None,
            verbose=False
        )

        return results[0]