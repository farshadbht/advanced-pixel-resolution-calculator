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
    from PIL import Image, ImageOps, ImageTk, UnidentifiedImageError

    PIL_AVAILABLE = True
except ImportError:  # Keep the original calculator usable without Pillow.
    Image = ImageOps = ImageTk = None  # type: ignore[assignment]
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
APP_VERSION = "0.3.0"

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
    if divisor not in (8, 16, 32, 64):
        raise ValueError("Choose divisibility by 8, 16, 32, or 64.")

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
        self.root.title(f"{APP_TITLE}  |  v{APP_VERSION}")
        self.root.geometry("1120x760")
        self.root.minsize(900, 650)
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
        self.image_info_vars: dict[str, tk.StringVar] = {}

        self._configure_style()
        self._build_interface()
        self.calculate()

    def _configure_style(self) -> None:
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
        toolbar.pack(fill="x", pady=(0, 12))
        ttk.Button(
            toolbar, text="Browse image…", style="Accent.TButton", command=self.browse_image
        ).pack(side="left")
        ttk.Button(toolbar, text="Clear image", command=self.clear_image).pack(
            side="left", padx=(8, 0)
        )
        ttk.Label(
            toolbar,
            text="Stage 1: load, preview and inspect an image",
            style="Subtitle.TLabel",
        ).pack(side="right", padx=(8, 0))

        content = ttk.Frame(outer)
        content.pack(fill="both", expand=True)
        content.columnconfigure(0, weight=1)
        content.columnconfigure(1, weight=0)
        content.rowconfigure(0, weight=1)

        preview_card = ttk.LabelFrame(content, text="Image preview", padding=10)
        preview_card.grid(row=0, column=0, sticky="nsew", padx=(0, 12))
        preview_card.rowconfigure(0, weight=1)
        preview_card.columnconfigure(0, weight=1)

        self.preview_canvas = tk.Canvas(
            preview_card,
            background="#202b3b",
            highlightthickness=0,
            width=680,
            height=500,
        )
        self.preview_canvas.grid(row=0, column=0, sticky="nsew")
        self.preview_canvas.bind("<Configure>", self._redraw_preview)
        self._draw_preview_placeholder()

        info_card = ttk.LabelFrame(content, text="Image information", padding=14)
        info_card.grid(row=0, column=1, sticky="nsew")
        info_card.configure(width=300)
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
                row=row * 2, column=0, sticky="w", pady=(5 if row else 0, 1)
            )
            variable = tk.StringVar(value="—")
            self.image_info_vars[key] = variable
            value_label = ttk.Label(
                info_card,
                textvariable=variable,
                style="Card.TLabel",
                wraplength=260,
                justify="left",
            )
            value_label.grid(row=row * 2 + 1, column=0, sticky="ew", pady=(0, 3))

        self.image_status = tk.StringVar(
            value=(
                "Drag an image into the preview area, or choose Browse image."
                if self.drag_drop_enabled
                else "Choose Browse image to load a picture."
            )
        )
        ttk.Label(
            outer,
            textvariable=self.image_status,
            style="Subtitle.TLabel",
            wraplength=900,
        ).pack(anchor="w", pady=(10, 0))

        if self.drag_drop_enabled:
            self._register_drop_target(self.preview_canvas)
            self._register_drop_target(preview_card)

        if not PIL_AVAILABLE:
            self.image_status.set(
                "Image preview needs Pillow. The calculator still works; use the packaged Windows build for the Image Editor."
            )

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
        for variable in self.image_info_vars.values():
            variable.set("—")
        self._draw_preview_placeholder()
        self.image_status.set(
            "Image cleared. The original source file remains unchanged."
            if self.drag_drop_enabled
            else "Image cleared. Choose Browse image to load another picture."
        )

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
