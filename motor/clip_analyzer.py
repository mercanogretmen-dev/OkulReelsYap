from typing import List, Tuple
import cv2
import numpy as np
from PIL import Image, ImageOps


def _score_frame(frame: np.ndarray) -> Tuple[float, np.ndarray]:
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    sharpness = float(cv2.Laplacian(gray, cv2.CV_64F).var())
    brightness = float(np.mean(gray))
    bright_penalty = 1.0
    if brightness < 35 or brightness > 235:
        bright_penalty = 0.4
    elif 70 <= brightness <= 195:
        bright_penalty = 1.15
    return sharpness * bright_penalty, gray


def pick_best_segment(video_path: str, needed_duration: float) -> Tuple[float, float]:
    """Pick the sharpest, best-lit, most lively segment of length `needed_duration`."""
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        return 0.0, needed_duration

    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    frame_count = cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0
    total_dur = frame_count / fps if fps > 0 else 0.0

    if total_dur <= needed_duration + 0.25 or total_dur <= 0:
        cap.release()
        return 0.0, min(total_dur, needed_duration) if total_dur > 0 else needed_duration

    margin = 0.35 if total_dur > needed_duration + 0.9 else 0.0
    max_start = max(0.0, total_dur - needed_duration - margin)
    candidate_starts = np.linspace(margin, max_start, num=8)

    best_start = margin
    best_score = -1.0

    for st in candidate_starts:
        scores = []
        grays = []
        for frac in (0.15, 0.5, 0.85):
            t = min(total_dur - 0.05, st + needed_duration * frac)
            cap.set(cv2.CAP_PROP_POS_MSEC, t * 1000.0)
            ok, frame = cap.read()
            if ok and frame is not None:
                small = cv2.resize(frame, (320, 180))
                s, g = _score_frame(small)
                scores.append(s)
                grays.append(g)
        if scores:
            motion_bonus = 1.0
            if len(grays) >= 2:
                diffs = [
                    float(np.mean(cv2.absdiff(grays[i], grays[i + 1])))
                    for i in range(len(grays) - 1)
                ]
                avg_motion = float(np.mean(diffs))
                if 4.0 <= avg_motion <= 28.0:
                    motion_bonus = 1.2
                elif avg_motion > 45.0:
                    motion_bonus = 0.75
            avg_score = float(np.mean(scores)) * motion_bonus
            if avg_score > best_score:
                best_score = avg_score
                best_start = float(st)

    cap.release()
    return round(best_start, 3), round(needed_duration, 3)


def _detect_centers_in_frames(frames_rgb: List[np.ndarray]) -> float:
    """Shared face-center detector returning median normalized cx in [0.15, 0.85]."""
    if not frames_rgb:
        return 0.5

    centers = []
    mp_detector = None
    try:
        import mediapipe as mp

        if hasattr(mp, "solutions") and hasattr(mp.solutions, "face_detection"):
            mp_detector = mp.solutions.face_detection.FaceDetection(
                model_selection=0, min_detection_confidence=0.45
            )
    except Exception:
        mp_detector = None

    haar = None
    if mp_detector is None:
        cascade_path = cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
        haar = cv2.CascadeClassifier(cascade_path)

    for rgb in frames_rgb:
        if mp_detector is not None:
            res = mp_detector.process(rgb)
            if res.detections:
                for det in res.detections:
                    box = det.location_data.relative_bounding_box
                    cx = box.xmin + box.width * 0.5
                    centers.append(max(0.15, min(0.85, float(cx))))
        elif haar is not None and not haar.empty():
            gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
            faces = haar.detectMultiScale(
                gray, scaleFactor=1.15, minNeighbors=4, minSize=(40, 40)
            )
            w = gray.shape[1]
            for (x, y, fw, fh) in faces:
                cx = (x + fw * 0.5) / float(w)
                centers.append(max(0.15, min(0.85, float(cx))))

    if mp_detector is not None:
        mp_detector.close()

    if not centers:
        return 0.5
    return round(float(np.median(centers)), 3)


def detect_crop_center_x(
    video_path: str, start_sec: float, duration: float
) -> float:
    """Detect normalized horizontal face center (0.0-1.0) for smart 9:16 video cropping."""
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        return 0.5

    sample_times = [
        start_sec + duration * 0.25,
        start_sec + duration * 0.5,
        start_sec + duration * 0.75,
    ]
    frames_rgb: List[np.ndarray] = []
    for t in sample_times:
        cap.set(cv2.CAP_PROP_POS_MSEC, t * 1000.0)
        ok, frame = cap.read()
        if ok and frame is not None:
            frames_rgb.append(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))

    cap.release()
    return _detect_centers_in_frames(frames_rgb)


def detect_image_crop_center_x(image_path: str) -> float:
    """Detect normalized horizontal face center (0.0-1.0) for smart 9:16 photo cropping."""
    with Image.open(image_path) as img:
        upright = ImageOps.exif_transpose(img).convert("RGB")
        rgb = np.array(upright)
    return _detect_centers_in_frames([rgb])
