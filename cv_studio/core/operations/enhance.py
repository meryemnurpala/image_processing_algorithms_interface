import cv2
import numpy as np

def unsharp_mask(bgr, amount: float = 0.7, radius: int = 3):
    """
    amount: 0..2
    radius: blur kernel radius (odd kernel internally)
    """
    amount = float(max(0.0, min(2.0, amount)))
    k = max(1, int(radius))
    k = k if k % 2 == 1 else k + 1

    blurred = cv2.GaussianBlur(bgr, (k, k), 0)
    # sharpened = bgr*(1+a) + blurred*(-a)
    sharpened = cv2.addWeighted(bgr, 1.0 + amount, blurred, -amount, 0)
    return sharpened

def upscale(bgr, factor: float, interp: str):
    factor = float(max(1.0, factor))
    if factor == 1.0:
        return bgr

    h, w = bgr.shape[:2]
    nw, nh = int(w * factor), int(h * factor)

    interp = (interp or "LANCZOS").upper()
    if interp == "NEAREST":
        it = cv2.INTER_NEAREST
    elif interp == "BILINEAR":
        it = cv2.INTER_LINEAR
    elif interp == "BICUBIC":
        it = cv2.INTER_CUBIC
    else:
        it = cv2.INTER_LANCZOS4

    return cv2.resize(bgr, (nw, nh), interpolation=it)
