# Advanced Pixel Resolution Calculator

A lightweight, offline Windows desktop utility for planning image dimensions and preparing reference images for image-generation workflows.

## Current features (v0.3.0)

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

### Image Editor — Stage 1

- Open an image with the Browse image button
- Drag and drop an image into the preview area on the packaged Windows build
- Display a scaled preview while keeping the decoded source image at its original dimensions in memory
- Show filename, resolution, megapixels, file size, format, aspect ratio, color mode, frame count, DPI (when present), and file location
- Clear the currently loaded image
- Supports common PNG, JPEG, WebP, BMP, TIFF, and GIF files (depending on the installed Pillow format support)
- Applies EXIF orientation for correct viewing
- Never overwrites or changes the original image file

The Image Editor is being developed in stages. Stage 1 only loads, previews, and reports image information. Cropping, selections, resizing, erasing, image enhancement, and exporting are not included yet.

## Technology and dependencies

- Python 3.13 and Tkinter for the desktop interface
- Pillow for image reading and preview rendering
- tkinterdnd2 for native file drag-and-drop
- PyInstaller for creating the Windows executable

The Windows GitHub Actions build installs Pillow and tkinterdnd2 on the hosted build runner and bundles them into the executable. No packages need to be installed into your local Python or ComfyUI environment to use the packaged executable.

For running the source code directly, install the packages listed in `requirements-build.txt` in a separate Python environment. Do not install them into an existing ComfyUI environment.

## Build

The repository's GitHub Actions workflow builds a one-file Windows executable when `main.py` or the workflow changes, or when manually triggered. It uses a GitHub-hosted Windows runner.

## License

This project is licensed under the MIT License. See [LICENSE](LICENSE).
