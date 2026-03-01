import time
import copy
from PyQt5.QtCore import QObject, QTimer, pyqtSignal, QThread, pyqtSlot, Qt
from core.logger import get_logger
from core.media_source import MediaSource
from core.settings import Settings
from core.pipeline import Pipeline
from core.operations.color import convert_colorspace

log = get_logger()


class _FrameWorker(QObject):
    processed_ready = pyqtSignal(object, object, int)  # orig_bgr, processed_display, settings_version

    def __init__(self, pipeline: Pipeline):
        super().__init__()
        self.pipeline = pipeline

    @pyqtSlot(object, object, int)
    def process(self, orig_bgr, settings, version: int):
        try:
            # pipeline.apply may be CPU heavy; run in worker thread
            processed = self.pipeline.apply(orig_bgr, settings)
            self.processed_ready.emit(orig_bgr, processed, version)
        except Exception as e:
            log.exception(f"[WORKER] processing failed: {e}")

class VideoController(QObject):
    frame_pair_ready = pyqtSignal(object, object, int)  # (orig_bgr, processed_display, settings_version)
    info_updated = pyqtSignal(dict)
    # signal to request background processing (orig_bgr, settings, version)
    _process_request = pyqtSignal(object, object, int)

    def __init__(self, media: MediaSource, settings: Settings, pipeline: Pipeline, parent=None):
        super().__init__(parent)
        self.media = media
        self.settings = settings
        self.pipeline = pipeline

        self.timer = QTimer(self)
        self.timer.timeout.connect(self._on_tick)

        self._last_fps_t = time.time()
        self._frames_in_window = 0
        self._live_fps = 0.0

        # background worker thread for heavy frame processing
        self._worker_thread = QThread()
        self._worker = _FrameWorker(self.pipeline)
        self._worker.moveToThread(self._worker_thread)
        self._process_request.connect(self._worker.process, Qt.QueuedConnection)
        self._worker.processed_ready.connect(self._on_worker_processed)
        self._worker_thread.start()
        self._worker_processing = False
        # snapshot of settings used for background processing and a version counter
        try:
            import copy
            self._settings_snapshot = copy.deepcopy(self.settings)
        except Exception:
            self._settings_snapshot = self.settings
        self._settings_version = 0

    def is_playing(self):
        return self.timer.isActive()

    def play(self):
        if self.media.mode != "video" or self.media.cap is None:
            log.info("[CTRL] play ignored (no video).")
            return
        self._update_timer_interval()
        self.timer.start()
        log.info("[CTRL] play")

    def pause(self):
        self.timer.stop()
        log.info("[CTRL] pause")

    def stop(self):
        self.timer.stop()
        if self.media.mode == "video":
            self.media.seek_frame(0)
        self._emit_info()
        log.info("[CTRL] stop")

    def set_speed(self, speed: float):
        self.settings.speed = float(speed)
        self._update_timer_interval()
        log.info(f"[CTRL] speed={self.settings.speed}")

    def update_settings(self, settings: Settings):
        """Call when UI Settings change: take a snapshot and increment version."""
        try:
            import copy
            self._settings_snapshot = copy.deepcopy(settings)
        except Exception:
            self._settings_snapshot = settings
        self._settings_version += 1
        log.debug(f"[CTRL] settings updated -> version={self._settings_version}")

    def seek_ratio(self, ratio: float):
        if self.media.mode != "video" or self.media.frame_count <= 0:
            return
        idx = int(ratio * (self.media.frame_count - 1))
        self.media.seek_frame(idx)
        frame = self.media.read_frame()
        self._push_frame(frame)
        log.debug(f"[CTRL] seek_ratio={ratio:.3f} idx={idx}")

    def jump_seconds(self, delta_sec: float):
        if self.media.mode != "video" or self.media.fps <= 0:
            return
        delta_frames = int(delta_sec * self.media.fps)
        target = self.media.current_index + delta_frames
        self.media.seek_frame(target)
        frame = self.media.read_frame()
        self._push_frame(frame)
        log.info(f"[CTRL] jump {delta_sec:+.1f}s -> frame {self.media.current_index}")

    def render_current(self):
        frame = self.media.read_frame()
        self._push_frame(frame)

    def _update_timer_interval(self):
        fps = self.media.fps if self.media.fps > 0 else 25.0
        speed = max(0.05, float(self.settings.speed))
        interval_ms = int(1000 / (fps * speed))
        interval_ms = max(1, min(200, interval_ms))
        self.timer.setInterval(interval_ms)
        log.debug(f"[CTRL] timer interval={interval_ms}ms (fps={fps:.2f}, speed={speed})")

    def _on_tick(self):
        frame = self.media.read_frame()
        if frame is None:
            self.pause()
            log.info("[CTRL] video ended or frame read failed.")
            return
        self._push_frame(frame)

    def _push_frame(self, frame_bgr):
        if frame_bgr is None:
            return
        # Emit a fast preview immediately for responsive playback
        try:
            display = self.pipeline.preview(frame_bgr, self._settings_snapshot)
        except Exception:
            # fallback to simple colorspace conversion
            try:
                display = convert_colorspace(frame_bgr, getattr(self._settings_snapshot, 'colorspace', 'BGR'))
            except Exception:
                display = frame_bgr
        # emit immediate display with current settings version
        self.frame_pair_ready.emit(frame_bgr, display, self._settings_version)

        # If worker is idle, request background processing (worker will emit processed_ready when done)
        if not getattr(self, '_worker_processing', False):
            try:
                # request background processing with the current snapshot + version
                self._worker_processing = True
                try:
                    import copy
                    settings_clone = copy.deepcopy(self._settings_snapshot)
                except Exception:
                    settings_clone = self._settings_snapshot
                self._process_request.emit(frame_bgr.copy(), settings_clone, self._settings_version)
            except Exception:
                # fallback to synchronous processing if queued signal fails
                processed = self.pipeline.apply(frame_bgr, self._settings_snapshot)
                self.frame_pair_ready.emit(frame_bgr, processed, self._settings_version)
                self._worker_processing = False

        # live fps calc
        self._frames_in_window += 1
        now = time.time()
        if now - self._last_fps_t >= 1.0:
            self._live_fps = self._frames_in_window / (now - self._last_fps_t)
            self._frames_in_window = 0
            self._last_fps_t = now

        self._emit_info()

    def _emit_info(self):
        info = {
            "mode": self.media.mode,
            "fps_src": self.media.fps,
            "fps_live": self._live_fps,
            "time": self.media.get_current_time_sec(),
            "duration": self.media.get_duration_sec(),
            "index": self.media.current_index,
            "frame_count": self.media.frame_count,
            "res": (self.media.width, self.media.height),
        }
        self.info_updated.emit(info)

    @pyqtSlot(object, object)
    @pyqtSlot(object, object, int)
    def _on_worker_processed(self, orig_bgr, processed_display, version: int):
        # receive processed frame from worker and forward to UI
        if orig_bgr is None or processed_display is None:
            self._worker_processing = False
            return
        # Only forward processed frames that match the latest settings version
        if version == getattr(self, '_settings_version', 0):
            self.frame_pair_ready.emit(orig_bgr, processed_display, version)
        else:
            log.debug(f"[CTRL] discarding processed frame for stale version {version} (current={self._settings_version})")
        # mark worker idle so next frame can be queued
        self._worker_processing = False
