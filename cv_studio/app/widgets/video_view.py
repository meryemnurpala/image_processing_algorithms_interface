import cv2
import numpy as np
from PyQt5.QtWidgets import QWidget
from PyQt5.QtCore import Qt, QRect, QPoint, pyqtSignal
from PyQt5.QtGui import QPainter, QPen, QImage, QPixmap

class VideoView(QWidget):
    roi_changed = pyqtSignal(object)  # (x,y,w,h) or None

    def __init__(self):
        super().__init__()
        self.setMouseTracking(True)
        self.setMinimumSize(640, 360)

        self._roi_select_enabled = False
        self._roi_overlay_enabled = True

        self._drawing = False
        self._p1 = QPoint()
        self._p2 = QPoint()
        self._roi_rect_widget = None

        self._orig_bgr = None
        self._proc = None  # can be GRAY or BGR/RGB-like

        self._split_view = False
        self._split_ratio = 0.5

        # mapping helpers
        self._fit_scale = 1.0
        self._fit_offset = QPoint(0, 0)
        self._fit_size = None
        self._base_pix_w = 0
        self._base_pix_h = 0

    # --- external controls ---
    def set_roi_select_enabled(self, enabled: bool):
        self._roi_select_enabled = bool(enabled)
        if not self._roi_select_enabled:
            self.clear_roi()
        self.update()

    def set_roi_overlay_enabled(self, enabled: bool):
        self._roi_overlay_enabled = bool(enabled)
        self.update()

    def set_split_view(self, enabled: bool):
        self._split_view = bool(enabled)
        self.update()

    def set_split_ratio(self, ratio: float):
        self._split_ratio = float(max(0.0, min(1.0, ratio)))
        self.update()

    def clear_roi(self):
        self._roi_rect_widget = None
        self._drawing = False
        self.update()
        self.roi_changed.emit(None)

    def set_frames(self, orig_bgr, processed):
        self._orig_bgr = orig_bgr
        self._proc = processed
        self.update()

    # --- painting helpers ---
    def _to_qpix(self, frame):
        if frame is None:
            return None

        if isinstance(frame, np.ndarray) and frame.ndim == 2:
            h, w = frame.shape
            qimg = QImage(frame.data, w, h, w, QImage.Format_Grayscale8)
            return QPixmap.fromImage(qimg.copy())

        if isinstance(frame, np.ndarray) and frame.ndim == 3 and frame.shape[2] == 3:
            # assume BGR for safety
            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            h, w, ch = rgb.shape
            qimg = QImage(rgb.data, w, h, ch * w, QImage.Format_RGB888)
            return QPixmap.fromImage(qimg.copy())

        return None

    def _update_fit_mapping(self, base_pix: QPixmap):
        self._base_pix_w = base_pix.width()
        self._base_pix_h = base_pix.height()

        W = self.width()
        H = self.height()

        scale = min(W / self._base_pix_w, H / self._base_pix_h)
        fit_w = int(self._base_pix_w * scale)
        fit_h = int(self._base_pix_h * scale)

        off_x = (W - fit_w) // 2
        off_y = (H - fit_h) // 2

        self._fit_scale = scale
        self._fit_offset = QPoint(off_x, off_y)
        self._fit_size = (fit_w, fit_h)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.fillRect(self.rect(), Qt.black)

        if self._orig_bgr is None and self._proc is None:
            painter.setPen(Qt.white)
            painter.drawText(self.rect(), Qt.AlignCenter, "Görüntü / Video yükleyin")
            return

        orig_pix = self._to_qpix(self._orig_bgr) if self._orig_bgr is not None else None
        proc_pix = self._to_qpix(self._proc) if self._proc is not None else None

        base = proc_pix or orig_pix
        if base is None:
            return

        self._update_fit_mapping(base)
        fit_w, fit_h = self._fit_size
        off = self._fit_offset

        # scale pixmaps to same fitted size
        base_scaled = base.scaled(fit_w, fit_h, Qt.IgnoreAspectRatio, Qt.SmoothTransformation)

        if not self._split_view or orig_pix is None or proc_pix is None:
            painter.drawPixmap(off.x(), off.y(), base_scaled)
        else:
            orig_scaled = orig_pix.scaled(fit_w, fit_h, Qt.IgnoreAspectRatio, Qt.SmoothTransformation)
            proc_scaled = proc_pix.scaled(fit_w, fit_h, Qt.IgnoreAspectRatio, Qt.SmoothTransformation)

            split_x = int(fit_w * self._split_ratio)
            # left = original
            painter.drawPixmap(off.x(), off.y(), orig_scaled.copy(0, 0, split_x, fit_h))
            # right = processed
            painter.drawPixmap(off.x() + split_x, off.y(), proc_scaled.copy(split_x, 0, fit_w - split_x, fit_h))

            # split line
            painter.setPen(QPen(Qt.yellow, 1))
            painter.drawLine(off.x() + split_x, off.y(), off.x() + split_x, off.y() + fit_h)

        # ROI overlay
        if self._roi_overlay_enabled and self._roi_rect_widget is not None:
            painter.setPen(QPen(Qt.green, 1))
            painter.drawRect(self._roi_rect_widget)

    # --- ROI selection events ---
    def mousePressEvent(self, event):
        if not self._roi_select_enabled:
            return
        if event.button() == Qt.LeftButton:
            self._drawing = True
            self._p1 = event.pos()
            self._p2 = event.pos()
            self._roi_rect_widget = QRect(self._p1, self._p2).normalized()
            self.update()

    def mouseMoveEvent(self, event):
        if not self._roi_select_enabled or not self._drawing:
            return
        self._p2 = event.pos()
        self._roi_rect_widget = QRect(self._p1, self._p2).normalized()
        self.update()

    def mouseReleaseEvent(self, event):
        if not self._roi_select_enabled:
            return
        if event.button() == Qt.LeftButton and self._drawing:
            self._drawing = False
            self._p2 = event.pos()
            self._roi_rect_widget = QRect(self._p1, self._p2).normalized()
            self.update()
            rect_img = self._map_widget_rect_to_image(self._roi_rect_widget)
            self.roi_changed.emit(rect_img)

    def _map_widget_rect_to_image(self, rect: QRect):
        if self._fit_size is None:
            return None

        fit_w, fit_h = self._fit_size
        off = self._fit_offset
        scale = self._fit_scale if self._fit_scale > 0 else 1.0

        # clamp to fitted image area
        x1 = max(off.x(), min(off.x() + fit_w, rect.left()))
        y1 = max(off.y(), min(off.y() + fit_h, rect.top()))
        x2 = max(off.x(), min(off.x() + fit_w, rect.right()))
        y2 = max(off.y(), min(off.y() + fit_h, rect.bottom()))

        w = max(1, x2 - x1)
        h = max(1, y2 - y1)

        ix = int((x1 - off.x()) / scale)
        iy = int((y1 - off.y()) / scale)
        iw = int(w / scale)
        ih = int(h / scale)

        # clamp
        ix = max(0, min(ix, self._base_pix_w - 1))
        iy = max(0, min(iy, self._base_pix_h - 1))
        iw = max(1, min(iw, self._base_pix_w - ix))
        ih = max(1, min(ih, self._base_pix_h - iy))

        return (ix, iy, iw, ih)
