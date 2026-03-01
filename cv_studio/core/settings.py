from dataclasses import dataclass
from typing import Optional, Tuple

@dataclass
class Settings:
    # Playback
    speed: float = 1.0

    # ROI
    roi_apply_only: bool = False               # "Sadece ROI'ye uygula"
    roi_rect: Optional[Tuple[int, int, int, int]] = None

    # Display overlay
    roi_overlay_enabled: bool = True           # "ROI çerçevesini göster"

    # Comparison
    split_view: bool = False                   # Before/After split
    split_ratio: float = 0.5                   # 0..1

    # Color space (display)
    colorspace: str = "BGR"                    # BGR/RGB/GRAY/HSV/LAB/YCrCb

    # Basic adjustments
    brightness: int = 0                        # -100..100
    contrast: float = 1.0                      # 0.2..3.0
    gamma: float = 1.0                         # 0.2..3.0

    # RGB gains (BGR channel multipliers)
    r_gain: float = 1.0
    g_gain: float = 1.0
    b_gain: float = 1.0

    # Blur
    blur_type: str = "None"                    # None/Gaussian/Median/Bilateral
    blur_ksize: int = 3                        # odd
    bilateral_sigma: int = 50

    # Edges
    canny_enabled: bool = False
    canny_t1: int = 80
    canny_t2: int = 160

    # Morphology
    morph_type: str = "None"                   # None/Erode/Dilate/Open/Close
    morph_ksize: int = 3
    morph_iter: int = 1

    # Transform (ROI’de uygulanacak)
    rotate_code: str = "None"                  # None/90CW/90CCW/180
    flip_code: str = "None"                    # None/H/V/HV

    # Enhance
    sharpen_enabled: bool = False
    sharpen_amount: float = 0.7                # 0..2

    # Upscale (FULL FRAME ONLY – ROI apply_only açıkken otomatik devre dışı)
    upscale_enabled: bool = False
    upscale_factor: float = 2.0                # 1.0, 1.5, 2.0, 3.0
    upscale_interp: str = "LANCZOS"            # NEAREST/BILINEAR/BICUBIC/LANCZOS
