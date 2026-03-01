import numpy as np

def clamp_rect(x, y, w, h, W, H):
    x = max(0, min(int(x), W - 1))
    y = max(0, min(int(y), H - 1))
    w = max(1, min(int(w), W - x))
    h = max(1, min(int(h), H - y))
    return x, y, w, h

def apply_to_roi(frame, rect, fn):
    """
    frame: BGR
    rect: (x,y,w,h)
    fn: function that takes ROI (BGR) returns processed ROI (BGR)
    """
    if rect is None:
        return fn(frame)

    H, W = frame.shape[:2]
    x, y, w, h = rect
    x, y, w, h = clamp_rect(x, y, w, h, W, H)

    out = frame.copy()
    roi = out[y:y+h, x:x+w]
    roi2 = fn(roi)
    if roi2 is None:
        return out
    out[y:y+h, x:x+w] = roi2
    return out
