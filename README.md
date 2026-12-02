# Advanced Pixel Resolution Calculator

A lightweight, offline Windows desktop utility for finding image dimensions from a target megapixel size, aspect ratio, and required dimension divisibility.

## Features

- Enter a target megapixel size (MP)
- Popular aspect-ratio presets, including landscape, portrait, square, and ultrawide formats
- Custom aspect-ratio input
- Choose dimension divisibility: 8, 16, 32, or 64
- Calculates width and height as multiples of the selected divisor
- Finds a practical resolution close to the requested megapixels while keeping the aspect ratio close
- Shows actual pixel count, actual megapixels, and the difference from the target
- Copy calculated resolution to the clipboard
- Reset controls to defaults
- Runs offline and does not upload or modify image files

## Technology

Python with Tkinter. The core calculator requires no third-party runtime packages.

## License

This project is licensed under the MIT License. See [LICENSE](LICENSE).
