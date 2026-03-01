import cv2
from core.utils import clamp_odd

def apply_blur(img, blur_type: str, ksize: int, bilateral_sigma: int):
    bt = (blur_type or "None").lower()
    if bt == "none":
        return img

    k = clamp_odd(ksize, 1, 31)

    if bt == "gaussian":
        return cv2.GaussianBlur(img, (k, k), 0)
    if bt == "median":
        return cv2.medianBlur(img, k)
    if bt == "bilateral":
        sigma = int(bilateral_sigma)
        return cv2.bilateralFilter(img, d=k, sigmaColor=sigma, sigmaSpace=sigma)

    return img

def apply_canny(bgr, t1: int, t2: int):
    gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
    edges = cv2.Canny(gray, int(t1), int(t2))
    return cv2.cvtColor(edges, cv2.COLOR_GRAY2BGR)

def apply_morphology(bgr, morph_type: str, ksize: int, iters: int):
    mt = (morph_type or "None").lower()
    if mt == "none":
        return bgr
    k = clamp_odd(ksize, 1, 31)
    iters = max(1, int(iters))
    kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (k, k))

    if mt == "erode":
        return cv2.erode(bgr, kernel, iterations=iters)
    if mt == "dilate":
        return cv2.dilate(bgr, kernel, iterations=iters)
    if mt == "open":
        return cv2.morphologyEx(bgr, cv2.MORPH_OPEN, kernel, iterations=iters)
    if mt == "close":
        return cv2.morphologyEx(bgr, cv2.MORPH_CLOSE, kernel, iterations=iters)
    return bgr

def _apply_rotate(bgr, rotate_code: str):
    rc = (rotate_code or "None").lower()
    if rc == "90cw":
        return cv2.rotate(bgr, cv2.ROTATE_90_CLOCKWISE)
    if rc == "90ccw":
        return cv2.rotate(bgr, cv2.ROTATE_90_COUNTERCLOCKWISE)
    if rc == "180":
        return cv2.rotate(bgr, cv2.ROTATE_180)
    return bgr

def _apply_flip(bgr, flip_code: str):
    fc = (flip_code or "None").lower()
    if fc == "h":
        return cv2.flip(bgr, 1)
    if fc == "v":
        return cv2.flip(bgr, 0)
    if fc == "hv":
        return cv2.flip(bgr, -1)
    return bgr

def apply_rotate_flip_keep_size(bgr, rotate_code: str, flip_code: str):
    """
    ROI içinde rotate 90 dereceler boyut değiştirir. ROI’ye geri yapıştırabilmek için:
    - rotate/flip uygula
    - sonra sonucu tekrar orijinal ROI boyutuna resize et (distorsiyon olabilir ama beklenti: "ROI dönsün")
    """
    h, w = bgr.shape[:2]
    out = _apply_rotate(bgr, rotate_code)
    out = _apply_flip(out, flip_code)
    if out.shape[:2] != (h, w):
        out = cv2.resize(out, (w, h), interpolation=cv2.INTER_LINEAR)
    return out

def apply_rotate_flip_fullframe(bgr, rotate_code: str, flip_code: str):
    out = _apply_rotate(bgr, rotate_code)
    out = _apply_flip(out, flip_code)
    return out
