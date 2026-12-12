"""
Image processing service — clean up uploaded photos.

Owner: Yang Zheng-Wen

Steps:
  1. Open with Pillow (handles phone EXIF rotation; HEIC if pillow-heif is installed)
  2. Resize to max 1600 px on the long side
  3. Gentle contrast restoration for faded old photos (CLAHE on the L channel)
  4. Count faces with OpenCV's Haar cascade (stored as metadata)
"""
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageOps

try:  # optional iPhone HEIC support
    from pillow_heif import register_heif_opener
    register_heif_opener()
except Exception:
    pass

MAX_SIDE = 1600


def preprocess_photo(input_path: Path, output_path: Path) -> dict:
    try:
        pil = Image.open(input_path)
        pil = ImageOps.exif_transpose(pil).convert("RGB")
    except Exception as e:
        raise ValueError(f"Could not read image: {e}")

    pil.thumbnail((MAX_SIDE, MAX_SIDE), Image.LANCZOS)
    img = cv2.cvtColor(np.array(pil), cv2.COLOR_RGB2BGR)

    # restore contrast on faded scans without changing colours
    lab = cv2.cvtColor(img, cv2.COLOR_BGR2LAB)
    l, a, b = cv2.split(lab)
    l = cv2.createCLAHE(clipLimit=1.6, tileGridSize=(8, 8)).apply(l)
    img = cv2.cvtColor(cv2.merge([l, a, b]), cv2.COLOR_LAB2BGR)

    faces = 0
    try:
        xml = Path(cv2.data.haarcascades) / "haarcascade_frontalface_default.xml"
        if not xml.exists():
            raise FileNotFoundError("face model not bundled with this OpenCV")
        cascade = cv2.CascadeClassifier(str(xml))
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        faces = len(cascade.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=5, minSize=(30, 30)))
    except Exception as e:
        print(f"[image_proc] face detection skipped: {e}")

    cv2.imwrite(str(output_path), img, [cv2.IMWRITE_JPEG_QUALITY, 92])
    h, w = img.shape[:2]
    return {"width": w, "height": h, "faces_detected": faces}


def make_thumbnail(input_path: Path, output_path: Path, size: int = 480) -> None:
    img = cv2.imread(str(input_path))
    if img is None:
        return
    h, w = img.shape[:2]
    side = min(h, w)
    y0, x0 = (h - side) // 2, (w - side) // 2
    img = cv2.resize(img[y0:y0 + side, x0:x0 + side], (size, size), interpolation=cv2.INTER_AREA)
    cv2.imwrite(str(output_path), img, [cv2.IMWRITE_JPEG_QUALITY, 85])
