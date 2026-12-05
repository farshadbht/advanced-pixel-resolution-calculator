"""
Advanced Pixel Resolution Calculator
A lightweight, offline Windows desktop utility.

Version 0.3.0 adds the first Image Editor stage: image loading, preview,
and basic file/image information. Image editing is intentionally not part
of this stage; the source image is never modified or overwritten.
"""

from __future__ import annotations

import math
import os
import tkinter as tk
from fractions import Fraction
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

try:
    from PIL import Image, ImageChops, ImageDraw, ImageOps, ImageTk, UnidentifiedImageError

    PIL_AVAILABLE = True
except ImportError:  # Keep the original calculator usable without Pillow.
    Image = ImageChops = ImageDraw = ImageOps = ImageTk = None  # type: ignore[assignment]
    UnidentifiedImageError = OSError  # type: ignore[assignment,misc]
    PIL_AVAILABLE = False

try:
    from tkinterdnd2 import DND_FILES, TkinterDnD

    DND_AVAILABLE = True
except ImportError:  # Browse remains available when the optional DnD module is absent.
    DND_FILES = None
    TkinterDnD = None  # type: ignore[assignment]
    DND_AVAILABLE = False


APP_TITLE = "Advanced Pixel Resolution Calculator"
APP_VERSION = "0.5.0"

ASPECT_RATIOS = {
    "1:1": [(1024, 1024), (1080, 1080), (1440, 1440), (2048, 2048)],
    "4:3": [(800, 600), (1024, 768), (1600, 1200), (2048, 1536)],
    "3:2": [(900, 600), (1200, 800), (1800, 1200), (3000, 2000)],
    "5:4": [(1280, 1024), (1600, 1280), (2560, 2048)],
    "16:10": [(1280, 800), (1440, 900), (1920, 1200), (2560, 1600)],
    "16:9": [(1280, 720), (1600, 900), (1920, 1080), (2560, 1440), (3840, 2160)],
    "21:9": [(1680, 720), (2560, 1080), (3440, 1440), (5120, 2160)],
    "9:16": [(720, 1280), (1080, 1920), (1440, 2560)],
    "2:3": [(600, 900), (800, 1200), (1200, 1800)],
    "3:4": [(600, 800), (768, 1024), (1200, 1600)],
}
RATIO_CHOICES = list(ASPECT_RATIOS) + ["Custom"]
DIVISIBILITY_CHOICES = ["8", "16", "32", "64"]
IMAGE_DIVISIBILITY_CHOICES = ["None", "8", "16", "32", "64"]
IMAGE_FIT_MODES = ["Crop to fit", "Fit inside", "Stretch"]
IMAGE_OUTPUT_FILE_TYPES = (("PNG image", "*.png"), ("JPEG image", "*.jpg *.jpeg"))
MAX_OUTPUT_PIXELS = 100_000_000
IMAGE_FILE_TYPES = (
    ("Image files", "*.png *.jpg *.jpeg *.webp *.bmp *.tif *.tiff *.gif"),
    ("PNG images", "*.png"),
    ("JPEG images", "*.jpg *.jpeg"),
    ("WebP images", "*.webp"),
    ("Bitmap images", "*.bmp"),
    ("TIFF images", "*.tif *.tiff"),
    ("GIF images", "*.gif"),
    ("All files", "*.*"),
)


def parse_ratio(value: str) -> tuple[int, int]:
    """Parse a ratio such as 16:9 and return its reduced integer terms."""
    try:
        left, right = value.strip().replace("/", ":").split(":")
        ratio = Fraction(int(left.strip()), int(right.strip()))
    except (ValueError, ZeroDivisionError):
        raise ValueError("Enter an aspect ratio such as 16:9 or 7:5.") from None

    if ratio.numerator <= 0 or ratio.denominator <= 0:
        raise ValueError("Aspect-ratio values must be greater than zero.")
    return ratio.numerator, ratio.denominator


def calculate_resolution(
    target_megapixels: float,
    ratio_width: int,
    ratio_height: int,
    divisor: int,
) -> tuple[int, int]:
    """Find divisible dimensions close to the target MP and requested ratio."""
    if not math.isfinite(target_megapixels) or target_megapixels <= 0:
        raise ValueError("Target megapixels must be a positive number.")
    if divisor not in (1, 8, 16, 32, 64):
        raise ValueError("Choose no divisibility, 8, 16, 32, or 64.")

    target_pixels = target_megapixels * 1_000_000
    ideal_width = math.sqrt(target_pixels * ratio_width / ratio_height)
    ideal_height = math.sqrt(target_pixels * ratio_height / ratio_width)

    center_width_units = max(1, round(ideal_width / divisor))
    best_score = float("inf")
    best_dimensions = (divisor, divisor)

    for width_units in range(max(1, center_width_units - 100), center_width_units + 101):
        width = width_units * divisor
        ideal_height_units = width * ratio_height / ratio_width / divisor
        center_height_units = max(1, round(ideal_height_units))

        for height_units in range(max(1, center_height_units - 2), center_height_units + 3):
            height = height_units * divisor
            pixels = width * height
            actual_ratio = width / height
            requested_ratio = ratio_width / ratio_height

            pixel_error = abs(pixels - target_pixels) / target_pixels
            ratio_error = abs(actual_ratio - requested_ratio) / requested_ratio
            score = pixel_error + 0.5 * ratio_error

            if score < best_score:
                best_score = score
                best_dimensions = (width, height)

    return best_dimensions


def format_file_size(size_bytes: int) -> str:
    """Return a human-readable file size using binary units."""
    size = float(size_bytes)
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if size < 1024 or unit == "TB":
            if unit == "B":
                return f"{int(size)} {unit}"
            return f"{size:.2f} {unit}"
        size /= 1024
    return f"{size_bytes:,} B"



def calculate_image_output_dimensions(
    size_mode: str,
    target_megapixels: str,
    target_width: str,
    target_height: str,
    ratio_width: int,
    ratio_height: int,
    divisor: int,
) -> tuple[int, int]:
    """Resolve and validate the output dimensions for the Image Editor."""
    if size_mode == "Target megapixels":
        try:
            megapixels = float(target_megapixels.strip().replace(",", "."))
        except ValueError:
            raise ValueError("Enter a valid target megapixel value.") from None
        if not math.isfinite(megapixels) or megapixels <= 0:
            raise ValueError("Target megapixels must be greater than zero.")
        if megapixels > MAX_OUTPUT_PIXELS / 1_000_000:
            raise ValueError("For memory safety, image output is limited to 100 MP.")
        width, height = calculate_resolution(
            megapixels, ratio_width, ratio_height, divisor
        )
    else:
        try:
            requested_width = int(target_width.strip())
            requested_height = int(target_height.strip())
        except ValueError:
            raise ValueError("Enter whole-number output width and height.") from None
        if requested_width <= 0 or requested_height <= 0:
            raise ValueError("Output width and height must be greater than zero.")
        if requested_width * requested_height > MAX_OUTPUT_PIXELS:
            raise ValueError("For memory safety, image output is limited to 100 MP.")

        if divisor > 1:
            width = max(divisor, int(math.floor(requested_width / divisor + 0.5)) * divisor)
            height = max(divisor, int(math.floor(requested_height / divisor + 0.5)) * divisor)
        else:
            width, height = requested_width, requested_height

    if width * height > MAX_OUTPUT_PIXELS:
        raise ValueError("The adjusted output would exceed the 100 MP safety limit.")
    return width, height


