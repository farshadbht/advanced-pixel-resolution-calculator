# Advanced Pixel Resolution Calculator

A lightweight, offline Windows desktop utility for planning image dimensions and preparing reference images for image-generation workflows.

## Current features (v0.5.0)

### Resolution Calculator

- Enter a target megapixel size (MP)
- Popular aspect-ratio presets, including landscape, portrait, square, and ultrawide formats
- Custom aspect-ratio input
- Choose dimension divisibility: 8, 16, 32, or 64
- Calculates width and height as multiples of the selected divisor
- Finds a practical resolution close to the requested megapixels while keeping the aspect ratio close
- Shows actual pixel count, actual megapixels, and the difference from the target
- Copy calculated resolution to the clipboard
- Reset controls to defaults

### Main application interface

- Two clear workspace buttons: **Resolution Calculator** and **Image Preparation**
- Light and dark themes
- Sun/moon button at the top-right of the main window switches the theme immediately
- Theme applies consistently to the main interface, controls, selection tools, and image preview backgrounds

### Image Preparation — Stage 1: Load and inspect

- Open an image with the Browse image button
- Drag and drop an image into the original preview area on the packaged Windows build
- Show filename, resolution, megapixels, file size, format, aspect ratio, color mode, frame count, DPI (when present), and file location
- Clear the currently loaded image
- Supports common PNG, JPEG, WebP, BMP, TIFF, and GIF files (depending on installed Pillow format support)
- Applies EXIF orientation for correct viewing
- Never overwrites or changes the original image file

### Image Preparation — Stage 2: Resolution and aspect-ratio processing

- Preview the original and processed image side by side
- Choose a target megapixel size with a preset or custom aspect ratio
- Or enter exact output width and height
- Optionally make output dimensions divisible by 8, 16, 32, or 64, or choose no forced divisibility
- Choose one of three fitting methods:
  - **Crop to fit:** center-crops excess edges to fill the requested dimensions
  - **Fit inside:** preserves the entire image and centers it on a white or transparent canvas
  - **Stretch:** fills the requested dimensions and may distort the image
- Generate an output preview in memory and see its actual dimensions and megapixels
- Save the prepared result as PNG or JPEG
- Transparent pixels are retained in PNG; for JPEG, transparent areas are composited onto white
- The application prevents saving over the currently loaded original file
- Output generation is limited to 100 MP as a memory-safety guard
- Processing uses a high-quality Lanczos resize
- The loaded original image and original file remain unchanged

### Image Preparation — Stage 3: Selection tools

- **Rectangular Marquee:** press and drag a rectangle over the original image
- **Free-form Lasso:** press and drag to outline an irregular area
- **Polygonal Lasso:** click to add corner points, then use Finish polygon, right-click, or double-click to close the selection
- Selected regions are highlighted with a translucent overlay
- Selection size and approximate percentage of the source image are displayed
- Clear selection to return to using the full image
- Output generation uses the selected region's bounding area and selection mask
- Pixels outside an irregular selection become transparent in PNG output; JPEG composites them onto white
- Selection coordinates map to the original image dimensions, not the scaled preview
- The original image file remains unchanged

The selection tools currently support one active selection at a time. Adding to/subtracting from selections, selection inversion, feathering, the eraser, and image enhancement are planned for later stages.

## Technology and dependencies

- Python 3.13 and Tkinter for the desktop interface
- Pillow for image reading, drawing masks, resizing, and preview rendering
- tkinterdnd2 for native file drag-and-drop
- PyInstaller for creating the Windows executable
- Python unittest for automated image-processing tests

The Windows GitHub Actions build installs Pillow and tkinterdnd2 on the hosted build runner, runs the image-processing unit tests, and then bundles the application into a one-file executable. No packages need to be installed into your local Python or ComfyUI environment to use the packaged executable.

For running the source code directly, install the packages listed in `requirements-build.txt` in a separate Python environment. Do not install them into an existing ComfyUI environment.

## Build and tests

The repository's GitHub Actions workflow builds a one-file Windows executable when `main.py`, `requirements-build.txt`, the tests, or the workflow changes, or when manually triggered.

Run the image-processing tests locally in an isolated environment with:

```powershell
python -m unittest discover -s tests -v
```

The automated workflow runs these tests before creating the Windows executable.

## License

This project is licensed under the MIT License. See [LICENSE](LICENSE).
