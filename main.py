"""
Advanced Pixel Resolution Calculator
A lightweight, offline Windows desktop utility.
"""

from __future__ import annotations

import math
import tkinter as tk
from fractions import Fraction
from tkinter import messagebox, ttk


APP_TITLE = "Advanced Pixel Resolution Calculator"
APP_VERSION = "0.2.0"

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
    """Find divisible dimensions close to the target MP and requested ratio.

    Candidate dimensions are multiples of divisor. The scoring balances
    megapixel error with relative aspect-ratio error, favoring a practical
    resolution close to the requested pixel count without badly distorting
    the selected ratio.
    """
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

    # Explore nearby width multiples and the nearest height multiples.
    # This is fast, even for large target sizes, and handles custom ratios.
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

            # MP accuracy is the main goal; ratio accuracy is a secondary
            # penalty that discourages noticeably distorted dimensions.
            score = pixel_error + 0.5 * ratio_error

            if score < best_score:
                best_score = score
                best_dimensions = (width, height)

    return best_dimensions


class PixelCalculatorApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title(f"{APP_TITLE}  |  v{APP_VERSION}")
        self.root.geometry("760x690")
        self.root.minsize(680, 650)
        self.root.configure(bg="#f3f5f8")

        self.target_megapixels = tk.StringVar(value="1.2")
        self.target_ratio = tk.StringVar(value="16:9")
        self.custom_target_ratio = tk.StringVar(value="5:4")
        self.divisibility = tk.StringVar(value="32")

        self.result_width = 0
        self.result_height = 0
        self.target_pixels = 0

        self._configure_style()
        self._build_interface()
        self.calculate()

    def _configure_style(self) -> None:
        style = ttk.Style()
        style.theme_use("clam")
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

    def _build_interface(self) -> None:
        outer = ttk.Frame(self.root, padding=24)
        outer.pack(fill="both", expand=True)

        ttk.Label(outer, text="Advanced Pixel Resolution Calculator", style="Title.TLabel").pack(anchor="w")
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
    root = tk.Tk()
    PixelCalculatorApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
