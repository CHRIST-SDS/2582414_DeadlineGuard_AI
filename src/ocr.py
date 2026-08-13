"""
OCR module — converts scanned/photo notices (jpg, png) into raw text.
"""
import os
import pytesseract
from PIL import Image

_WINDOWS_DEFAULT_PATHS = [
    r"C:\Program Files\Tesseract-OCR\tesseract.exe",
    r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
]
for _path in _WINDOWS_DEFAULT_PATHS:
    if os.path.exists(_path):
        pytesseract.pytesseract.tesseract_cmd = _path
        break


def image_to_text(image_path: str) -> str:
    try:
        img = Image.open(image_path)
        text = pytesseract.image_to_string(img)
        return text.strip()
    except Exception as e:
        print(f"  OCR failed on {image_path}: {e}")
        return ""


if __name__ == "__main__":
    import sys
    if len(sys.argv) < 2:
        print("Usage: python ocr.py <path_to_image>")
    else:
        result = image_to_text(sys.argv[1])
        print("--- Extracted text ---")
        print(result if result else "(no text found)")
