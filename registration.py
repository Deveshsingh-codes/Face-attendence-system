from __future__ import annotations

import cv2
import numpy as np

from config import CAMERA_INDEX, SAMPLE_COUNT
from face_engine import FaceEngine


def capture_face_samples(engine: FaceEngine, sample_count: int = SAMPLE_COUNT, camera_index: int = CAMERA_INDEX) -> list[np.ndarray]:
    camera = cv2.VideoCapture(camera_index)
    if not camera.isOpened():
        raise RuntimeError('Camera is unavailable or permission was denied.')
    samples: list[np.ndarray] = []
    try:
        while len(samples) < sample_count:
            ok, frame = camera.read()
            if not ok:
                continue
            faces = engine.detect(frame)
            if len(faces) == 1:
                x, y, width, height = faces[0]
                samples.append(frame[y:y + height, x:x + width].copy())
            cv2.imshow('Registration - look at the camera (press Q to cancel)', frame)
            if cv2.waitKey(1) & 0xFF == ord('q'):
                break
    finally:
        camera.release()
        cv2.destroyAllWindows()
    if len(samples) < sample_count:
        raise RuntimeError(f'Only {len(samples)} face samples were captured. Please try again.')
    return samples
