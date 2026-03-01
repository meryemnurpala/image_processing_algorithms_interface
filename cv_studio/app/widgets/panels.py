from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLabel, QComboBox,
    QCheckBox, QSlider, QSpinBox, QDoubleSpinBox, QGroupBox
)
from PyQt5.QtCore import Qt, pyqtSignal

class MediaPanel(QWidget):
    open_image = pyqtSignal()
    open_video = pyqtSignal()
    play_pause = pyqtSignal()
    stop = pyqtSignal()
    jump_back = pyqtSignal()
    jump_fwd = pyqtSignal()
    speed_changed = pyqtSignal(float)

    export_frame = pyqtSignal()
    export_image = pyqtSignal()
    export_video = pyqtSignal()

    def __init__(self):
        super().__init__()
        root = QVBoxLayout(self)

        gb_load = QGroupBox("Import / Export")
        v = QVBoxLayout(gb_load)
        btn_img = QPushButton("Resim Aç")
        btn_vid = QPushButton("Video Aç")
        btn_save_frame = QPushButton("Kareyi Kaydet (Frame)")
        btn_save_img = QPushButton("Resmi Kaydet (Processed)")
        btn_save_vid = QPushButton("Videoyu Kaydet (Processed)")
        v.addWidget(btn_img); v.addWidget(btn_vid)
        v.addSpacing(6)
        v.addWidget(btn_save_frame)
        v.addWidget(btn_save_img)
        v.addWidget(btn_save_vid)

        btn_img.clicked.connect(self.open_image.emit)
        btn_vid.clicked.connect(self.open_video.emit)
        btn_save_frame.clicked.connect(self.export_frame.emit)
        btn_save_img.clicked.connect(self.export_image.emit)
        btn_save_vid.clicked.connect(self.export_video.emit)

        gb_play = QGroupBox("Video Kontrol")
        v2 = QVBoxLayout(gb_play)
        btn_play = QPushButton("Play / Pause (Space)")
        btn_stop = QPushButton("Stop")
        row = QHBoxLayout()
        btn_back = QPushButton("<< 5s")
        btn_fwd = QPushButton("5s >>")
        row.addWidget(btn_back); row.addWidget(btn_fwd)

        btn_play.clicked.connect(self.play_pause.emit)
        btn_stop.clicked.connect(self.stop.emit)
        btn_back.clicked.connect(self.jump_back.emit)
        btn_fwd.clicked.connect(self.jump_fwd.emit)

        speed_box = QComboBox()
        for s in ["0.25", "0.5", "1.0", "1.5", "2.0", "4.0"]:
            speed_box.addItem(s)
        speed_box.setCurrentText("1.0")
        speed_box.currentTextChanged.connect(lambda t: self.speed_changed.emit(float(t)))

        v2.addWidget(btn_play)
        v2.addWidget(btn_stop)
        v2.addLayout(row)
        v2.addWidget(QLabel("Speed"))
        v2.addWidget(speed_box)

        self.info_label = QLabel("FPS: - | Time: - | Res: -")
        self.info_label.setWordWrap(True)

        root.addWidget(gb_load)
        root.addWidget(gb_play)
        root.addWidget(QGroupBox("Bilgi"))
        root.addWidget(self.info_label)
        root.addStretch(1)

