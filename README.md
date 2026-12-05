# Advanced Pixel Resolution Calculator

A lightweight, offline Windows desktop utility for planning image dimensions and preparing reference images for image-generation workflows.

## Current features (v0.4.1)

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

### Image Editor — Stage 1: Load and inspect

- Open an image with the Browse image button
- Drag and drop an image into the original preview area on the packaged Windows build
- Show filename, resolution, megapixels, file size, format, aspect ratio, color mode, frame count, DPI (when present), and file location
- Clear the currently loaded image
- Supports common PNG, JPEG, WebP, BMP, TIFF, and GIF files (depending on installed Pillow format support)
- Applies EXIF orientation for correct viewing
- Never overwrites or changes the original image file

### Image Editor — Stage 2: Resolution and aspect-ratio processing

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

Selection tools, free-form/polygonal lasso, erasing, and image enhancement will be added in later stages. Stage 2 includes basic single-image PNG/JPEG saving; more advanced export controls can be added later.

## Technology and dependencies

- Python 3.13 and Tkinter for the desktop interface
- Pillow for image reading, resizing, and preview rendering
- tkinterdnd2 for native file drag-and-drop
- PyInstaller for creating the Windows executable

The Windows GitHub Actions build installs Pillow and tkinterdnd2 on the hosted build runner and bundles them into the executable. No packages need to be installed into your local Python or ComfyUI environment to use the packaged executable.

For running the source code directly, install the packages listed in `requirements-build.txt` in a separate Python environment. Do not install them into an existing ComfyUI environment.

## Build

The repository's GitHub Actions workflow builds a one-file Windows executable when `main.py` or the workflow changes, or when manually triggered. It uses a GitHub-hosted Windows runner.

## License

This project is licensed under the MIT License. See [LICENSE](LICENSE).
