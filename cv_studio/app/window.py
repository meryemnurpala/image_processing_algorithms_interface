import os
import cv2
import numpy as np

from PyQt5.QtWidgets import (
    QMainWindow, QDockWidget, QFileDialog, QAction, QMessageBox,
    QProgressDialog, QScrollArea
)
from PyQt5.QtCore import Qt

from core.logger import get_logger
from core.media_source import MediaSource
from core.settings import Settings
from core.pipeline import Pipeline
from core.video_controller import VideoController
from core.utils import format_time, clamp_odd
from core.utils import read_image_unicode_safe

from app.widgets.video_view import VideoView
from app.widgets.timeline import TimelineWidget
from app.widgets.panels import MediaPanel, ProcessingPanel
from app.widgets.histogram_view import HistogramView

log = get_logger()

DARK_QSS = """
QMainWindow { background: #000000; }
QWidget { background: #121212; color: #eaeaea; font-size: 12px; }
QDockWidget { background: #121212; color: #eaeaea; font-weight: 600; }
QDockWidget::title { background: #1f1f1f; padding: 6px; border: 1px solid #2a2a2a; }
QGroupBox { background: transparent; border: 1px solid #2a2a2a; margin-top: 8px; padding: 8px; border-radius: 6px; }
QGroupBox::title { subcontrol-origin: margin; left: 10px; padding: 0 4px; color: #cfcfcf; }
QLabel { color: #e6e6e6; }
QPushButton { background: #232323; border: 1px solid #2f2f2f; padding: 8px; border-radius: 6px; color: #eaeaea; }
QPushButton:hover { background: #2c2c2c; }
QPushButton:pressed { background: #1b1b1b; }
QComboBox, QSpinBox, QDoubleSpinBox, QLineEdit { background: #1d1d1d; border: 1px solid #2f2f2f; padding: 4px; border-radius: 4px; color: #eaeaea; }
QSlider::groove:horizontal { height: 6px; background: #2a2a2a; border-radius: 3px; }
QSlider::handle:horizontal { width: 14px; background: #d6b25e; border-radius: 7px; margin: -4px 0; }
QStatusBar { background: #1a1a1a; color: #dddddd; }
QComboBox QAbstractItemView { background: #1d1d1d; color: #eaeaea; selection-background-color: #2a2a2a; }
QMenuBar { background: #121212; color: #eaeaea; }
QMenuBar::item:selected { background: #1f1f1f; }
QMenu { background: #1d1d1d; color: #eaeaea; border: 1px solid #2a2a2a; }
QMenu::item:selected { background: #2a2a2a; color: #ffffff; }
QScrollArea { background: #121212; }
QScrollBar:vertical { background: #141414; width: 12px; }
QScrollBar::handle:vertical { background: #2a2a2a; min-height: 20px; border-radius: 6px; }
"""

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Computer Vision Studio (PyQt5 + OpenCV)")
        self.setGeometry(80, 60, 1500, 900)

        self.settings = Settings()
        self.media = MediaSource()
        self.pipeline = Pipeline()
        self.controller = VideoController(self.media, self.settings, self.pipeline)

        self.view = VideoView()
        self.timeline = TimelineWidget()
        self.hist_view = HistogramView()

        self.media_panel = MediaPanel()
        self.proc_panel = ProcessingPanel()

        self._last_orig = None
        self._last_proc_display = None

        self._build_ui()
        self._connect_signals()
        self._build_menu_toolbar()

        self.setStyleSheet(DARK_QSS)
        self.statusBar().showMessage("Hazır")
        log.info("[UI] MainWindow initialized.")

    def _build_ui(self):
        self.setCentralWidget(self.view)

        dock_left = QDockWidget("Medya", self)
        dock_left.setWidget(self.media_panel)
        dock_left.setAllowedAreas(Qt.LeftDockWidgetArea)
        self.addDockWidget(Qt.LeftDockWidgetArea, dock_left)

        dock_right = QDockWidget("İşlemler", self)
        # wrap processing panel in a scroll area so users can scroll when content is too tall
        scroll_right = QScrollArea()
        scroll_right.setWidgetResizable(True)
        scroll_right.setWidget(self.proc_panel)
        dock_right.setWidget(scroll_right)
        dock_right.setAllowedAreas(Qt.RightDockWidgetArea)
        self.addDockWidget(Qt.RightDockWidgetArea, dock_right)

        dock_bottom = QDockWidget("Timeline", self)
        dock_bottom.setWidget(self.timeline)
        dock_bottom.setAllowedAreas(Qt.BottomDockWidgetArea)
        self.addDockWidget(Qt.BottomDockWidgetArea, dock_bottom)

        dock_hist = QDockWidget("Histogram", self)
        dock_hist.setWidget(self.hist_view)
        dock_hist.setAllowedAreas(Qt.BottomDockWidgetArea | Qt.RightDockWidgetArea | Qt.LeftDockWidgetArea)
        self.addDockWidget(Qt.BottomDockWidgetArea, dock_hist)

    def _build_menu_toolbar(self):
        # Menu
        m_file = self.menuBar().addMenu("&File")
        act_img = QAction("Open Image", self)
        act_vid = QAction("Open Video", self)
        act_save_frame = QAction("Save Frame", self)
        act_save_img = QAction("Save Image (Processed)", self)
        act_save_vid = QAction("Save Video (Processed)", self)
        act_exit = QAction("Exit", self)

        act_img.triggered.connect(self.on_open_image)
        act_vid.triggered.connect(self.on_open_video)
        act_save_frame.triggered.connect(self.on_export_frame)
        act_save_img.triggered.connect(self.on_export_image)
        act_save_vid.triggered.connect(self.on_export_video)
        act_exit.triggered.connect(self.close)

        m_file.addAction(act_img)
        m_file.addAction(act_vid)
        m_file.addSeparator()
        m_file.addAction(act_save_frame)
        m_file.addAction(act_save_img)
        m_file.addAction(act_save_vid)
        m_file.addSeparator()
        m_file.addAction(act_exit)

        # Toolbar
        tb = self.addToolBar("Main")
        tb.setMovable(False)
        tb.addAction(act_img)
        tb.addAction(act_vid)
        tb.addSeparator()
        tb.addAction(act_save_frame)
        tb.addAction(act_save_img)
        tb.addAction(act_save_vid)

    def _connect_signals(self):
        # Media panel
        self.media_panel.open_image.connect(self.on_open_image)
        self.media_panel.open_video.connect(self.on_open_video)
        self.media_panel.play_pause.connect(self.on_play_pause)
        self.media_panel.stop.connect(self.on_stop)
        self.media_panel.jump_back.connect(lambda: self.controller.jump_seconds(-5.0))
        self.media_panel.jump_fwd.connect(lambda: self.controller.jump_seconds(+5.0))
        self.media_panel.speed_changed.connect(self.on_speed_changed)

        self.media_panel.export_frame.connect(self.on_export_frame)
        self.media_panel.export_image.connect(self.on_export_image)
        self.media_panel.export_video.connect(self.on_export_video)

        # Processing panel
        self.proc_panel.settings_changed.connect(self.on_settings_changed)
        self.proc_panel.roi_select_mode_changed.connect(self.view.set_roi_select_enabled)
        self.proc_panel.roi_clear.connect(self.view.clear_roi)
        self.proc_panel.roi_overlay_changed.connect(self.view.set_roi_overlay_enabled)
        self.proc_panel.split_changed.connect(self.on_split_changed)
        self.proc_panel.preset_selected.connect(self.apply_preset)

        # Viewer ROI
        self.view.roi_changed.connect(self.on_roi_changed)

        # Timeline
        self.timeline.seek_requested.connect(self.on_seek_ratio)

        # Controller outputs
        self.controller.frame_pair_ready.connect(self.on_frame_pair_ready)
        self.controller.info_updated.connect(self.on_info_updated)

    # ---------- Key events ----------
    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Space:
            self.on_play_pause()
        elif event.key() == Qt.Key_Left:
            self.controller.jump_seconds(-1.0)
        elif event.key() == Qt.Key_Right:
            self.controller.jump_seconds(+1.0)
        else:
            super().keyPressEvent(event)

    # ---------- IO ----------
    def on_open_image(self):
        try:
            path, _ = QFileDialog.getOpenFileName(self, "Resim seç", "", "Images (*.png *.jpg *.jpeg *.bmp)")
            if not path:
                return

            self.controller.pause()
            ok = self.media.open_image(path)
            if not ok:
                self._err("Resim açılamadı. logs/app.log kontrol et.")
                return

            orig = self.media.read_frame()
            proc = self.pipeline.apply(orig, self.settings)

            self._last_orig = orig
            self._last_proc_display = proc
            self.view.set_frames(orig, self._display_to_bgr(proc))
            self.hist_view.set_frame(self._display_to_bgr(proc))

            self.timeline.set_ratio(0.0)
            self.timeline.set_time_text("00:00 / 00:00")
            self.statusBar().showMessage(f"Resim yüklendi: {os.path.basename(path)}")
            log.info(f"[UI] Image loaded: {path}")

        except Exception as e:
            log.exception(f"[UI] on_open_image failed: {e}")
            self._err("Resim açarken hata oluştu. logs/app.log'a bak.")

    def on_open_video(self):
        try:
            path, _ = QFileDialog.getOpenFileName(self, "Video seç", "", "Videos (*.mp4 *.avi *.mkv *.mov *.webm)")
            if not path:
                return

            self.controller.pause()
            ok = self.media.open_video(path)
            if not ok:
                self._err("Video açılamadı (codec/path). logs/app.log'a bak.")
                return

            # render first frame
            frame = self.media.read_frame()
            if frame is None:
                self._err("Video ilk frame okunamadı.")
                return

            # ensure controller snapshot/version matches current settings
            try:
                self.controller.update_settings(self.settings)
            except Exception:
                pass
            self.controller.set_speed(self.settings.speed)
            proc0 = self.pipeline.apply(frame, self.settings)
            ver = getattr(self.controller, '_settings_version', 0)
            self.controller.frame_pair_ready.emit(frame, proc0, ver)  # immediate show with version
            self.statusBar().showMessage(f"Video yüklendi: {os.path.basename(path)}")
            log.info(f"[UI] Video loaded: {path}")

        except Exception as e:
            log.exception(f"[UI] on_open_video failed: {e}")
            self._err("Video açarken hata oluştu. logs/app.log'a bak.")

    # ---------- Playback ----------
    def on_play_pause(self):
        if self.media.mode != "video":
            self.statusBar().showMessage("Video yok. Önce video aç.")
            return
        if self.controller.is_playing():
            self.controller.pause()
            self.statusBar().showMessage("Pause")
        else:
            self.controller.play()
            self.statusBar().showMessage("Play")

    def on_stop(self):
        self.controller.stop()
        self.statusBar().showMessage("Stop")

    def on_speed_changed(self, speed: float):
        self.settings.speed = float(speed)
        self.controller.set_speed(speed)
        self.statusBar().showMessage(f"Speed: {speed}x")

    def on_seek_ratio(self, ratio: float):
        if self.media.mode != "video":
            return
        self.controller.seek_ratio(ratio)

    # ---------- Processing ----------
    def on_roi_changed(self, rect):
        self.settings.roi_rect = rect
        log.info(f"[ROI] rect={rect}")
        if self.media.mode == "image":
            self._rerender_image()
        elif self.media.mode == "video":
            # update controller snapshot and immediately show a preview of last frame
            try:
                self.controller.update_settings(self.settings)
            except Exception:
                pass
            try:
                if self._last_orig is not None:
                    preview = self.pipeline.preview(self._last_orig, self.settings)
                    self._last_proc_display = preview
                    self.view.set_frames(self._last_orig, self._display_to_bgr(preview))
                    self.hist_view.set_frame(self._display_to_bgr(preview))
            except Exception as e:
                log.exception(f"[ROI] preview update failed: {e}")

    def on_split_changed(self, enabled: bool, ratio: float):
        self.settings.split_view = enabled
        self.settings.split_ratio = ratio
        self.view.set_split_view(enabled)
        self.view.set_split_ratio(ratio)

    def on_settings_changed(self):
        s = self.settings

        s.roi_apply_only = self.proc_panel.cb_roi_apply.isChecked()
        s.colorspace = self.proc_panel.dd_colorspace.currentText()

        s.brightness = int(self.proc_panel.sl_brightness.value())
        s.contrast = float(self.proc_panel.ds_contrast.value())
        s.gamma = float(self.proc_panel.ds_gamma.value())

        s.r_gain = float(self.proc_panel.ds_r.value())
        s.g_gain = float(self.proc_panel.ds_g.value())
        s.b_gain = float(self.proc_panel.ds_b.value())

        s.blur_type = self.proc_panel.dd_blur.currentText()
        s.blur_ksize = clamp_odd(int(self.proc_panel.sp_blur_k.value()))
        s.bilateral_sigma = int(self.proc_panel.sp_bilat_sigma.value())

        s.sharpen_enabled = self.proc_panel.cb_sharp.isChecked()
        s.sharpen_amount = float(self.proc_panel.ds_sharp.value())

        s.upscale_enabled = self.proc_panel.cb_up.isChecked()
        s.upscale_factor = float(self.proc_panel.ds_up_factor.value())
        s.upscale_interp = self.proc_panel.dd_up_interp.currentText()

        s.canny_enabled = self.proc_panel.cb_canny.isChecked()
        s.canny_t1 = int(self.proc_panel.sp_t1.value())
        s.canny_t2 = int(self.proc_panel.sp_t2.value())

        s.morph_type = self.proc_panel.dd_morph.currentText()
        s.morph_ksize = clamp_odd(int(self.proc_panel.sp_mk.value()))
        s.morph_iter = int(self.proc_panel.sp_mi.value())

        s.rotate_code = self.proc_panel.dd_rot.currentText()
        s.flip_code = self.proc_panel.dd_flip.currentText()

        log.debug(f"[SET] {s}")

        if self.media.mode == "image":
            self._rerender_image()
        elif self.media.mode == "video":
            # If video is paused or stopped and user changes settings, reapply
            # the pipeline to the last shown frame so adjustments appear immediately.
            try:
                if self._last_orig is not None:
                    proc = self.pipeline.apply(self._last_orig, self.settings)
                    self._last_proc_display = proc
                    proc_bgr = self._display_to_bgr(proc)
                    self.view.set_frames(self._last_orig, proc_bgr)
                    self.hist_view.set_frame(proc_bgr)
            except Exception as e:
                log.exception(f"[UI] reapply on settings_changed failed: {e}")
        # Inform controller about the updated settings so background worker uses new snapshot
        try:
            self.controller.update_settings(self.settings)
        except Exception:
            pass

    def apply_preset(self, name: str):
        # quick presets that look professional
        if name == "Soft Portrait":
            self.proc_panel.dd_blur.setCurrentText("Gaussian")
            self.proc_panel.sp_blur_k.setValue(5)
            self.proc_panel.cb_sharp.setChecked(True)
            self.proc_panel.ds_sharp.setValue(0.5)
            self.proc_panel.ds_contrast.setValue(1.1)
            self.proc_panel.sl_brightness.setValue(5)
        elif name == "Edge Strong":
            self.proc_panel.cb_canny.setChecked(True)
            self.proc_panel.sp_t1.setValue(60)
            self.proc_panel.sp_t2.setValue(180)
            self.proc_panel.dd_colorspace.setCurrentText("BGR")
        elif name == "Night Boost":
            self.proc_panel.sl_brightness.setValue(25)
            self.proc_panel.ds_gamma.setValue(0.8)
            self.proc_panel.ds_contrast.setValue(1.2)
            self.proc_panel.cb_sharp.setChecked(True)
            self.proc_panel.ds_sharp.setValue(0.8)
        elif name == "BW Cinematic":
            self.proc_panel.dd_colorspace.setCurrentText("GRAY")
            self.proc_panel.ds_contrast.setValue(1.4)
            self.proc_panel.ds_gamma.setValue(1.1)
        self.on_settings_changed()

    def _rerender_image(self):
        try:
            orig = self.media.read_frame()
            proc = self.pipeline.apply(orig, self.settings)
            self._last_orig = orig
            self._last_proc_display = proc

            proc_bgr = self._display_to_bgr(proc)
            self.view.set_frames(orig, proc_bgr)
            self.hist_view.set_frame(proc_bgr)
        except Exception as e:
            log.exception(f"[UI] rerender image failed: {e}")

    # ---------- Controller output ----------
    def on_frame_pair_ready(self, orig_bgr, processed_display, version=None):
        self._last_orig = orig_bgr
        self._last_proc_display = processed_display

        proc_bgr = self._display_to_bgr(processed_display)
        self.view.set_frames(orig_bgr, proc_bgr)
        self.hist_view.set_frame(proc_bgr)

    def on_info_updated(self, info: dict):
        try:
            if info.get("mode") != "video" or info.get("frame_count", 0) <= 0:
                self.media_panel.info_label.setText("FPS: - | Time: - | Res: -")
                return

            t = info["time"]
            d = info["duration"]
            ratio = (t / d) if d > 0 else 0.0
            self.timeline.set_ratio(ratio)

            tt = f"{format_time(t)} / {format_time(d)}"
            self.timeline.set_time_text(tt)

            fps_live = info.get("fps_live", 0.0)
            fps_src = info.get("fps_src", 0.0)
            w, h = info.get("res", (0, 0))
            txt = f"FPS(live): {fps_live:.1f} | FPS(src): {fps_src:.1f} | Time: {format_time(t)} | Res: {w}x{h}"
            self.media_panel.info_label.setText(txt)
        except Exception as e:
            log.exception(f"[UI] on_info_updated failed: {e}")

    # ---------- Export ----------
    def on_export_frame(self):
        # saves current processed frame (works for image + video)
        if self._last_proc_display is None:
            self._err("Kaydedilecek frame yok.")
            return

        save_path, _ = QFileDialog.getSaveFileName(self, "Kareyi Kaydet", "", "PNG (*.png);;JPG (*.jpg)")
        if not save_path:
            return

        frame_bgr = self._display_to_bgr(self._last_proc_display)
        ok = cv2.imwrite(save_path, frame_bgr)
        if ok:
            self.statusBar().showMessage(f"Kare kaydedildi: {save_path}")
            log.info(f"[EXPORT] frame saved={save_path}")
        else:
            self._err("Kaydetme başarısız.")

    def on_export_image(self):
        if self.media.mode != "image" or self._last_proc_display is None:
            self._err("Önce resim aç.")
            return

        save_path, _ = QFileDialog.getSaveFileName(self, "Resmi Kaydet", "", "PNG (*.png);;JPG (*.jpg)")
        if not save_path:
            return

        frame_bgr = self._display_to_bgr(self._last_proc_display)
        ok = cv2.imwrite(save_path, frame_bgr)
        if ok:
            self.statusBar().showMessage(f"Resim kaydedildi: {save_path}")
            log.info(f"[EXPORT] image saved={save_path}")
        else:
            self._err("Kaydetme başarısız.")

    def on_export_video(self):
        if self.media.mode != "video" or self.media.cap is None:
            self._err("Önce video aç.")
            return

        save_path, _ = QFileDialog.getSaveFileName(self, "Videoyu Kaydet", "", "MP4 (*.mp4);;AVI (*.avi)")
        if not save_path:
            return

        # Export processed video (sync with progress dialog)
        try:
            self.controller.pause()
            cap_path = self.media.path
            cap = cv2.VideoCapture(cap_path)
            if not cap.isOpened():
                self._err("Video tekrar açılamadı.")
                return

            fps = self.media.fps if self.media.fps > 0 else 25.0
            frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)

            # first frame to get size AFTER pipeline
            ok, fr = cap.read()
            if not ok or fr is None:
                self._err("Video okunamadı.")
                cap.release()
                return

            proc0 = self.pipeline.apply(fr, self.settings)
            proc0_bgr = self._display_to_bgr(proc0)
            H, W = proc0_bgr.shape[:2]

            # writer
            if save_path.lower().endswith(".mp4"):
                fourcc = cv2.VideoWriter_fourcc(*"mp4v")
            else:
                fourcc = cv2.VideoWriter_fourcc(*"XVID")

            writer = cv2.VideoWriter(save_path, fourcc, fps, (W, H))

            dlg = QProgressDialog("Video export ediliyor...", "İptal", 0, max(1, frame_count), self)
            dlg.setWindowModality(Qt.WindowModal)
            dlg.show()

            # write first
            writer.write(proc0_bgr)
            i = 1

            while True:
                if dlg.wasCanceled():
                    log.info("[EXPORT] video export canceled by user.")
                    break
                ok, fr = cap.read()
                if not ok or fr is None:
                    break
                proc = self.pipeline.apply(fr, self.settings)
                proc_bgr = self._display_to_bgr(proc)

                # ensure writer size matches
                if proc_bgr.shape[:2] != (H, W):
                    proc_bgr = cv2.resize(proc_bgr, (W, H), interpolation=cv2.INTER_AREA)

                writer.write(proc_bgr)

                if i % 3 == 0:
                    dlg.setValue(i)
                i += 1

            dlg.setValue(frame_count)
            cap.release()
            writer.release()

            self.statusBar().showMessage(f"Video kaydedildi: {save_path}")
            log.info(f"[EXPORT] video saved={save_path}")

        except Exception as e:
            log.exception(f"[EXPORT] video failed: {e}")
            self._err("Video export hatası. logs/app.log'a bak.")

    # ---------- Helpers ----------
    def _display_to_bgr(self, arr):
        """
        Pipeline display output might be:
        - GRAY (H,W)
        - RGB/HSV/LAB/YCrCb (H,W,3)
        We store/export as BGR
        """
        if arr is None:
            return None
        if arr.ndim == 2:
            return cv2.cvtColor(arr, cv2.COLOR_GRAY2BGR)

        cs = (self.settings.colorspace or "BGR").upper()
        if cs == "RGB":
            return cv2.cvtColor(arr, cv2.COLOR_RGB2BGR)
        if cs == "HSV":
            return cv2.cvtColor(arr, cv2.COLOR_HSV2BGR)
        if cs == "LAB":
            return cv2.cvtColor(arr, cv2.COLOR_LAB2BGR)
        if cs == "YCRCB":
            return cv2.cvtColor(arr, cv2.COLOR_YCrCb2BGR)
        return arr  # assume BGR

    def _err(self, msg: str):
        QMessageBox.critical(self, "Hata", msg)