class ProcessingPanel(QWidget):
    settings_changed = pyqtSignal()
    roi_select_mode_changed = pyqtSignal(bool)
    roi_clear = pyqtSignal()
    roi_overlay_changed = pyqtSignal(bool)
    split_changed = pyqtSignal(bool, float)   # enabled, ratio
    preset_selected = pyqtSignal(str)

    def __init__(self):
        super().__init__()
        root = QVBoxLayout(self)

        # Presets
        gb_p = QGroupBox("Preset")
        vp = QVBoxLayout(gb_p)
        self.dd_preset = QComboBox()
        self.dd_preset.addItems(["(Seç)", "Soft Portrait", "Edge Strong", "Night Boost", "BW Cinematic"])
        vp.addWidget(self.dd_preset)
        self.dd_preset.currentTextChanged.connect(self._preset_emit)

        # ROI
        gb_roi = QGroupBox("ROI")
        v_roi = QVBoxLayout(gb_roi)
        self.cb_roi_select = QCheckBox("ROI seçimini aç (mouse ile)")
        self.cb_roi_apply = QCheckBox("Sadece ROI'ye uygula")
        self.cb_roi_overlay = QCheckBox("ROI çerçevesini göster")
        self.cb_roi_overlay.setChecked(True)
        btn_roi_clear = QPushButton("ROI temizle")
        v_roi.addWidget(self.cb_roi_select)
        v_roi.addWidget(self.cb_roi_apply)
        v_roi.addWidget(self.cb_roi_overlay)
        v_roi.addWidget(btn_roi_clear)

        self.cb_roi_select.toggled.connect(self.roi_select_mode_changed.emit)
        self.cb_roi_apply.toggled.connect(self.settings_changed.emit)
        self.cb_roi_overlay.toggled.connect(self.roi_overlay_changed.emit)
        btn_roi_clear.clicked.connect(self.roi_clear.emit)

        # Compare (split)
        gb_cmp = QGroupBox("Karşılaştır (Before / After)")
        v_cmp = QVBoxLayout(gb_cmp)
        self.cb_split = QCheckBox("Split view aç")
        self.sl_split = QSlider(Qt.Horizontal)
        self.sl_split.setRange(1, 99)
        self.sl_split.setValue(50)
        v_cmp.addWidget(self.cb_split)
        v_cmp.addWidget(QLabel("Split pozisyonu"))
        v_cmp.addWidget(self.sl_split)

        self.cb_split.toggled.connect(self._emit_split)
        self.sl_split.valueChanged.connect(self._emit_split)

        # Color space
        gb_color = QGroupBox("Color Space")
        v_color = QVBoxLayout(gb_color)
        self.dd_colorspace = QComboBox()
        self.dd_colorspace.addItems(["BGR", "RGB", "GRAY", "HSV", "LAB", "YCrCb"])
        self.dd_colorspace.currentTextChanged.connect(self.settings_changed.emit)
        v_color.addWidget(self.dd_colorspace)

        # Adjust
        gb_adj = QGroupBox("Adjustments")
        v_adj = QVBoxLayout(gb_adj)
        self.sl_brightness = QSlider(Qt.Horizontal); self.sl_brightness.setRange(-100, 100); self.sl_brightness.setValue(0)
        self.ds_contrast = QDoubleSpinBox(); self.ds_contrast.setRange(0.2, 3.0); self.ds_contrast.setSingleStep(0.1); self.ds_contrast.setValue(1.0)
        self.ds_gamma = QDoubleSpinBox(); self.ds_gamma.setRange(0.2, 3.0); self.ds_gamma.setSingleStep(0.1); self.ds_gamma.setValue(1.0)

        self.ds_r = QDoubleSpinBox(); self.ds_r.setRange(0.0, 2.0); self.ds_r.setSingleStep(0.1); self.ds_r.setValue(1.0)
        self.ds_g = QDoubleSpinBox(); self.ds_g.setRange(0.0, 2.0); self.ds_g.setSingleStep(0.1); self.ds_g.setValue(1.0)
        self.ds_b = QDoubleSpinBox(); self.ds_b.setRange(0.0, 2.0); self.ds_b.setSingleStep(0.1); self.ds_b.setValue(1.0)

        def row(lbl, w):
            r = QHBoxLayout()
            r.addWidget(QLabel(lbl))
            r.addWidget(w, 1)
            return r

        v_adj.addLayout(row("Brightness", self.sl_brightness))
        v_adj.addLayout(row("Contrast", self.ds_contrast))
        v_adj.addLayout(row("Gamma", self.ds_gamma))
        v_adj.addLayout(row("R gain", self.ds_r))
        v_adj.addLayout(row("G gain", self.ds_g))
        v_adj.addLayout(row("B gain", self.ds_b))

        for w in [self.sl_brightness, self.ds_contrast, self.ds_gamma, self.ds_r, self.ds_g, self.ds_b]:
            w.valueChanged.connect(self.settings_changed.emit)

        # Blur
        gb_blur = QGroupBox("Blur")
        v_blur = QVBoxLayout(gb_blur)
        self.dd_blur = QComboBox(); self.dd_blur.addItems(["None", "Gaussian", "Median", "Bilateral"])
        self.sp_blur_k = QSpinBox(); self.sp_blur_k.setRange(1, 31); self.sp_blur_k.setSingleStep(2); self.sp_blur_k.setValue(3)
        self.sp_bilat_sigma = QSpinBox(); self.sp_bilat_sigma.setRange(1, 200); self.sp_bilat_sigma.setValue(50)
        v_blur.addLayout(row("Type", self.dd_blur))
        v_blur.addLayout(row("Kernel(odd)", self.sp_blur_k))
        v_blur.addLayout(row("Bilateral sigma", self.sp_bilat_sigma))
        self.dd_blur.currentTextChanged.connect(self.settings_changed.emit)
        self.sp_blur_k.valueChanged.connect(self.settings_changed.emit)
        self.sp_bilat_sigma.valueChanged.connect(self.settings_changed.emit)

        # Sharpen + Upscale
        gb_enh = QGroupBox("Netleştir / Upscale")
        v_enh = QVBoxLayout(gb_enh)
        self.cb_sharp = QCheckBox("Netleştir (Sharpen)")
        self.ds_sharp = QDoubleSpinBox(); self.ds_sharp.setRange(0.0, 2.0); self.ds_sharp.setSingleStep(0.1); self.ds_sharp.setValue(0.7)

        self.cb_up = QCheckBox("Upscale (Full frame)")
        self.ds_up_factor = QDoubleSpinBox(); self.ds_up_factor.setRange(1.0, 4.0); self.ds_up_factor.setSingleStep(0.5); self.ds_up_factor.setValue(2.0)
        self.dd_up_interp = QComboBox(); self.dd_up_interp.addItems(["LANCZOS", "BICUBIC", "BILINEAR", "NEAREST"])

        v_enh.addWidget(self.cb_sharp)
        v_enh.addLayout(row("Sharpen amount", self.ds_sharp))
        v_enh.addSpacing(6)
        v_enh.addWidget(self.cb_up)
        v_enh.addLayout(row("Factor", self.ds_up_factor))
        v_enh.addLayout(row("Interpolation", self.dd_up_interp))

        self.cb_sharp.toggled.connect(self.settings_changed.emit)
        self.ds_sharp.valueChanged.connect(self.settings_changed.emit)
        self.cb_up.toggled.connect(self.settings_changed.emit)
        self.ds_up_factor.valueChanged.connect(self.settings_changed.emit)
        self.dd_up_interp.currentTextChanged.connect(self.settings_changed.emit)

        # Canny
        gb_canny = QGroupBox("Edges (Canny)")
        v_can = QVBoxLayout(gb_canny)
        self.cb_canny = QCheckBox("Enable Canny")
        self.sp_t1 = QSpinBox(); self.sp_t1.setRange(0, 500); self.sp_t1.setValue(80)
        self.sp_t2 = QSpinBox(); self.sp_t2.setRange(0, 500); self.sp_t2.setValue(160)
        v_can.addWidget(self.cb_canny)
        v_can.addLayout(row("T1", self.sp_t1))
        v_can.addLayout(row("T2", self.sp_t2))
        self.cb_canny.toggled.connect(self.settings_changed.emit)
        self.sp_t1.valueChanged.connect(self.settings_changed.emit)
        self.sp_t2.valueChanged.connect(self.settings_changed.emit)

        # Morph
        gb_morph = QGroupBox("Morphology")
        v_m = QVBoxLayout(gb_morph)
        self.dd_morph = QComboBox(); self.dd_morph.addItems(["None", "Erode", "Dilate", "Open", "Close"])
        self.sp_mk = QSpinBox(); self.sp_mk.setRange(1, 31); self.sp_mk.setSingleStep(2); self.sp_mk.setValue(3)
        self.sp_mi = QSpinBox(); self.sp_mi.setRange(1, 10); self.sp_mi.setValue(1)
        v_m.addLayout(row("Type", self.dd_morph))
        v_m.addLayout(row("Kernel(odd)", self.sp_mk))
        v_m.addLayout(row("Iterations", self.sp_mi))
        self.dd_morph.currentTextChanged.connect(self.settings_changed.emit)
        self.sp_mk.valueChanged.connect(self.settings_changed.emit)
        self.sp_mi.valueChanged.connect(self.settings_changed.emit)

        # Transform
        gb_tf = QGroupBox("Transform")
        v_t = QVBoxLayout(gb_tf)
        self.dd_rot = QComboBox(); self.dd_rot.addItems(["None", "90CW", "90CCW", "180"])
        self.dd_flip = QComboBox(); self.dd_flip.addItems(["None", "H", "V", "HV"])
        v_t.addLayout(row("Rotate", self.dd_rot))
        v_t.addLayout(row("Flip", self.dd_flip))
        self.dd_rot.currentTextChanged.connect(self.settings_changed.emit)
        self.dd_flip.currentTextChanged.connect(self.settings_changed.emit)

        # Reset
        btn_reset = QPushButton("Reset settings")
        btn_reset.clicked.connect(self.reset_defaults)

        root.addWidget(gb_p)
        root.addWidget(gb_roi)
        root.addWidget(gb_cmp)
        root.addWidget(gb_color)
        root.addWidget(gb_adj)
        root.addWidget(gb_blur)
        root.addWidget(gb_enh)
        root.addWidget(gb_canny)
        root.addWidget(gb_morph)
        root.addWidget(gb_tf)
        root.addWidget(btn_reset)
        root.addStretch(1)

    def _emit_split(self):
        enabled = self.cb_split.isChecked()
        ratio = self.sl_split.value() / 100.0
        self.split_changed.emit(enabled, ratio)

    def _preset_emit(self, name: str):
        if name and name != "(Seç)":
            self.preset_selected.emit(name)

    def reset_defaults(self):
        self.dd_colorspace.setCurrentText("BGR")
        self.sl_brightness.setValue(0)
        self.ds_contrast.setValue(1.0)
        self.ds_gamma.setValue(1.0)
        self.ds_r.setValue(1.0); self.ds_g.setValue(1.0); self.ds_b.setValue(1.0)

        self.dd_blur.setCurrentText("None")
        self.sp_blur_k.setValue(3)
        self.sp_bilat_sigma.setValue(50)

        self.cb_sharp.setChecked(False)
        self.ds_sharp.setValue(0.7)
        self.cb_up.setChecked(False)
        self.ds_up_factor.setValue(2.0)
        self.dd_up_interp.setCurrentText("LANCZOS")

        self.cb_canny.setChecked(False)
        self.sp_t1.setValue(80); self.sp_t2.setValue(160)

        self.dd_morph.setCurrentText("None")
        self.sp_mk.setValue(3); self.sp_mi.setValue(1)

        self.dd_rot.setCurrentText("None")
        self.dd_flip.setCurrentText("None")

        self.cb_roi_apply.setChecked(False)

        self.settings_changed.emit()