def create_image_output(
    source_image,
    target_width: int,
    target_height: int,
    fit_mode: str,
    selection_mask=None,
):
    """Create a resized working copy, optionally limited to a selection mask."""
    if Image is None:
        raise RuntimeError("Pillow is required for image processing.")
    if fit_mode not in IMAGE_FIT_MODES:
        raise ValueError("Choose Crop to fit, Fit inside, or Stretch.")

    working_source = source_image
    selection_alpha = None
    if selection_mask is not None:
        if selection_mask.size != source_image.size:
            raise ValueError("The selection mask does not match the source image.")
        bounds = selection_mask.getbbox()
        if bounds is None:
            raise ValueError("The selection is empty. Select an area or clear the selection.")
        working_source = source_image.crop(bounds)
        selection_alpha = selection_mask.crop(bounds)

    has_alpha = "A" in working_source.getbands() or "transparency" in working_source.info
    if has_alpha or selection_alpha is not None:
        working = working_source.convert("RGBA")
        background = (0, 0, 0, 0)
        if selection_alpha is not None:
            working.putalpha(ImageChops.multiply(working.getchannel("A"), selection_alpha))
    elif working_source.mode == "L":
        working = working_source.copy()
        background = 255
    else:
        working = working_source.convert("RGB")
        background = (255, 255, 255)

    resampling = Image.Resampling.LANCZOS
    if fit_mode == "Stretch":
        return working.resize((target_width, target_height), resampling)

    if fit_mode == "Crop to fit":
        source_width, source_height = working.size
        target_ratio = target_width / target_height
        source_ratio = source_width / source_height
        if source_ratio > target_ratio:
            crop_width = max(1, min(source_width, int(round(source_height * target_ratio))))
            left = (source_width - crop_width) // 2
            crop_box = (left, 0, left + crop_width, source_height)
        else:
            crop_height = max(1, min(source_height, int(round(source_width / target_ratio))))
            top = (source_height - crop_height) // 2
            crop_box = (0, top, source_width, top + crop_height)
        return working.crop(crop_box).resize((target_width, target_height), resampling)

    scale = min(target_width / working.width, target_height / working.height)
    fitted_width = max(1, min(target_width, int(round(working.width * scale))))
    fitted_height = max(1, min(target_height, int(round(working.height * scale))))
    fitted = working.resize((fitted_width, fitted_height), resampling)
    canvas = Image.new(working.mode, (target_width, target_height), background)
    offset = ((target_width - fitted_width) // 2, (target_height - fitted_height) // 2)
    canvas.paste(fitted, offset)
    return canvas


    source_image,
    target_width: int,
    target_height: int,
    fit_mode: str,
):
    """Create a resized working copy without changing the source image."""
    if Image is None:
        raise RuntimeError("Pillow is required for image processing.")

    if fit_mode not in IMAGE_FIT_MODES:
        raise ValueError("Choose Crop to fit, Fit inside, or Stretch.")

    has_alpha = "A" in source_image.getbands() or "transparency" in source_image.info
    if has_alpha:
        working = source_image.convert("RGBA")
        background = (0, 0, 0, 0)
    elif source_image.mode == "L":
        working = source_image.copy()
        background = 255
    else:
        working = source_image.convert("RGB")
        background = (255, 255, 255)

    resampling = Image.Resampling.LANCZOS

    if fit_mode == "Stretch":
        return working.resize((target_width, target_height), resampling)

    if fit_mode == "Crop to fit":
        source_width, source_height = working.size
        target_ratio = target_width / target_height
        source_ratio = source_width / source_height

        if source_ratio > target_ratio:
            crop_width = max(1, min(source_width, int(round(source_height * target_ratio))))
            left = (source_width - crop_width) // 2
            crop_box = (left, 0, left + crop_width, source_height)
        else:
            crop_height = max(1, min(source_height, int(round(source_width / target_ratio))))
            top = (source_height - crop_height) // 2
            crop_box = (0, top, source_width, top + crop_height)

        cropped = working.crop(crop_box)
        return cropped.resize((target_width, target_height), resampling)

    # Fit inside: preserve the entire source, placing it on a canvas with
    # the requested dimensions. Transparent sources retain transparency;
    # opaque sources receive a neutral white background.
    scale = min(target_width / working.width, target_height / working.height)
    fitted_width = max(1, min(target_width, int(round(working.width * scale))))
    fitted_height = max(1, min(target_height, int(round(working.height * scale))))
    fitted = working.resize((fitted_width, fitted_height), resampling)
    canvas = Image.new(working.mode, (target_width, target_height), background)
    offset = ((target_width - fitted_width) // 2, (target_height - fitted_height) // 2)
    canvas.paste(fitted, offset)
    return canvas


def build_root() -> tuple[tk.Tk, bool]:
    """Create a Tk root and enable native drag-and-drop when available."""
    if DND_AVAILABLE and TkinterDnD is not None:
        try:
            return TkinterDnD.Tk(), True
        except tk.TclError:
            # Some Tcl/Tk installations cannot load the optional tkdnd extension.
            pass
    return tk.Tk(), False


class PixelCalculatorApp:
    def __init__(self, root: tk.Tk, drag_drop_enabled: bool = False) -> None:
        self.root = root
        self.drag_drop_enabled = drag_drop_enabled
        self.theme_mode = "light"
        self.root.title(f"{APP_TITLE}  |  v{APP_VERSION}")
        self.root.geometry("1380x900")
        self.root.minsize(1050, 720)
        self.root.configure(bg="#f3f5f8")

        self.target_megapixels = tk.StringVar(value="1.2")
        self.target_ratio = tk.StringVar(value="16:9")
        self.custom_target_ratio = tk.StringVar(value="5:4")
        self.divisibility = tk.StringVar(value="32")

        self.result_width = 0
        self.result_height = 0
        self.target_pixels = 0

        # The loaded image is kept in memory only. No operation in Stage 1
        # writes to, resizes, or otherwise changes the user's source file.
        self.current_image = None
        self.current_image_path: Path | None = None
        self.preview_photo = None
        self.output_image = None
        self.output_photo = None
        self.output_is_current = False
        self.image_info_vars: dict[str, tk.StringVar] = {}

        self.output_size_mode = tk.StringVar(value="Target megapixels")
        self.output_target_megapixels = tk.StringVar(value="1.2")
        self.output_target_width = tk.StringVar(value="1024")
        self.output_target_height = tk.StringVar(value="1024")
        self.output_ratio = tk.StringVar(value="16:9")
        self.output_custom_ratio = tk.StringVar(value="5:4")
        self.output_divisibility = tk.StringVar(value="32")
        self.output_fit_mode = tk.StringVar(value="Crop to fit")
        self.output_format = tk.StringVar(value="PNG")
        self.output_summary = None

        # Selection tools work in original-image coordinates so that the
        # mask stays accurate regardless of preview zoom or window size.
        self.selection_tool = tk.StringVar(value="Rectangle")
        self.selection_mask = None
        self.preview_geometry = None
        self.selection_start_image = None
        self.selection_start_canvas = None
        self.selection_drag_current = None
        self.active_image_points: list[tuple[int, int]] = []
        self.active_canvas_points: list[tuple[float, float]] = []
        self.polygon_active = False
        self.selection_photo = None
        self.selection_summary = None

        self._configure_style()
        self._build_interface()
        self.calculate()

    def _configure_style(self) -> None:
        self.style = ttk.Style()
        try:
            self.style.theme_use("clam")
        except tk.TclError:
            pass
        self._apply_theme()

    def _theme_colors(self) -> dict[str, str]:
        if self.theme_mode == "dark":
            return {
                "background": "#171c26", "card": "#232b39",
                "text": "#e6edf7", "muted": "#a7b3c5",
                "title": "#f5f7fb", "accent": "#347bd5",
                "accent_hover": "#4c91ed", "accent_text": "#ffffff",
                "border": "#3a4659", "input": "#1b2330",
                "preview": "#101722", "preview_text": "#d5deeb",
                "selection": "#37a3ff",
            }
        return {
            "background": "#f3f5f8", "card": "#ffffff",
            "text": "#253247", "muted": "#64748b",
            "title": "#17243a", "accent": "#2163c5",
            "accent_hover": "#174fa5", "accent_text": "#ffffff",
            "border": "#d8dee8", "input": "#ffffff",
            "preview": "#202b3b", "preview_text": "#d5deeb",
            "selection": "#147fe8",
        }

    def _apply_theme(self) -> None:
        colors = self._theme_colors()
        style = self.style

        style.configure("TFrame", background=colors["background"])
        style.configure("Card.TFrame", background=colors["card"])
        style.configure("TLabel", background=colors["background"],
                        foreground=colors["text"], font=("Segoe UI", 10))
        style.configure("Card.TLabel", background=colors["card"],
                        foreground=colors["text"], font=("Segoe UI", 10))
        style.configure("Title.TLabel", background=colors["background"],
                        foreground=colors["title"], font=("Segoe UI", 19, "bold"))
        style.configure("Subtitle.TLabel", background=colors["background"],
                        foreground=colors["muted"], font=("Segoe UI", 9))
        style.configure("Section.TLabel", background=colors["card"],
                        foreground=colors["title"], font=("Segoe UI", 12, "bold"))
        style.configure("Value.TLabel", background=colors["card"],
                        foreground=colors["accent"], font=("Segoe UI", 17, "bold"))
        style.configure("TLabelframe", background=colors["card"],
                        foreground=colors["text"], bordercolor=colors["border"])
        style.configure("TLabelframe.Label", background=colors["card"],
                        foreground=colors["title"], font=("Segoe UI", 10, "bold"))
        style.configure("TEntry", padding=6, font=("Segoe UI", 10),
                        fieldbackground=colors["input"], foreground=colors["text"],
                        insertcolor=colors["text"])
        style.configure("TCombobox", padding=6, font=("Segoe UI", 10),
                        fieldbackground=colors["input"], background=colors["card"],
                        foreground=colors["text"], arrowcolor=colors["text"])
        style.map("TCombobox",
                  fieldbackground=[("readonly", colors["input"])],
                  foreground=[("readonly", colors["text"])],
                  selectbackground=[("readonly", colors["accent"])],
                  selectforeground=[("readonly", colors["accent_text"])])
        style.configure("TButton", padding=(12, 7), font=("Segoe UI", 10),
                        background=colors["card"], foreground=colors["text"],
                        bordercolor=colors["border"])
        style.map("TButton",
                  background=[("active", colors["border"]), ("disabled", colors["background"])],
                  foreground=[("disabled", colors["muted"])])
        style.configure("Accent.TButton", background=colors["accent"],
                        foreground=colors["accent_text"], bordercolor=colors["accent"])
        style.map("Accent.TButton", background=[("active", colors["accent_hover"])],
                  foreground=[("active", colors["accent_text"])])
        style.configure("Theme.TButton", padding=(8, 5),
                        font=("Segoe UI Symbol", 17, "bold"),
                        background=colors["card"], foreground=colors["title"],
                        bordercolor=colors["border"])
        style.configure("Nav.TButton", padding=(18, 10),
                        font=("Segoe UI", 10, "bold"),
                        background=colors["card"], foreground=colors["text"],
                        bordercolor=colors["border"])
        style.map("Nav.TButton", background=[("active", colors["border"])])
        style.configure("NavActive.TButton", padding=(18, 10),
                        font=("Segoe UI", 10, "bold"),
                        background=colors["accent"], foreground=colors["accent_text"],
                        bordercolor=colors["accent"])
        style.map("NavActive.TButton",
                  background=[("active", colors["accent_hover"])],
                  foreground=[("active", colors["accent_text"])])
        style.configure("Selection.TButton", padding=(9, 6),
                        font=("Segoe UI", 9, "bold"),
                        background=colors["card"], foreground=colors["text"],
                        bordercolor=colors["border"])
        style.configure("SelectionActive.TButton", padding=(9, 6),
                        font=("Segoe UI", 9, "bold"),
                        background=colors["accent"], foreground=colors["accent_text"],
                        bordercolor=colors["accent"])

        self.root.configure(bg=colors["background"])
        if hasattr(self, "preview_canvas"):
            self.preview_canvas.configure(background=colors["preview"])
        if hasattr(self, "output_canvas"):
            self.output_canvas.configure(background=colors["preview"])
        if hasattr(self, "theme_button"):
            self.theme_button.configure(text="☾" if self.theme_mode == "light" else "☀")
        if hasattr(self, "calculator_nav_button"):
            self._update_navigation_styles()
        if hasattr(self, "preview_canvas") and self.current_image is not None:
            self._redraw_preview()
        if hasattr(self, "output_canvas") and self.output_image is not None:
            self._redraw_output_preview()

    def toggle_theme(self) -> None:
        self.theme_mode = "dark" if self.theme_mode == "light" else "light"
        self._apply_theme()
        self.image_status.set(
            f"{'Dark' if self.theme_mode == 'dark' else 'Light'} mode enabled."
        )


        style = ttk.Style()
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure("TFrame", background="#f3f5f8")
        style.configure("Card.TFrame", background="#ffffff")
        style.configure("TLabel", background="#f3f5f8", foreground="#253247", font=("Segoe UI", 10))
        style.configure("Card.TLabel", background="#ffffff", foreground="#253247", font=("Segoe UI", 10))
        style.configure("Title.TLabel", background="#f3f5f8", foreground="#17243a", font=("Segoe UI", 19, "bold"))
        style.configure("Subtitle.TLabel", background="#f3f5f8", foreground="#64748b", font=("Segoe UI", 9))
        style.configure("Section.TLabel", background="#ffffff", foreground="#17243a", font=("Segoe UI", 12, "bold"))
        style.configure("Value.TLabel", background="#ffffff", foreground="#1457b8", font=("Segoe UI", 17, "bold"))
        style.configure("TCombobox", padding=6, font=("Segoe UI", 10))
        style.configure("TEntry", padding=6, font=("Segoe UI", 10))
        style.configure("TButton", padding=(12, 7), font=("Segoe UI", 10))
        style.configure("Accent.TButton", background="#2163c5", foreground="#ffffff")
        style.map("Accent.TButton", background=[("active", "#174fa5")])
        style.configure("TNotebook", background="#f3f5f8", borderwidth=0)
        style.configure("TNotebook.Tab", padding=(18, 9), font=("Segoe UI", 10, "bold"))

    def _build_interface(self) -> None:
        outer = ttk.Frame(self.root, padding=18)
        outer.pack(fill="both", expand=True)

        header = ttk.Frame(outer)
        header.pack(fill="x", pady=(0, 12))
        title_area = ttk.Frame(header)
        title_area.pack(side="left", fill="x", expand=True)
        ttk.Label(title_area, text=APP_TITLE, style="Title.TLabel").pack(anchor="w")
        ttk.Label(
            title_area,
            text="Plan resolutions and prepare reference images for image generation.",
            style="Subtitle.TLabel",
        ).pack(anchor="w", pady=(3, 0))

        self.theme_button = ttk.Button(
            header, text="☾", width=4, style="Theme.TButton",
            command=self.toggle_theme,
        )
        self.theme_button.pack(side="right", padx=(12, 0), anchor="center")

        # Large workspace buttons replace the old notebook tabs.
        navigation = ttk.Frame(outer)
        navigation.pack(fill="x", pady=(0, 12))
        self.calculator_nav_button = ttk.Button(
            navigation, text="Resolution Calculator",
            style="NavActive.TButton",
            command=lambda: self._show_view("calculator"),
        )
        self.calculator_nav_button.pack(side="left", padx=(0, 8))
        self.image_nav_button = ttk.Button(
            navigation, text="Image Preparation",
            style="Nav.TButton",
            command=lambda: self._show_view("image"),
        )
        self.image_nav_button.pack(side="left")

        self.view_host = ttk.Frame(outer)
        self.view_host.pack(fill="both", expand=True)
        self.calculator_tab = ttk.Frame(self.view_host)
        self.image_tab = ttk.Frame(self.view_host)

        self._build_calculator_tab()
        self._build_image_tab()
        self._show_view("calculator")
        self._apply_theme()

    def _update_navigation_styles(self) -> None:
        if not hasattr(self, "calculator_nav_button"):
            return
        calculator_active = getattr(self, "active_view", "calculator") == "calculator"
        self.calculator_nav_button.configure(
            style="NavActive.TButton" if calculator_active else "Nav.TButton"
        )
        self.image_nav_button.configure(
            style="NavActive.TButton" if not calculator_active else "Nav.TButton"
        )

    def _show_view(self, view_name: str) -> None:
        self.active_view = "image" if view_name == "image" else "calculator"
        self.calculator_tab.pack_forget()
        self.image_tab.pack_forget()
        if self.active_view == "calculator":
            self.calculator_tab.pack(fill="both", expand=True)
        else:
            self.image_tab.pack(fill="both", expand=True)
        self._update_navigation_styles()


        outer = ttk.Frame(self.root, padding=18)
        outer.pack(fill="both", expand=True)

        ttk.Label(outer, text=APP_TITLE, style="Title.TLabel").pack(anchor="w")
        ttk.Label(
            outer,
            text="Resolution planning and image preparation for your AI workflows.",
            style="Subtitle.TLabel",
        ).pack(anchor="w", pady=(3, 14))

        self.notebook = ttk.Notebook(outer)
        self.notebook.pack(fill="both", expand=True)

        self.calculator_tab = ttk.Frame(self.notebook)
        self.image_tab = ttk.Frame(self.notebook)
        self.notebook.add(self.calculator_tab, text="Resolution Calculator")
        self.notebook.add(self.image_tab, text="Image Editor")

        self._build_calculator_tab()
        self._build_image_tab()

    # ------------------------------------------------------------------
    # Existing calculator tab — workflow and calculation behavior kept.
    # ------------------------------------------------------------------
    def _build_calculator_tab(self) -> None:
        outer = ttk.Frame(self.calculator_tab, padding=24)
        outer.pack(fill="both", expand=True)

        ttk.Label(
            outer, text="Advanced Pixel Resolution Calculator", style="Title.TLabel"
        ).pack(anchor="w")
        ttk.Label(
            outer,
            text="Find ComfyUI-ready image dimensions from megapixels and aspect ratio.",
            style="Subtitle.TLabel",
        ).pack(anchor="w", pady=(3, 18))

        input_card = ttk.Frame(outer, style="Card.TFrame", padding=18)
        input_card.pack(fill="x", pady=(0, 14))
        ttk.Label(input_card, text="1. Image settings", style="Section.TLabel").grid(
            row=0, column=0, columnspan=3, sticky="w", pady=(0, 13)
        )

        ttk.Label(input_card, text="Target megapixels (MP)", style="Card.TLabel").grid(
            row=1, column=0, sticky="w"
        )
        self.mp_entry = ttk.Entry(input_card, textvariable=self.target_megapixels, width=16)
        self.mp_entry.grid(row=2, column=0, sticky="ew", padx=(0, 12))

        ttk.Label(input_card, text="Aspect ratio", style="Card.TLabel").grid(
            row=1, column=1, sticky="w"
        )
        self.target_ratio_combo = ttk.Combobox(
            input_card, textvariable=self.target_ratio, values=RATIO_CHOICES,
            state="readonly", width=16
        )
        self.target_ratio_combo.grid(row=2, column=1, sticky="ew", padx=(0, 12))
        self.target_ratio_combo.bind("<<ComboboxSelected>>", self._toggle_custom_ratio)

        ttk.Label(input_card, text="Dimensions divisible by", style="Card.TLabel").grid(
            row=1, column=2, sticky="w"
        )
        self.divisibility_combo = ttk.Combobox(
            input_card, textvariable=self.divisibility, values=DIVISIBILITY_CHOICES,
            state="readonly", width=12
        )
        self.divisibility_combo.grid(row=2, column=2, sticky="ew")

        ttk.Label(input_card, text="Custom aspect ratio (if selected)", style="Card.TLabel").grid(
            row=3, column=0, sticky="w", pady=(12, 0)
        )
        self.custom_ratio_entry = ttk.Entry(
            input_card, textvariable=self.custom_target_ratio, width=16, state="disabled"
        )
        self.custom_ratio_entry.grid(row=4, column=0, sticky="ew", padx=(0, 12))

        ttk.Label(
            input_card,
            text="Example: 1.2 MP • 16:9 • divisible by 32",
            style="Card.TLabel",
            foreground="#64748b",
        ).grid(row=4, column=1, columnspan=2, sticky="w")
        for column in range(3):
            input_card.columnconfigure(column, weight=1)

        result_card = ttk.Frame(outer, style="Card.TFrame", padding=18)
        result_card.pack(fill="both", expand=True)
        ttk.Label(result_card, text="2. Calculated resolution", style="Section.TLabel").pack(anchor="w")

        buttons = ttk.Frame(result_card, style="Card.TFrame")
        buttons.pack(fill="x", pady=(12, 8))
        ttk.Button(buttons, text="Calculate", style="Accent.TButton", command=self.calculate).pack(
            side="left"
        )
        ttk.Button(buttons, text="Copy resolution", command=self.copy_result).pack(
            side="left", padx=(8, 0)
        )
        ttk.Button(buttons, text="Reset", command=self.reset).pack(side="right")

        self.result_value = ttk.Label(result_card, text="—", style="Value.TLabel")
        self.result_value.pack(anchor="w", pady=(14, 0))
        ttk.Label(result_card, text="Width × Height (pixels)", style="Card.TLabel").pack(anchor="w")

        self.actual_mp_value = ttk.Label(result_card, text="Actual size: —", style="Card.TLabel")
        self.actual_mp_value.pack(anchor="w", pady=(14, 0))
        self.ratio_value = ttk.Label(result_card, text="Aspect ratio: —", style="Card.TLabel")
        self.ratio_value.pack(anchor="w", pady=(5, 0))
        self.divisibility_value = ttk.Label(
            result_card, text="Divisibility: —", style="Card.TLabel"
        )
        self.divisibility_value.pack(anchor="w", pady=(5, 0))
        self.difference_value = ttk.Label(
            result_card, text="Difference from target: —", style="Card.TLabel"
        )
        self.difference_value.pack(anchor="w", pady=(5, 0))

        self.status_value = ttk.Label(
            result_card, text="Enter a target megapixel size to calculate.", style="Card.TLabel"
        )
        self.status_value.pack(anchor="w", pady=(12, 0))

        ttk.Label(
            outer, text="Works offline • No image files are uploaded or modified",
            style="Subtitle.TLabel"
        ).pack(anchor="center", pady=(12, 0))

        self.mp_entry.bind("<KeyRelease>", lambda _event: self.calculate())
        self.custom_ratio_entry.bind("<KeyRelease>", lambda _event: self.calculate())
        self.mp_entry.bind("<Return>", lambda _event: self.calculate())
        self.custom_ratio_entry.bind("<Return>", lambda _event: self.calculate())
        self.divisibility_combo.bind("<<ComboboxSelected>>", lambda _event: self.calculate())

    # ------------------------------------------------------------------
    # Stage 1 image workspace: loading, display and source information.
    # ------------------------------------------------------------------
    def _build_image_tab(self) -> None:
        outer = ttk.Frame(self.image_tab, padding=14)
        outer.pack(fill="both", expand=True)

        toolbar = ttk.Frame(outer)
        toolbar.pack(fill="x", pady=(0, 10))
        ttk.Button(
            toolbar, text="Browse image…", style="Accent.TButton", command=self.browse_image
        ).pack(side="left")
        ttk.Button(toolbar, text="Clear image", command=self.clear_image).pack(
            side="left", padx=(8, 0)
        )
        ttk.Label(
            toolbar,
            text="Stage 3: select an area, then prepare its resolution and aspect ratio",
            style="Subtitle.TLabel",
        ).pack(side="right", padx=(8, 0))

        content = ttk.Frame(outer)
        content.pack(fill="both", expand=True)
        content.columnconfigure(0, weight=1, uniform="preview")
        content.columnconfigure(1, weight=1, uniform="preview")
        content.columnconfigure(2, weight=0)
        content.rowconfigure(0, weight=1)

        source_card = ttk.LabelFrame(content, text="Original image", padding=8)
        source_card.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        source_card.rowconfigure(1, weight=1)
        source_card.columnconfigure(0, weight=1)

        selection_toolbar = ttk.Frame(source_card)
        selection_toolbar.grid(row=0, column=0, sticky="ew", pady=(0, 7))
        self.selection_tool_buttons = {}
        for button_text, tool_name in (
            ("▭ Rectangle", "Rectangle"),
            ("Free-form Lasso", "Free-form Lasso"),
            ("Polygonal Lasso", "Polygonal Lasso"),
        ):
            button = ttk.Button(
                selection_toolbar, text=button_text,
                style="SelectionActive.TButton" if tool_name == "Rectangle" else "Selection.TButton",
                command=lambda selected=tool_name: self._set_selection_tool(selected),
            )
            button.pack(side="left", padx=(0, 5))
            self.selection_tool_buttons[tool_name] = button

        self.finish_polygon_button = ttk.Button(
            selection_toolbar, text="Finish polygon",
            command=self.finish_polygon_selection, state="disabled",
        )
        self.finish_polygon_button.pack(side="left", padx=(4, 5))
        self.clear_selection_button = ttk.Button(
            selection_toolbar, text="Clear selection",
            command=self.clear_selection, state="disabled",
        )
        self.clear_selection_button.pack(side="left")

        self.preview_canvas = tk.Canvas(
            source_card, background="#202b3b", highlightthickness=0, width=440, height=330
        )
        self.preview_canvas.grid(row=1, column=0, sticky="nsew")
        self.preview_canvas.bind("<Configure>", self._redraw_preview)
        self.preview_canvas.bind("<ButtonPress-1>", self._selection_mouse_down)
        self.preview_canvas.bind("<B1-Motion>", self._selection_mouse_drag)
        self.preview_canvas.bind("<ButtonRelease-1>", self._selection_mouse_up)
        self.preview_canvas.bind("<Button-3>", self._finish_polygon_event)
        self.preview_canvas.bind("<Double-Button-1>", self._finish_polygon_event)
        self.preview_canvas.bind("<Motion>", self._selection_mouse_move)
        self.preview_canvas.bind("<Return>", self._finish_polygon_event)
        ttk.Label(
            source_card, textvariable=self.selection_summary,
            style="Subtitle.TLabel", wraplength=560,
        ).grid(row=2, column=0, sticky="ew", pady=(6, 0))
        self._draw_preview_placeholder()

        output_card = ttk.LabelFrame(content, text="Output preview", padding=8)
        output_card.grid(row=0, column=1, sticky="nsew", padx=8)
        output_card.rowconfigure(0, weight=1)
        output_card.columnconfigure(0, weight=1)
        self.output_canvas = tk.Canvas(
            output_card, background="#202b3b", highlightthickness=0, width=440, height=330
        )
        self.output_canvas.grid(row=0, column=0, sticky="nsew")
        self.output_canvas.bind("<Configure>", self._redraw_output_preview)
        self._draw_output_placeholder()

        self.output_summary = tk.StringVar(value="No output preview generated yet.")
        ttk.Label(
            output_card,
            textvariable=self.output_summary,
            style="Subtitle.TLabel",
            wraplength=480,
            justify="left",
        ).grid(row=1, column=0, sticky="ew", pady=(8, 0))

        info_card = ttk.LabelFrame(content, text="Original image information", padding=12)
        info_card.grid(row=0, column=2, sticky="nsew", padx=(8, 0))
        info_card.configure(width=250)
        info_card.grid_propagate(False)
        info_card.columnconfigure(0, weight=1)

        info_fields = [
            ("File name", "filename"),
            ("Resolution", "resolution"),
            ("Megapixels", "megapixels"),
            ("File size", "filesize"),
            ("Format", "format"),
            ("Aspect ratio", "ratio"),
            ("Color mode", "mode"),
            ("Frames", "frames"),
            ("DPI", "dpi"),
            ("File location", "path"),
        ]
        for row, (label, key) in enumerate(info_fields):
            ttk.Label(info_card, text=label, style="Card.TLabel").grid(
                row=row * 2, column=0, sticky="w", pady=(4 if row else 0, 1)
            )
            variable = tk.StringVar(value="—")
            self.image_info_vars[key] = variable
            ttk.Label(
                info_card, textvariable=variable, style="Card.TLabel",
                wraplength=220, justify="left"
            ).grid(row=row * 2 + 1, column=0, sticky="ew", pady=(0, 2))

        settings_card = ttk.LabelFrame(outer, text="Output settings", padding=12)
        settings_card.pack(fill="x", pady=(12, 0))

        ttk.Label(settings_card, text="Size mode").grid(row=0, column=0, sticky="w")
        self.output_size_mode_combo = ttk.Combobox(
            settings_card, textvariable=self.output_size_mode,
            values=["Target megapixels", "Exact dimensions"],
            state="readonly", width=19,
        )
        self.output_size_mode_combo.grid(row=1, column=0, sticky="ew", padx=(0, 10))
        self.output_size_mode_combo.bind(
            "<<ComboboxSelected>>", self._toggle_output_size_mode
        )

        ttk.Label(settings_card, text="Target MP").grid(row=0, column=1, sticky="w")
        self.output_mp_entry = ttk.Entry(
            settings_card, textvariable=self.output_target_megapixels, width=12
        )
        self.output_mp_entry.grid(row=1, column=1, sticky="ew", padx=(0, 10))

        ttk.Label(settings_card, text="Width (px)").grid(row=0, column=2, sticky="w")
        self.output_width_entry = ttk.Entry(
            settings_card, textvariable=self.output_target_width, width=12
        )
        self.output_width_entry.grid(row=1, column=2, sticky="ew", padx=(0, 10))

        ttk.Label(settings_card, text="Height (px)").grid(row=0, column=3, sticky="w")
        self.output_height_entry = ttk.Entry(
            settings_card, textvariable=self.output_target_height, width=12
        )
        self.output_height_entry.grid(row=1, column=3, sticky="ew", padx=(0, 10))

        ttk.Label(settings_card, text="Aspect ratio (MP mode)").grid(
            row=0, column=4, sticky="w"
        )
        self.output_ratio_combo = ttk.Combobox(
            settings_card, textvariable=self.output_ratio,
            values=RATIO_CHOICES, state="readonly", width=13,
        )
        self.output_ratio_combo.grid(row=1, column=4, sticky="ew", padx=(0, 10))
        self.output_ratio_combo.bind(
            "<<ComboboxSelected>>", self._on_output_ratio_selected
        )

        ttk.Label(settings_card, text="Custom ratio").grid(row=0, column=5, sticky="w")
        self.output_custom_ratio_entry = ttk.Entry(
            settings_card, textvariable=self.output_custom_ratio, width=10
        )
        self.output_custom_ratio_entry.grid(row=1, column=5, sticky="ew", padx=(0, 10))

        ttk.Label(settings_card, text="Divisible by (snaps exact sizes)").grid(row=0, column=6, sticky="w")
        ttk.Label(settings_card, text="Save format").grid(row=0, column=7, sticky="w")
        self.output_divisibility_combo = ttk.Combobox(
            settings_card, textvariable=self.output_divisibility,
            values=IMAGE_DIVISIBILITY_CHOICES, state="readonly", width=8,
        )
        self.output_divisibility_combo.grid(row=1, column=6, sticky="ew", padx=(0, 10))

        self.output_format_combo = ttk.Combobox(
            settings_card, textvariable=self.output_format,
            values=["PNG", "JPEG"], state="readonly", width=8,
        )
        self.output_format_combo.grid(row=1, column=7, sticky="ew")

        ttk.Label(settings_card, text="Fit method").grid(row=2, column=0, sticky="w", pady=(10, 0))
        self.output_fit_combo = ttk.Combobox(
            settings_card, textvariable=self.output_fit_mode,
            values=IMAGE_FIT_MODES, state="readonly", width=19,
        )
        self.output_fit_combo.grid(row=3, column=0, columnspan=2, sticky="ew", padx=(0, 10))

        self.generate_preview_button = ttk.Button(
            settings_card, text="Generate output preview",
            style="Accent.TButton", command=self.generate_output_preview,
        )
        self.generate_preview_button.grid(
            row=3, column=2, columnspan=2, sticky="ew", padx=(0, 10)
        )
        ttk.Button(
            settings_card, text="Reset output settings",
            command=self.reset_output_settings,
        ).grid(row=3, column=4, columnspan=3, sticky="ew", padx=(0, 10))
        self.save_output_button = ttk.Button(
            settings_card, text="Save output…",
            command=self.save_output_image, state="disabled",
        )
        self.save_output_button.grid(row=3, column=7, sticky="ew")

        for column in range(8):
            settings_card.columnconfigure(column, weight=1)

        self.image_status = tk.StringVar(
            value=(
                "Drag an image into the original preview, or choose Browse image."
                if self.drag_drop_enabled
                else "Choose Browse image to load a picture."
            )
        )
        ttk.Label(
            outer, textvariable=self.image_status, style="Subtitle.TLabel",
            wraplength=1200,
        ).pack(anchor="w", pady=(8, 0))

        self._toggle_output_size_mode()
        if self.drag_drop_enabled:
            self._register_drop_target(self.preview_canvas)
            self._register_drop_target(source_card)

        if not PIL_AVAILABLE:
            self.image_status.set(
                "Image preview and processing need Pillow. The calculator still works; use the packaged Windows build for the Image Editor."
            )

        # Changing a setting marks the current output preview as outdated.
        for entry in (
            self.output_mp_entry, self.output_width_entry,
            self.output_height_entry, self.output_custom_ratio_entry,
        ):
            entry.bind("<KeyRelease>", self._mark_output_settings_dirty)
            entry.bind("<Return>", self._mark_output_settings_dirty)
        for combo in (
            self.output_divisibility_combo, self.output_fit_combo,
        ):
            combo.bind("<<ComboboxSelected>>", self._mark_output_settings_dirty)

    def _register_drop_target(self, widget: tk.Widget) -> None:
        if not self.drag_drop_enabled:
            return
        try:
            widget.drop_target_register(DND_FILES)  # type: ignore[attr-defined]
            widget.dnd_bind("<<Drop>>", self._handle_file_drop)  # type: ignore[attr-defined]
        except (AttributeError, tk.TclError):
            self.drag_drop_enabled = False
            self.image_status.set("Drag-and-drop is unavailable here. Use Browse image instead.")

    def _draw_preview_placeholder(self) -> None:
        self.preview_canvas.delete("all")
        self.preview_canvas.create_text(
            max(1, self.preview_canvas.winfo_width() // 2),
            max(1, self.preview_canvas.winfo_height() // 2),
            text="Your image preview will appear here\n\nBrowse for an image or drag one into this area",
            fill="#d5deeb",
            font=("Segoe UI", 13),
            justify="center",
        )

    def _handle_file_drop(self, event) -> str:
        try:
            dropped_paths = self.root.tk.splitlist(event.data)
        except (tk.TclError, TypeError):
            self.image_status.set("The dropped file could not be read. Try Browse image instead.")
            return "break"

        if not dropped_paths:
            return "break"
        if len(dropped_paths) > 1:
            self.image_status.set("Multiple files were dropped; loading the first one.")
        self.load_image(dropped_paths[0])
        return "break"

    def browse_image(self) -> None:
        if not PIL_AVAILABLE:
            messagebox.showerror(
                "Image support unavailable",
                "The image viewer component is missing. Please use the packaged Windows executable.",
            )
            return
        path = filedialog.askopenfilename(
            title="Choose an image",
            filetypes=IMAGE_FILE_TYPES,
        )
        if path:
            self.load_image(path)

    def load_image(self, image_path: str | os.PathLike[str]) -> None:
        if not PIL_AVAILABLE or Image is None or ImageOps is None:
            messagebox.showerror(
                "Image support unavailable",
                "Pillow is required for image preview. Please use the packaged Windows executable.",
            )
            return

        path = Path(image_path).expanduser()
        if not path.is_file():
            messagebox.showerror("Unable to open image", f"File not found:\n{path}")
            return

        try:
            with Image.open(path) as opened_image:
                image_format = opened_image.format or path.suffix.lstrip(".").upper() or "Unknown"
                color_mode = opened_image.mode
                frame_count = getattr(opened_image, "n_frames", 1)
                dpi_value = opened_image.info.get("dpi")
                oriented_image = ImageOps.exif_transpose(opened_image)
                oriented_image.load()
                loaded_copy = oriented_image.copy()
        except (OSError, ValueError, UnidentifiedImageError, Image.DecompressionBombError if PIL_AVAILABLE else OSError) as error:
            messagebox.showerror(
                "Unable to open image",
                f"This file could not be opened as an image.\n\n{path.name}\n\nDetails: {error}",
            )
            return
        except Exception as error:  # Guard against damaged or unusual image metadata.
            messagebox.showerror(
                "Unable to open image",
                f"An unexpected error occurred while reading this image.\n\n{error}",
            )
            return

        try:
            file_size = path.stat().st_size
        except OSError:
            file_size = 0

        width, height = loaded_copy.size
        if width <= 0 or height <= 0:
            messagebox.showerror("Unable to open image", "The image has invalid dimensions.")
            return

        self.current_image = loaded_copy
        self.current_image_path = path.resolve()
        self.selection_mask = None
        self._discard_active_selection_gesture()
        if hasattr(self, "selection_summary") and self.selection_summary is not None:
            self.selection_summary.set("No selection. The whole source image will be used.")
            self.clear_selection_button.configure(state="disabled")
        self.output_image = None
        self.output_photo = None
        self.output_is_current = False
        self.save_output_button.configure(state="disabled")
        self._draw_output_placeholder()
        self.output_summary.set("No output preview generated yet.")
        ratio = Fraction(width, height)
        megapixels = width * height / 1_000_000
        dpi_text = "—"
        if isinstance(dpi_value, (tuple, list)) and len(dpi_value) >= 2:
            try:
                dpi_text = f"{float(dpi_value[0]):g} × {float(dpi_value[1]):g}"
            except (TypeError, ValueError):
                dpi_text = "—"

        values = {
            "filename": path.name,
            "resolution": f"{width:,} × {height:,} px",
            "megapixels": f"{megapixels:.3f} MP",
            "filesize": format_file_size(file_size) if file_size else "Unavailable",
            "format": str(image_format).upper(),
            "ratio": f"{ratio.numerator}:{ratio.denominator}",
            "mode": str(color_mode),
            "frames": str(frame_count),
            "dpi": dpi_text,
            "path": str(self.current_image_path),
        }
        for key, value in values.items():
            self.image_info_vars[key].set(value)

        self.image_status.set(
            f"Loaded {path.name}. The source file has not been modified."
        )
        self._redraw_preview()

    def _redraw_preview(self, _event=None) -> None:
        if not hasattr(self, "preview_canvas"):
            return
        canvas_width = max(1, self.preview_canvas.winfo_width())
        canvas_height = max(1, self.preview_canvas.winfo_height())
        self.preview_canvas.delete("all")

        if self.current_image is None or not PIL_AVAILABLE or ImageTk is None or Image is None:
            self.preview_geometry = None
            self._draw_preview_placeholder()
            return

        preview = self.current_image.copy()
        preview.thumbnail((max(1, canvas_width - 36), max(1, canvas_height - 36)),
                          Image.Resampling.LANCZOS)
        if preview.mode not in ("RGB", "RGBA"):
            preview = preview.convert("RGBA" if "transparency" in preview.info else "RGB")

        display_width, display_height = preview.size
        offset_x = (canvas_width - display_width) // 2
        offset_y = (canvas_height - display_height) // 2
        self.preview_geometry = (offset_x, offset_y, display_width, display_height)

        self.preview_photo = ImageTk.PhotoImage(preview)
        self.preview_canvas.create_image(offset_x, offset_y, image=self.preview_photo, anchor="nw")
        self._draw_selection_overlay()
        self._draw_live_selection()

    def _canvas_to_image_point(self, canvas_x: float, canvas_y: float):
        if self.current_image is None or self.preview_geometry is None:
            return None
        offset_x, offset_y, display_width, display_height = self.preview_geometry
        if not (offset_x <= canvas_x < offset_x + display_width
                and offset_y <= canvas_y < offset_y + display_height):
            return None
        image_width, image_height = self.current_image.size
        x = int((canvas_x - offset_x) * image_width / display_width)
        y = int((canvas_y - offset_y) * image_height / display_height)
        return (max(0, min(image_width - 1, x)),
                max(0, min(image_height - 1, y)))

    def _draw_selection_overlay(self) -> None:
        self.selection_photo = None
        if (self.selection_mask is None or self.preview_geometry is None
                or Image is None or ImageTk is None):
            return
        offset_x, offset_y, display_width, display_height = self.preview_geometry
        resized_mask = self.selection_mask.resize(
            (display_width, display_height), Image.Resampling.NEAREST
        )
        alpha = resized_mask.point(lambda value: int(value * 0.34))
        overlay = Image.new("RGBA", (display_width, display_height),
                            self._theme_colors()["selection"])
        overlay.putalpha(alpha)
        self.selection_photo = ImageTk.PhotoImage(overlay)
        self.preview_canvas.create_image(offset_x, offset_y,
                                         image=self.selection_photo, anchor="nw")

    def _draw_live_selection(self) -> None:
        color = self._theme_colors()["selection"]
        points = self.active_canvas_points
        if self.selection_tool.get() == "Rectangle" and self.selection_start_canvas:
            end = self.selection_drag_current or self.selection_start_canvas
            self.preview_canvas.create_rectangle(
                self.selection_start_canvas[0], self.selection_start_canvas[1],
                end[0], end[1], outline=color, width=2, dash=(5, 3),
            )
        elif len(points) >= 2:
            flattened = [coordinate for point in points for coordinate in point]
            self.preview_canvas.create_line(
                *flattened, fill=color, width=2, dash=(5, 3), smooth=False,
            )
        if (self.selection_tool.get() == "Polygonal Lasso"
                and self.polygon_active and self.active_canvas_points):
            x, y = self.active_canvas_points[0]
            self.preview_canvas.create_oval(x - 4, y - 4, x + 4, y + 4,
                                            outline=color, width=2)

    def _update_selection_tool_styles(self) -> None:
        for tool_name, button in self.selection_tool_buttons.items():
            button.configure(
                style="SelectionActive.TButton"
                if tool_name == self.selection_tool.get() else "Selection.TButton"
            )

    def _set_selection_tool(self, tool_name: str) -> None:
        if tool_name not in ("Rectangle", "Free-form Lasso", "Polygonal Lasso"):
            return
        self._discard_active_selection_gesture()
        self.selection_tool.set(tool_name)
        self._update_selection_tool_styles()
        instructions = {
            "Rectangle": "Rectangle: press and drag to select the area you want to keep.",
            "Free-form Lasso": "Free-form Lasso: press and drag around the area you want to keep.",
            "Polygonal Lasso": "Polygonal Lasso: click to add corners, then Finish polygon or right-click.",
        }
        self.image_status.set(instructions[tool_name])
        self._redraw_preview()

    def _discard_active_selection_gesture(self) -> None:
        self.selection_start_image = None
        self.selection_start_canvas = None
        self.selection_drag_current = None
        self.active_image_points = []
        self.active_canvas_points = []
        self.polygon_active = False
        if hasattr(self, "finish_polygon_button"):
            self.finish_polygon_button.configure(state="disabled")

    def _selection_mouse_down(self, event) -> str:
        if self.current_image is None:
            return "break"
        point = self._canvas_to_image_point(event.x, event.y)
        if point is None:
            return "break"

        if self.selection_tool.get() == "Polygonal Lasso":
            if not self.polygon_active:
                self.polygon_active = True
                self.active_image_points = []
                self.active_canvas_points = []
            self.active_image_points.append(point)
            self.active_canvas_points.append((event.x, event.y))
            self.finish_polygon_button.configure(
                state="normal" if len(self.active_image_points) >= 3 else "disabled"
            )
            self._redraw_preview()
            return "break"

        self._discard_active_selection_gesture()
        self.selection_start_image = point
        self.selection_start_canvas = (event.x, event.y)
        self.active_image_points = [point]
        self.active_canvas_points = [(event.x, event.y)]
        self.selection_drag_current = (event.x, event.y)
        return "break"

    def _selection_mouse_drag(self, event) -> str:
        if self.selection_tool.get() == "Polygonal Lasso" or self.selection_start_image is None:
            return "break"
        point = self._canvas_to_image_point(event.x, event.y)
        if point is None and self.preview_geometry is not None:
            ox, oy, dw, dh = self.preview_geometry
            point = self._canvas_to_image_point(
                min(max(event.x, ox), ox + dw - 1),
                min(max(event.y, oy), oy + dh - 1),
            )
        if point is None:
            return "break"
        self.selection_drag_current = (event.x, event.y)
        if self.selection_tool.get() == "Free-form Lasso":
            if (not self.active_canvas_points or
                    abs(event.x - self.active_canvas_points[-1][0]) +
                    abs(event.y - self.active_canvas_points[-1][1]) >= 2):
                self.active_image_points.append(point)
                self.active_canvas_points.append((event.x, event.y))
        self._redraw_preview()
        return "break"

    def _selection_mouse_up(self, event) -> str:
        tool = self.selection_tool.get()
        if tool == "Polygonal Lasso" or self.selection_start_image is None:
            return "break"
        end_point = self._canvas_to_image_point(event.x, event.y)
        if end_point is None and self.preview_geometry is not None:
            ox, oy, dw, dh = self.preview_geometry
            end_point = self._canvas_to_image_point(
                min(max(event.x, ox), ox + dw - 1),
                min(max(event.y, oy), oy + dh - 1),
            )
        if end_point is not None:
            if tool == "Rectangle":
                self._create_selection("Rectangle", [self.selection_start_image, end_point])
            else:
                if not self.active_image_points or self.active_image_points[-1] != end_point:
                    self.active_image_points.append(end_point)
                self._create_selection("Free-form Lasso", self.active_image_points)
        self._discard_active_selection_gesture()
        self._redraw_preview()
        return "break"

    def _selection_mouse_move(self, event) -> None:
        if self.selection_tool.get() == "Polygonal Lasso" and self.polygon_active:
            self._redraw_preview()
            if self.active_canvas_points:
                x, y = self.active_canvas_points[-1]
                self.preview_canvas.create_line(
                    x, y, event.x, event.y,
                    fill=self._theme_colors()["selection"], width=2, dash=(5, 3),
                )

    def _create_selection(self, tool_name: str, points: list[tuple[int, int]]) -> None:
        if Image is None or ImageDraw is None or self.current_image is None:
            return
        if len(points) < 2:
            self.image_status.set("The selection was too small. Please try again.")
            return

        mask = Image.new("L", self.current_image.size, 0)
        draw = ImageDraw.Draw(mask)
        if tool_name == "Rectangle":
            x1, y1 = points[0]
            x2, y2 = points[-1]
            left, right = sorted((x1, x2))
            top, bottom = sorted((y1, y2))
            if left == right or top == bottom:
                self.image_status.set("The rectangular selection is too small.")
                return
            draw.rectangle((left, top, right, bottom), fill=255)
        else:
            if len(points) < 3:
                self.image_status.set("A lasso selection needs at least three points.")
                return
            draw.polygon(points, fill=255)

        bounds = mask.getbbox()
        if bounds is None:
            self.image_status.set("The selection is empty. Please try again.")
            return
        self.selection_mask = mask
        selected_pixels = sum(mask.histogram()[1:])
        total_pixels = self.current_image.width * self.current_image.height
        selected_percent = selected_pixels / total_pixels * 100
        selection_width = bounds[2] - bounds[0]
        selection_height = bounds[3] - bounds[1]
        self.selection_summary.set(
            f"Selected area: {selection_width:,} × {selection_height:,} px "
            f"({selected_percent:.1f}% of source image)"
        )
        self.clear_selection_button.configure(state="normal")
        self._mark_output_settings_dirty()
        self.image_status.set(
            f"{tool_name} selection created. Output generation will use only the selected area."
        )
        self._redraw_preview()

    def finish_polygon_selection(self, _event=None) -> str:
        if not self.polygon_active:
            return "break"
        if len(self.active_image_points) >= 3:
            self._create_selection("Polygonal Lasso", list(self.active_image_points))
        else:
            self.image_status.set("Add at least three polygon points before finishing.")
        self._discard_active_selection_gesture()
        self._redraw_preview()
        return "break"

    def _finish_polygon_event(self, _event=None) -> str:
        if self.selection_tool.get() == "Polygonal Lasso":
            return self.finish_polygon_selection()
        return "break"

    def clear_selection(self) -> None:
        self.selection_mask = None
        self._discard_active_selection_gesture()
        self.selection_summary.set("No selection. The whole source image will be used.")
        self.clear_selection_button.configure(state="disabled")
        self._mark_output_settings_dirty()
        self.image_status.set("Selection cleared. The whole original image will be used.")
        self._redraw_preview()


        if not hasattr(self, "preview_canvas"):
            return
        canvas_width = max(1, self.preview_canvas.winfo_width())
        canvas_height = max(1, self.preview_canvas.winfo_height())
        self.preview_canvas.delete("all")

        if self.current_image is None or not PIL_AVAILABLE or ImageTk is None or Image is None:
            self._draw_preview_placeholder()
            return

        available_width = max(1, canvas_width - 36)
        available_height = max(1, canvas_height - 36)
        preview = self.current_image.copy()
        preview.thumbnail((available_width, available_height), Image.Resampling.LANCZOS)
        if preview.mode not in ("RGB", "RGBA"):
            if "transparency" in preview.info:
                preview = preview.convert("RGBA")
            else:
                preview = preview.convert("RGB")

        self.preview_photo = ImageTk.PhotoImage(preview)
        self.preview_canvas.create_image(
            canvas_width // 2,
            canvas_height // 2,
            image=self.preview_photo,
            anchor="center",
        )

    def clear_image(self) -> None:
        self.current_image = None
        self.current_image_path = None
        self.preview_photo = None
        self.output_image = None
        self.output_photo = None
        self.output_is_current = False
        self.selection_mask = None
        self._discard_active_selection_gesture()
        if hasattr(self, "selection_summary") and self.selection_summary is not None:
            self.selection_summary.set("No selection. The whole source image will be used.")
        if hasattr(self, "clear_selection_button"):
            self.clear_selection_button.configure(state="disabled")
        if hasattr(self, "save_output_button"):
            self.save_output_button.configure(state="disabled")
        for variable in self.image_info_vars.values():
            variable.set("—")
        self._draw_preview_placeholder()
        self._draw_output_placeholder()
        self.output_summary.set("No output preview generated yet.")
        if hasattr(self, "selection_summary") and self.selection_summary is not None:
            self.selection_summary.set("No selection. The whole source image will be used.")
        self.image_status.set(
            "Image cleared. The original source file remains unchanged."
            if self.drag_drop_enabled
            else "Image cleared. Choose Browse image to load another picture."
        )

    def _draw_output_placeholder(self) -> None:
        if not hasattr(self, "output_canvas"):
            return
        self.output_canvas.delete("all")
        self.output_canvas.create_text(
            max(1, self.output_canvas.winfo_width() // 2),
            max(1, self.output_canvas.winfo_height() // 2),
            text="Your processed image will appear here\n\nChoose output settings and generate a preview",
            fill="#d5deeb",
            font=("Segoe UI", 13),
            justify="center",
        )

    def _redraw_output_preview(self, _event=None) -> None:
        if not hasattr(self, "output_canvas"):
            return
        canvas_width = max(1, self.output_canvas.winfo_width())
        canvas_height = max(1, self.output_canvas.winfo_height())
        self.output_canvas.delete("all")

        if self.output_image is None or not PIL_AVAILABLE or ImageTk is None or Image is None:
            self._draw_output_placeholder()
            return

        preview = self.output_image.copy()
        preview.thumbnail((max(1, canvas_width - 36), max(1, canvas_height - 36)), Image.Resampling.LANCZOS)
        if preview.mode not in ("RGB", "RGBA"):
            preview = preview.convert("RGBA" if "A" in preview.getbands() else "RGB")
        self.output_photo = ImageTk.PhotoImage(preview)
        self.output_canvas.create_image(
            canvas_width // 2, canvas_height // 2,
            image=self.output_photo, anchor="center",
        )

    def _toggle_output_size_mode(self, _event=None) -> None:
        mode = self.output_size_mode.get()
        mp_state = "normal" if mode == "Target megapixels" else "disabled"
        dimensions_state = "disabled" if mode == "Target megapixels" else "normal"
        ratio_state = "readonly" if mode == "Target megapixels" else "disabled"
        self.output_mp_entry.configure(state=mp_state)
        self.output_width_entry.configure(state=dimensions_state)
        self.output_height_entry.configure(state=dimensions_state)
        self.output_ratio_combo.configure(state=ratio_state)
        self._toggle_output_custom_ratio()
        self._mark_output_settings_dirty()

    def _on_output_ratio_selected(self, _event=None) -> None:
        self._toggle_output_custom_ratio()
        self._mark_output_settings_dirty()

    def _toggle_output_custom_ratio(self, _event=None) -> None:
        enabled = (
            self.output_size_mode.get() == "Target megapixels"
            and self.output_ratio.get() == "Custom"
        )
        self.output_custom_ratio_entry.configure(
            state="normal" if enabled else "disabled"
        )

    def _mark_output_settings_dirty(self, _event=None) -> None:
        if self.output_image is not None:
            self.output_is_current = False
            self.save_output_button.configure(state="disabled")
            self.output_summary.set(
                "Settings changed. The displayed preview is the previous result; generate a new preview to update it."
            )

    def _get_image_output_dimensions(self) -> tuple[int, int]:
        divisor_text = self.output_divisibility.get()
        divisor = 1 if divisor_text == "None" else int(divisor_text)

        if self.output_size_mode.get() == "Target megapixels":
            ratio_text = (
                self.output_custom_ratio.get()
                if self.output_ratio.get() == "Custom"
                else self.output_ratio.get()
            )
            ratio_width, ratio_height = parse_ratio(ratio_text)
        else:
            ratio_width, ratio_height = 1, 1

        return calculate_image_output_dimensions(
            self.output_size_mode.get(),
            self.output_target_megapixels.get(),
            self.output_target_width.get(),
            self.output_target_height.get(),
            ratio_width,
            ratio_height,
            divisor,
        )

    def generate_output_preview(self) -> None:
        if self.current_image is None:
            messagebox.showwarning(
                "No source image",
                "Load an image before generating an output preview.",
            )
            return
        if not PIL_AVAILABLE or Image is None:
            messagebox.showerror(
                "Image support unavailable",
                "Pillow is required for image processing. Use the packaged Windows executable.",
            )
            return

        try:
            width, height = self._get_image_output_dimensions()
            result = create_image_output(
                self.current_image, width, height, self.output_fit_mode.get(),
                selection_mask=self.selection_mask,
            )
        except (ValueError, RuntimeError, OSError) as error:
            messagebox.showerror("Could not generate preview", str(error))
            return
        except Exception as error:
            messagebox.showerror(
                "Could not generate preview",
                f"An unexpected image-processing error occurred.\n\n{error}",
            )
            return

        self.output_image = result
        self.output_is_current = True
        self.save_output_button.configure(state="normal")
        self._redraw_output_preview()
        actual_pixels = width * height
        actual_mp = actual_pixels / 1_000_000
        ratio = Fraction(width, height)
        selection_note = " • selection applied" if self.selection_mask is not None else ""
        self.output_summary.set(
            f"{width:,} × {height:,} px  •  {actual_mp:.3f} MP  •  "
            f"{ratio.numerator}:{ratio.denominator}  •  {self.output_fit_mode.get()}{selection_note}"
        )
        self.image_status.set(
            "Output preview generated in memory. The original image file has not been changed."
        )

    def save_output_image(self) -> None:
        if self.output_image is None or not self.output_is_current:
            messagebox.showwarning(
                "No current output",
                "Generate an output preview with the current settings before saving.",
            )
            return

        extension = ".png" if self.output_format.get() == "PNG" else ".jpg"
        initial_name = f"prepared_image{extension}"
        initial_dir = None
        if self.current_image_path is not None:
            initial_name = f"{self.current_image_path.stem}_prepared{extension}"
            initial_dir = str(self.current_image_path.parent)

        selected_path = filedialog.asksaveasfilename(
            title="Save prepared image",
            initialdir=initial_dir,
            initialfile=initial_name,
            defaultextension=extension,
            filetypes=IMAGE_OUTPUT_FILE_TYPES,
        )
        if not selected_path:
            return

        destination = Path(selected_path).expanduser()
        suffix = destination.suffix.lower()
        if not suffix:
            destination = destination.with_suffix(".png")
            suffix = ".png"
        if suffix not in (".png", ".jpg", ".jpeg"):
            messagebox.showerror(
                "Unsupported output format",
                "Please save the prepared image as PNG or JPEG.",
            )
            return

        try:
            resolved_destination = destination.resolve()
            if self.current_image_path is not None and (
                resolved_destination == self.current_image_path.resolve()
            ):
                messagebox.showwarning(
                    "Original image protected",
                    "Choose a different filename. The original source image will never be overwritten.",
                )
                return
        except OSError:
            resolved_destination = destination

        if destination.exists():
            if not messagebox.askyesno(
                "Replace existing file?",
                f"The following file already exists:\n\n{destination}\n\nDo you want to replace it?",
            ):
                return

        try:
            image_to_save = self.output_image
            if suffix in (".jpg", ".jpeg"):
                if image_to_save.mode == "RGBA":
                    background = Image.new("RGB", image_to_save.size, (255, 255, 255))
                    background.paste(image_to_save, mask=image_to_save.getchannel("A"))
                    image_to_save = background
                elif image_to_save.mode not in ("RGB", "L"):
                    image_to_save = image_to_save.convert("RGB")
                image_to_save.save(
                    destination, format="JPEG", quality=95, subsampling=0, optimize=True
                )
            else:
                if image_to_save.mode not in ("RGB", "RGBA", "L", "P"):
                    image_to_save = image_to_save.convert("RGB")
                image_to_save.save(destination, format="PNG", optimize=True)
        except (OSError, ValueError) as error:
            messagebox.showerror(
                "Could not save image",
                f"The prepared image could not be saved.\n\n{error}",
            )
            return

        self.image_status.set(
            f"Saved prepared image: {destination}. The original source file remains unchanged."
        )
        messagebox.showinfo(
            "Image saved",
            f"Your prepared image was saved successfully:\n\n{destination}",
        )

    def reset_output_settings(self) -> None:
        self.output_size_mode.set("Target megapixels")
        self.output_target_megapixels.set("1.2")
        self.output_target_width.set("1024")
        self.output_target_height.set("1024")
        self.output_ratio.set("16:9")
        self.output_custom_ratio.set("5:4")
        self.output_divisibility.set("32")
        self.output_fit_mode.set("Crop to fit")
        self._toggle_output_size_mode()
        self._mark_output_settings_dirty()

    # ------------------------------------------------------------------
    # Existing calculator operations.
    # ------------------------------------------------------------------
    def _toggle_custom_ratio(self, _event=None) -> None:
        state = "normal" if self.target_ratio.get() == "Custom" else "disabled"
        self.custom_ratio_entry.configure(state=state)
        self.calculate()

    def _get_target_ratio(self) -> tuple[int, int]:
        value = (
            self.custom_target_ratio.get()
            if self.target_ratio.get() == "Custom"
            else self.target_ratio.get()
        )
        return parse_ratio(value)

    def calculate(self) -> None:
        try:
            mp_text = self.target_megapixels.get().strip().replace(",", ".")
            target_mp = float(mp_text)
            if not math.isfinite(target_mp) or target_mp <= 0:
                raise ValueError("Target megapixels must be greater than zero.")
            if target_mp > 1000:
                raise ValueError("Please enter a target size of 1000 MP or less.")

            ratio_w, ratio_h = self._get_target_ratio()
            divisor = int(self.divisibility.get())
            width, height = calculate_resolution(target_mp, ratio_w, ratio_h, divisor)
        except ValueError as error:
            self.result_width = 0
            self.result_height = 0
            self.target_pixels = 0
            self.result_value.configure(text="—")
            self.actual_mp_value.configure(text="Actual size: —")
            self.ratio_value.configure(text="Aspect ratio: —")
            self.divisibility_value.configure(text="Divisibility: —")
            self.difference_value.configure(text="Difference from target: —")
            self.status_value.configure(text=str(error))
            return

        target_pixels = target_mp * 1_000_000
        result_pixels = width * height
        actual_mp = result_pixels / 1_000_000
        difference_mp = actual_mp - target_mp
        actual_ratio = Fraction(width, height)

        self.result_width = width
        self.result_height = height
        self.target_pixels = target_pixels

        self.result_value.configure(text=f"{width:,} × {height:,}")
        self.actual_mp_value.configure(
            text=f"Actual size: {result_pixels:,} pixels  ({actual_mp:.4f} MP)"
        )
        self.ratio_value.configure(
            text=(
                f"Aspect ratio: {width / height:.5f}:1  "
                f"(requested {ratio_w}:{ratio_h}; actual {actual_ratio.numerator}:{actual_ratio.denominator})"
            )
        )
        self.divisibility_value.configure(
            text=f"Divisibility: width and height are both divisible by {divisor}"
        )
        self.difference_value.configure(
            text=f"Difference from target: {difference_mp:+.4f} MP ({difference_mp / target_mp * 100:+.2f}%)"
        )
        self.status_value.configure(
            text=f"Target: {target_mp:.4f} MP  •  Selected divisor: {divisor}"
        )

    def copy_result(self) -> None:
        if not self.result_width or not self.result_height:
            messagebox.showwarning("Nothing to copy", "Please enter valid settings first.")
            return
        value = f"{self.result_width}x{self.result_height}"
        self.root.clipboard_clear()
        self.root.clipboard_append(value)
        self.status_value.configure(text=f"Copied {value} to clipboard.")

    def reset(self) -> None:
        self.target_megapixels.set("1.2")
        self.target_ratio.set("16:9")
        self.custom_target_ratio.set("5:4")
        self.divisibility.set("32")
        self.custom_ratio_entry.configure(state="disabled")
        self.calculate()


def main() -> None:
    root, drag_drop_enabled = build_root()
    PixelCalculatorApp(root, drag_drop_enabled=drag_drop_enabled)
    root.mainloop()


if __name__ == "__main__":
    main()
