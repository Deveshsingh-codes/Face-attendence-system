from __future__ import annotations

import logging
from pathlib import Path

import cv2
import numpy as np

from config import FACE_THRESHOLD, FACES_DIR

logger = logging.getLogger(__name__)


class FaceEngine:
    def __init__(self, faces_dir: Path = FACES_DIR, threshold: float = FACE_THRESHOLD):
        self.faces_dir = faces_dir
        self.threshold = threshold
        cascade_path = Path(cv2.data.haarcascades) / 'haarcascade_frontalface_default.xml'
        if not cascade_path.exists():
            raise FileNotFoundError('OpenCV face detection model is missing.')
        self.detector = cv2.CascadeClassifier(str(cascade_path))
        self.recognizer = None
        self._use_lbph = hasattr(cv2, 'face') and hasattr(cv2.face, 'LBPHFaceRecognizer_create')
        if self._use_lbph:
            self.recognizer = cv2.face.LBPHFaceRecognizer_create()
        self.templates: dict[int, list[np.ndarray]] = {}
        self.reload()

    @property
    def using_lbph(self) -> bool:
        return self._use_lbph

    def detect(self, frame: np.ndarray) -> list[tuple[int, int, int, int]]:
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        return [tuple(int(value) for value in box) for box in self.detector.detectMultiScale(gray, 1.2, 5, minSize=(80, 80))]

    @staticmethod
    def _normalize(gray: np.ndarray) -> np.ndarray:
        return cv2.resize(gray, (160, 160), interpolation=cv2.INTER_AREA)

    def save_samples(self, student_id: int, samples: list[np.ndarray]) -> Path:
        folder = self.faces_dir / f'student_{student_id}'
        folder.mkdir(parents=True, exist_ok=True)
        for index, sample in enumerate(samples, 1):
            cv2.imwrite(str(folder / f'sample_{index}.jpg'), self._normalize(cv2.cvtColor(sample, cv2.COLOR_BGR2GRAY)))
        self.reload()
        return folder

    def remove_samples(self, student_id: int) -> None:
        folder = self.faces_dir / f'student_{student_id}'
        if folder.exists():
            for file in folder.glob('*.jpg'):
                file.unlink(missing_ok=True)
            folder.rmdir()
        self.reload()

    def reload(self) -> None:
        self.templates = {}
        if not self.faces_dir.exists():
            return
        for folder in self.faces_dir.glob('student_*'):
            try:
                student_id = int(folder.name.split('_', 1)[1])
            except ValueError:
                continue
            images = []
            for file in folder.glob('*.jpg'):
                image = cv2.imread(str(file), cv2.IMREAD_GRAYSCALE)
                if image is not None:
                    images.append(self._normalize(image))
            if images:
                self.templates[student_id] = images

    def recognize(self, face_image: np.ndarray) -> tuple[int | None, float]:
        if not self.templates:
            return None, 999.0
        sample = self._normalize(cv2.cvtColor(face_image, cv2.COLOR_BGR2GRAY) if len(face_image.shape) == 3 else face_image)
        best_id, best_score = None, 999.0
        for student_id, templates in self.templates.items():
            score = min(float(cv2.norm(sample, template, cv2.NORM_L2)) / 160.0 for template in templates)
            if score < best_score:
                best_id, best_score = student_id, score
        return (best_id, best_score) if best_score <= self.threshold else (None, best_score)
