import numpy as np
import cv2
from core.logger import get_logger

log = get_logger()

def clamp_odd(n: int, lo: int = 1, hi: int = 31) -> int:
    n = max(lo, min(hi, int(n)))
    if n % 2 == 0:
        n += 1
        if n > hi:
            n -= 2
    return max(lo, min(hi, n))

def read_image_unicode_safe(path: str):
    """
    Windows'ta Türkçe karakterli path sorununu çözmek için:
    file bytes -> np -> cv2.imdecode
    """
    try:
        with open(path, "rb") as f:
            data = f.read()
        arr = np.frombuffer(data, np.uint8)
        img = cv2.imdecode(arr, cv2.IMREAD_COLOR)
        if img is None:
            log.error(f"[IMAGE] cv2.imdecode returned None for: {path}")
        return img
    except Exception as e:
        log.exception(f"[IMAGE] Unicode-safe read failed: {e}")
        return None

def format_time(seconds: float) -> str:
    seconds = max(0.0, float(seconds))
    h = int(seconds // 3600)
    m = int((seconds % 3600) // 60)
    s = int(seconds % 60)
    if h > 0:
        return f"{h:02d}:{m:02d}:{s:02d}"
    return f"{m:02d}:{s:02d}"
