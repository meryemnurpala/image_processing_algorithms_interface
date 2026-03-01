import numpy as np
import cv2
from PyQt5.QtWidgets import QWidget
from PyQt5.QtGui import QPainter, QPen
from PyQt5.QtCore import Qt

class HistogramView(QWidget):
    def __init__(self):
        super().__init__()
        self.setMinimumHeight(180)
        self._frame = None  # BGR or GRAY

    def set_frame(self, frame):
        self._frame = frame
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.fillRect(self.rect(), Qt.black)

        if self._frame is None:
            painter.setPen(Qt.white)
            painter.drawText(self.rect(), Qt.AlignCenter, "Histogram")
            return

        W = self.width()
        H = self.height()

        frame = self._frame
        if frame.ndim == 3:
            b, g, r = cv2.split(frame)
            chans = [b, g, r]
            pens = [QPen(Qt.blue, 1), QPen(Qt.green, 1), QPen(Qt.red, 1)]
        else:
            chans = [frame]
            pens = [QPen(Qt.white, 1)]

        for ch, pen in zip(chans, pens):
            hist, _ = np.histogram(ch.flatten(), 256, [0, 256])
            hist = hist.astype(np.float32)
            if hist.max() > 0:
                hist = hist / hist.max()

            painter.setPen(pen)
            prev_x, prev_y = 0, H
            for i in range(256):
                x = int(i * (W / 256))
                y = int(H - hist[i] * (H - 10))
                painter.drawLine(prev_x, prev_y, x, y)
                prev_x, prev_y = x, y
