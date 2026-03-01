import numpy as np
import cv2
from core.logger import get_logger
from core.settings import Settings
from core.operations.color import (
    apply_brightness_contrast, apply_gamma, apply_rgb_gains, convert_colorspace
)
from core.operations.basic import (
    apply_blur, apply_canny, apply_morphology,
    apply_rotate_flip_keep_size, apply_rotate_flip_fullframe
)
from core.operations.roi import apply_to_roi
from core.operations.enhance import unsharp_mask, upscale

log = get_logger()

class Pipeline:
    def __init__(self):
        pass

    def _process_ops(self, bgr, s: Settings, roi_mode: bool):
        out = bgr

        # Transform
        if roi_mode:
            out = apply_rotate_flip_keep_size(out, s.rotate_code, s.flip_code)
        else:
            out = apply_rotate_flip_fullframe(out, s.rotate_code, s.flip_code)

        # Channel gains + basic adjust
        out = apply_rgb_gains(out, s.b_gain, s.g_gain, s.r_gain)
        out = apply_brightness_contrast(out, s.brightness, s.contrast)
        out = apply_gamma(out, s.gamma)

        # Blur
        out = apply_blur(out, s.blur_type, s.blur_ksize, s.bilateral_sigma)

        # Morph
        out = apply_morphology(out, s.morph_type, s.morph_ksize, s.morph_iter)

        # Sharpen
        if s.sharpen_enabled:
            out = unsharp_mask(out, amount=s.sharpen_amount, radius=3)

        # Edges (if enabled)
        if s.canny_enabled:
            out = apply_canny(out, s.canny_t1, s.canny_t2)

        return out

    def apply(self, frame_bgr, s: Settings):
        if frame_bgr is None:
            return None

        try:
            # ROI only apply
            if s.roi_apply_only and s.roi_rect is not None:
                out_bgr = apply_to_roi(frame_bgr, s.roi_rect, lambda roi: self._process_ops(roi, s, roi_mode=True))

                # ROI-only modda upscale devre dışı
                if s.upscale_enabled:
                    log.info("[PIPELINE] Upscale skipped because ROI-only apply is enabled.")
            else:
                out_bgr = self._process_ops(frame_bgr, s, roi_mode=False)

                # Upscale full frame
                if s.upscale_enabled:
                    out_bgr = upscale(out_bgr, s.upscale_factor, s.upscale_interp)

            # Display colorspace conversion (for viewer)
            display = convert_colorspace(out_bgr, s.colorspace)

            # Ensure numpy output
            if isinstance(display, np.ndarray):
                return display
            return out_bgr

        except Exception as e:
            log.exception(f"[PIPELINE] apply failed: {e}")
            return frame_bgr

    def preview(self, frame_bgr, s: Settings):
        """Fast, lightweight preview pipeline used for responsive playback.
        Applies only cheap, per-pixel ops (rotate/flip, channel gains, brightness/contrast, gamma)
        and colorspace conversion. Avoids expensive ops like upscale, unsharp, heavy blur, etc.
        """
        if frame_bgr is None:
            return None
        try:
            def _preview_ops(img, roi_mode: bool):
                if roi_mode:
                    img2 = apply_rotate_flip_keep_size(img, s.rotate_code, s.flip_code)
                else:
                    img2 = apply_rotate_flip_fullframe(img, s.rotate_code, s.flip_code)
                img2 = apply_rgb_gains(img2, s.b_gain, s.g_gain, s.r_gain)
                img2 = apply_brightness_contrast(img2, s.brightness, s.contrast)
                img2 = apply_gamma(img2, s.gamma)

                # cheap blur preview (small kernel)
                try:
                    if (s.blur_type or "").lower() != "none":
                        k = max(1, min(5, int(s.blur_ksize)))
                        if k % 2 == 0:
                            k += 1
                        img2 = apply_blur(img2, s.blur_type, k, s.bilateral_sigma)
                except Exception:
                    pass

                # cheap canny preview
                if getattr(s, 'canny_enabled', False):
                    try:
                        img2 = apply_canny(img2, s.canny_t1, s.canny_t2)
                    except Exception:
                        pass

                return img2

            # ROI-only mode: apply preview ops inside ROI
            if getattr(s, 'roi_apply_only', False) and getattr(s, 'roi_rect', None) is not None:
                out = apply_to_roi(frame_bgr, s.roi_rect, lambda roi: _preview_ops(roi, True))
            else:
                out = _preview_ops(frame_bgr, False)

            display = convert_colorspace(out, s.colorspace)
            if isinstance(display, np.ndarray):
                return display
            return out
        except Exception as e:
            log.exception(f"[PIPELINE] preview failed: {e}")
            return frame_bgr
