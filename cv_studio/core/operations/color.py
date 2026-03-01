import numpy as np
import cv2

def apply_brightness_contrast(bgr, brightness: int, contrast: float):
    # brightness: -100..100, contrast: 0.2..3
    beta = float(brightness) * 2.0  # scale
    alpha = float(contrast)
    out = cv2.convertScaleAbs(bgr, alpha=alpha, beta=beta)
    return out

def apply_gamma(bgr, gamma: float):
    gamma = max(0.01, float(gamma))
    inv = 1.0 / gamma
    table = (np.array([(i / 255.0) ** inv for i in range(256)]) * 255).astype("uint8")
    return cv2.LUT(bgr, table)

def apply_rgb_gains(bgr, b_gain: float, g_gain: float, r_gain: float):
    b, g, r = cv2.split(bgr)
    b = cv2.convertScaleAbs(b, alpha=float(b_gain), beta=0)
    g = cv2.convertScaleAbs(g, alpha=float(g_gain), beta=0)
    r = cv2.convertScaleAbs(r, alpha=float(r_gain), beta=0)
    return cv2.merge([b, g, r])

def convert_colorspace(bgr, colorspace: str):
    cs = (colorspace or "BGR").upper()
    if cs == "BGR":
        return bgr
    if cs == "RGB":
        return cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
    if cs == "GRAY":
        return cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
    if cs == "HSV":
        return cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV)
    if cs == "LAB":
        return cv2.cvtColor(bgr, cv2.COLOR_BGR2LAB)
    if cs == "YCRCB":
        return cv2.cvtColor(bgr, cv2.COLOR_BGR2YCrCb)
    return bgr
