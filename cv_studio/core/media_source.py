import cv2
from core.logger import get_logger
from core.utils import read_image_unicode_safe

log = get_logger()

class MediaSource:
    def __init__(self):
        self.mode = None  # "image" / "video"
        self.path = None

        self.image_bgr = None

        self.cap = None
        self.fps = 0.0
        self.frame_count = 0
        self.width = 0
        self.height = 0
        self.current_index = 0

    def close(self):
        if self.cap is not None:
            try:
                self.cap.release()
            except Exception:
                pass
        self.cap = None
        self.image_bgr = None
        self.mode = None
        self.path = None
        self.fps = 0.0
        self.frame_count = 0
        self.width = 0
        self.height = 0
        self.current_index = 0
        log.info("[MEDIA] Closed media source.")

    def open_image(self, path: str) -> bool:
        self.close()
        self.mode = "image"
        self.path = path

        img = read_image_unicode_safe(path)
        if img is None:
            log.error(f"[MEDIA] Failed to open image: {path}")
            return False

        self.image_bgr = img
        self.height, self.width = img.shape[:2]
        log.info(f"[MEDIA] Image opened: {path} ({self.width}x{self.height})")
        return True

    def open_video(self, path: str) -> bool:
        self.close()
        self.mode = "video"
        self.path = path

        cap = cv2.VideoCapture(path)
        if not cap.isOpened():
            log.error(f"[MEDIA] Failed to open video: {path}")
            self.close()
            return False

        self.cap = cap
        self.fps = float(cap.get(cv2.CAP_PROP_FPS) or 0.0)
        self.frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
        self.width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH) or 0)
        self.height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or 0)
        self.current_index = 0

        log.info(f"[MEDIA] Video opened: {path} ({self.width}x{self.height}) fps={self.fps:.2f} frames={self.frame_count}")
        return True

    def read_frame(self):
        if self.mode == "image":
            return self.image_bgr.copy() if self.image_bgr is not None else None

        if self.mode != "video" or self.cap is None:
            return None

        ok, frame = self.cap.read()
        if not ok:
            return None

        self.current_index = int(self.cap.get(cv2.CAP_PROP_POS_FRAMES) or (self.current_index + 1))
        return frame

    def seek_frame(self, frame_index: int) -> bool:
        if self.mode != "video" or self.cap is None:
            return False
        frame_index = max(0, min(frame_index, max(0, self.frame_count - 1)))
        ok = self.cap.set(cv2.CAP_PROP_POS_FRAMES, frame_index)
        if ok:
            self.current_index = frame_index
        log.debug(f"[MEDIA] Seek to frame {frame_index} ok={ok}")
        return bool(ok)

    def get_duration_sec(self) -> float:
        if self.mode != "video" or self.fps <= 0 or self.frame_count <= 0:
            return 0.0
        return self.frame_count / self.fps

    def get_current_time_sec(self) -> float:
        if self.mode != "video" or self.fps <= 0:
            return 0.0
        return self.current_index / self.fps
