import tkinter as tk
import unittest

from PIL import Image, ImageDraw

from main import (
    calculate_image_output_dimensions,
    create_image_output,
    PixelCalculatorApp,
)


class ImageProcessingTests(unittest.TestCase):
    def setUp(self):
        self.source = Image.new("RGB", (100, 80), (180, 90, 40))

    def test_crop_fit_returns_requested_dimensions(self):
        result = create_image_output(self.source, 64, 64, "Crop to fit")
        self.assertEqual(result.size, (64, 64))

    def test_fit_inside_preserves_full_source_with_canvas(self):
        result = create_image_output(self.source, 100, 100, "Fit inside")
        self.assertEqual(result.size, (100, 100))
        # Source is 5:4, so a square canvas receives top/bottom padding.
        self.assertEqual(result.getpixel((50, 0)), (255, 255, 255))

    def test_stretch_returns_requested_dimensions(self):
        result = create_image_output(self.source, 120, 72, "Stretch")
        self.assertEqual(result.size, (120, 72))

    def test_selection_mask_crops_to_selection_and_keeps_transparent_outside(self):
        mask = Image.new("L", self.source.size, 0)
        draw = ImageDraw.Draw(mask)
        draw.polygon([(10, 10), (70, 10), (10, 70)], fill=255)

        result = create_image_output(
            self.source, 64, 64, "Fit inside", selection_mask=mask
        )
        self.assertEqual(result.size, (64, 64))
        self.assertEqual(result.mode, "RGBA")
        self.assertGreater(result.getpixel((5, 5))[3], 200)
        self.assertEqual(result.getpixel((60, 60))[3], 0)

    def test_selection_mask_does_not_modify_original(self):
        original_pixel = self.source.getpixel((20, 20))
        mask = Image.new("L", self.source.size, 0)
        ImageDraw.Draw(mask).rectangle((10, 10, 40, 40), fill=255)
        create_image_output(self.source, 64, 64, "Stretch", selection_mask=mask)
        self.assertEqual(self.source.getpixel((20, 20)), original_pixel)
        self.assertEqual(self.source.size, (100, 80))

    def test_empty_selection_is_rejected(self):
        mask = Image.new("L", self.source.size, 0)
        with self.assertRaises(ValueError):
            create_image_output(self.source, 64, 64, "Fit inside", selection_mask=mask)

    def test_selection_mask_size_must_match_source(self):
        mask = Image.new("L", (20, 20), 255)
        with self.assertRaises(ValueError):
            create_image_output(self.source, 64, 64, "Fit inside", selection_mask=mask)

    def test_exact_dimensions_can_be_left_unconstrained(self):
        size = calculate_image_output_dimensions(
            "Exact dimensions", "1.2", "1000", "800", 1, 1, 1
        )
        self.assertEqual(size, (1000, 800))

    def test_exact_dimensions_can_snap_to_divisibility(self):
        width, height = calculate_image_output_dimensions(
            "Exact dimensions", "1.2", "1000", "800", 1, 1, 32
        )
        self.assertEqual(width % 32, 0)
        self.assertEqual(height % 32, 0)

    def test_megapixel_dimensions_obey_divisibility(self):
        width, height = calculate_image_output_dimensions(
            "Target megapixels", "1.2", "1000", "800", 16, 9, 32
        )
        self.assertLess(abs(width * height - 1_200_000), 100_000)
        self.assertEqual(width % 32, 0)
        self.assertEqual(height % 32, 0)


class MainWindowSmokeTests(unittest.TestCase):
    def setUp(self):
        self.root = tk.Tk()
        self.root.withdraw()
        self.app = PixelCalculatorApp(self.root, drag_drop_enabled=False)
        self.root.update_idletasks()

    def tearDown(self):
        self.root.destroy()

    def test_theme_switch_and_workspace_navigation(self):
        self.assertEqual(self.app.theme_mode, "light")
        self.assertEqual(self.app.theme_button.cget("text"), "☾")

        self.app.toggle_theme()
        self.assertEqual(self.app.theme_mode, "dark")
        self.assertEqual(self.app.theme_button.cget("text"), "☀")

        self.app._show_view("image")
        self.assertEqual(self.app.active_view, "image")
        self.assertEqual(self.app.image_tab.winfo_manager(), "pack")

        self.app._show_view("calculator")
        self.assertEqual(self.app.active_view, "calculator")
        self.assertEqual(self.app.calculator_tab.winfo_manager(), "pack")

    def test_selection_controls_initialize_and_create_masks(self):
        self.assertIsInstance(self.app.selection_summary, tk.StringVar)
        self.assertEqual(
            set(self.app.selection_tool_buttons),
            {"Rectangle", "Free-form Lasso", "Polygonal Lasso"},
        )

        self.app.current_image = Image.new("RGB", (100, 80), (120, 80, 40))
        self.app._create_selection("Rectangle", [(10, 10), (50, 40)])
        self.assertEqual(self.app.selection_mask.getbbox(), (10, 10, 51, 41))

        self.app._create_selection(
            "Free-form Lasso", [(10, 10), (70, 10), (40, 60), (10, 10)]
        )
        self.assertIsNotNone(self.app.selection_mask.getbbox())

        self.app._create_selection(
            "Polygonal Lasso", [(20, 10), (80, 20), (50, 70)]
        )
        self.assertIsNotNone(self.app.selection_mask.getbbox())

        self.app.clear_selection()
        self.assertIsNone(self.app.selection_mask)


if __name__ == "__main__":
    unittest.main()
