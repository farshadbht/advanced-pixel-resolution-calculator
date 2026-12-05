# Advanced Pixel Resolution Calculator

A lightweight, offline Windows desktop utility for planning image dimensions and preparing reference images for image-generation workflows.

## Current features (v0.6.0)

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
- Light and dark themes with a sun/moon switch in the main header
- Theme applies consistently to the main interface, controls, selection tools, metadata panel, and preview backgrounds

### Image Preparation — responsive layout and source inspection

- Original-image toolbar controls remain within their panel at smaller window sizes
- Image metadata is displayed in a vertically scrollable panel; long filenames and file paths wrap instead of being clipped
- Browse for images or drag and drop into the original image preview on the packaged Windows build
- Show filename, resolution, megapixels, file size, format, aspect ratio, color mode, frame count, DPI (when present), and file location
- Clear the currently loaded image
- Supports common PNG, JPEG, WebP, BMP, TIFF, and GIF files (depending on installed Pillow format support)
- Applies EXIF orientation for correct viewing
- Original image is never overwritten or changed

### Original-image zoom

- Zoom in and out with the **+** and **−** buttons
- Use the mouse wheel over the original-image preview to zoom
- **Fit** restores the image to the preview area
- Horizontal and vertical scrollbars let you navigate an enlarged image
- Selection coordinates continue to map to the original image pixels at any zoom level

### Workflow A — Resolution Change

- Load an image and use the shared output settings to choose target megapixels or exact dimensions
- Select a preset or custom aspect ratio and optional divisibility (8, 16, 32, 64, or none)
- Choose Crop to fit, Fit inside, or Stretch
- Generate a side-by-side output preview and save as PNG or JPEG
- This mode does not expose selection or canvas-editing tools; it always processes the whole source image

### Workflow B — Canvas Editing

1. Choose the output canvas size using target megapixels or exact dimensions, aspect ratio, and optional divisibility
2. Choose a **Transparent** or **White** canvas background
3. Create the blank output canvas; it appears in the Output preview
4. Select an area in the Original image panel using one of the selection tools
5. Press **Import selection** to place the selected part on the output canvas
6. Edit the imported object and add pen strokes, then save the result

Canvas editing features:

- Rectangular Marquee, Free-form Lasso, and Polygonal Lasso selection tools
- Translucent selection overlay and selection-size information
- Import selection as a separate transparent image layer
- Move the imported object by dragging it in the Output preview
- Scale the object up or down with dedicated buttons
- Rotate the object in 15-degree steps
- Erase from the imported object's alpha layer with a configurable brush size
- Draw simple black pen strokes on a separate drawing layer
- Remove the imported object or clear the pen layer independently
- Transparent PNG output or white-background output; JPEG output is flattened onto white
- Canvas Editing is limited to 20 MP to keep editable layers responsive
- The source image remains unchanged

Canvas Editing currently supports one imported object at a time. Multi-object layers, selection add/subtract/invert, feathering, undo/redo, and advanced pen controls are future enhancements.

### Earlier image-processing features retained

- Lanczos resizing
- Crop to fit: center-crops excess edges to fill the requested dimensions
- Fit inside: preserves the entire image and centers it on a white or transparent canvas
- Stretch: fills the requested dimensions and may distort the image
- Output generation for Resolution Change is limited to 100 MP as a memory-safety guard
- Original source files are protected from accidental overwrite

## Technology and dependencies

- Python 3.13 and Tkinter for the desktop interface
- Pillow for image reading, drawing masks, resizing, layer editing, and preview rendering
- tkinterdnd2 for native file drag-and-drop
- PyInstaller for creating the Windows executable
- Python unittest for automated tests

The Windows GitHub Actions build installs Pillow and tkinterdnd2 on the hosted build runner, runs the image-processing and interface smoke tests, and then bundles the application into a one-file executable. No packages need to be installed into your local Python or ComfyUI environment to use the packaged executable.

For running the source code directly, install the packages listed in `requirements-build.txt` in a separate Python environment. Do not install them into an existing ComfyUI environment.

## Build and tests

The repository's GitHub Actions workflow builds a one-file Windows executable when `main.py`, `requirements-build.txt`, the tests, or the workflow changes, or when manually triggered.

Run the tests in an isolated environment with:

```powershell
python -m unittest discover -s tests -v
```

The automated workflow runs these tests before creating the Windows executable.

## License

This project is licensed under the MIT License. See [LICENSE](LICENSE).
