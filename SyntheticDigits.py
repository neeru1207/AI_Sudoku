'''Generates synthetic printed digits (1-9) centered in 28x28 grayscale canvases
matching the MNIST / Recognizer.preprocess_image format (20px max side centered in 28x28).
Used to augment MNIST handwritten digits so printed Sudoku puzzles are recognized accurately.'''
import glob
import os
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont


PREFERRED_FONT_PREFIXES = (
    "arial", "calibri", "segoe", "verdana", "tahoma", "trebuc",
    "consola", "cour", "times", "georgia", "cambria", "bahnschrift",
    "dejavu", "liberation", "noto", "ubuntu", "helvetica", "roboto",
)


def _discover_fonts(max_fonts=24):
    search_dirs = [
        r"C:\Windows\Fonts",
        "/usr/share/fonts",
        "/Library/Fonts",
        "/System/Library/Fonts",
    ]
    found = []
    for d in search_dirs:
        if not os.path.isdir(d):
            continue
        for path in glob.glob(os.path.join(d, "**", "*.ttf"), recursive=True):
            base = os.path.basename(path).lower()
            if any(base.startswith(p) for p in PREFERRED_FONT_PREFIXES):
                # Skip italic-only/symbol/condensed extremes that distort digits
                if "sym" in base or "emoji" in base or "wing" in base:
                    continue
                found.append(path)
    # Deduplicate and cap
    found = sorted(set(found))
    return found[:max_fonts]


def _normalize_to_28x28(binary_img):
    coords = cv2.findNonZero(binary_img)
    if coords is None:
        return None
    x, y, w, h = cv2.boundingRect(coords)
    roi = binary_img[y:y + h, x:x + w]
    scale = 20.0 / max(w, h)
    nw = max(1, int(round(w * scale)))
    nh = max(1, int(round(h * scale)))
    resized = cv2.resize(roi, (nw, nh), interpolation=cv2.INTER_AREA)
    canvas = np.zeros((28, 28), dtype=np.uint8)
    y_off = (28 - nh) // 2
    x_off = (28 - nw) // 2
    canvas[y_off:y_off + nh, x_off:x_off + nw] = resized
    return canvas


def _augment(img, rng):
    samples = [img]
    # Slight rotations (-5 to +5 deg)
    for angle in (-4, 4):
        M = cv2.getRotationMatrix2D((14, 14), angle, 1.0)
        rot = cv2.warpAffine(img, M, (28, 28), flags=cv2.INTER_LINEAR, borderValue=0)
        norm = _normalize_to_28x28((rot > 64).astype(np.uint8) * 255)
        if norm is not None:
            samples.append(norm)
    # Slight dilation / erosion to mimic varying print ink weight & thresholding
    k = np.ones((2, 2), np.uint8)
    dil = _normalize_to_28x28(cv2.dilate(img, k, iterations=1))
    if dil is not None:
        samples.append(dil)
    ero = _normalize_to_28x28(cv2.erode(img, k, iterations=1))
    if ero is not None:
        samples.append(ero)
    # Slight Gaussian blur
    blur = cv2.GaussianBlur(img, (3, 3), 0.6)
    samples.append(blur)
    return samples


def generate_printed_digits(seed=42):
    rng = np.random.default_rng(seed)
    fonts = _discover_fonts()
    images = []
    labels = []

    # 1. System TTF fonts via Pillow
    for fpath in fonts:
        try:
            font = ImageFont.truetype(fpath, 44)
        except Exception:
            continue
        for digit in range(1, 10):
            pil_img = Image.new("L", (64, 64), 0)
            draw = ImageDraw.Draw(pil_img)
            draw.text((14, 6), str(digit), fill=255, font=font)
            arr = np.array(pil_img, dtype=np.uint8)
            _, arr = cv2.threshold(arr, 100, 255, cv2.THRESH_BINARY)
            norm = _normalize_to_28x28(arr)
            if norm is not None:
                for aug in _augment(norm, rng):
                    images.append(aug)
                    labels.append(digit)

    # 2. OpenCV Hershey fonts as a universal cross-platform fallback
    cv_fonts = [
        cv2.FONT_HERSHEY_SIMPLEX,
        cv2.FONT_HERSHEY_DUPLEX,
        cv2.FONT_HERSHEY_COMPLEX,
        cv2.FONT_HERSHEY_TRIPLEX,
    ]
    for cvf in cv_fonts:
        for thickness in (2, 3):
            for digit in range(1, 10):
                canvas = np.zeros((64, 64), dtype=np.uint8)
                cv2.putText(canvas, str(digit), (14, 48), cvf, 1.4, 255, thickness, cv2.LINE_AA)
                _, canvas = cv2.threshold(canvas, 100, 255, cv2.THRESH_BINARY)
                norm = _normalize_to_28x28(canvas)
                if norm is not None:
                    for aug in _augment(norm, rng):
                        images.append(aug)
                        labels.append(digit)

    return np.array(images, dtype=np.uint8), np.array(labels, dtype=np.int64)
