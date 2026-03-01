from PyQt5.QtWidgets import QWidget, QHBoxLayout, QLabel, QSlider
from PyQt5.QtCore import Qt, pyqtSignal

class TimelineWidget(QWidget):
    seek_requested = pyqtSignal(float)  # ratio 0..1

    def __init__(self):
        super().__init__()
        self.slider = QSlider(Qt.Horizontal)
        self.slider.setRange(0, 1000)
        self.slider.setValue(0)

        self.lbl = QLabel("00:00 / 00:00")
        self.lbl.setMinimumWidth(120)

        layout = QHBoxLayout(self)
        layout.addWidget(self.slider, 1)
        layout.addWidget(self.lbl, 0)

        self._block = False
        self.slider.sliderPressed.connect(self._on_press)
        self.slider.sliderReleased.connect(self._on_release)
        self.slider.valueChanged.connect(self._on_change)

    def _on_press(self):
        self._block = True

    def _on_release(self):
        self._block = False
        self._emit_seek()

    def _on_change(self, _):
        if self._block:
            return

    def _emit_seek(self):
        ratio = self.slider.value() / 1000.0
        self.seek_requested.emit(ratio)

    def set_ratio(self, ratio: float):
        if self._block:
            return
        v = int(max(0.0, min(1.0, ratio)) * 1000)
        self.slider.setValue(v)

    def set_time_text(self, text: str):
        self.lbl.setText(text)
