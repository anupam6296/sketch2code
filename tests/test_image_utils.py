import io
import pytest
from PIL import Image
from app.image_utils import process_sketch_image

def test_image_resizing_and_conversion():
    # Create dummy 2000x1500 red image
    img = Image.new("RGB", (2000, 1500), color="red")
    buffer = io.BytesIO()
    img.save(buffer, format="JPEG")
    raw_bytes = buffer.getvalue()

    processed_img, b64_str, jpeg_bytes = process_sketch_image(raw_bytes, max_dim=1024)

    assert processed_img.size[0] == 1024
    assert processed_img.size[1] == 768
    assert len(b64_str) > 0
    assert len(jpeg_bytes) > 0

def test_grayscale_sketch_processing():
    # Create dummy grayscale image
    img = Image.new("L", (800, 600), color=200)
    buffer = io.BytesIO()
    img.save(buffer, format="PNG")
    raw_bytes = buffer.getvalue()

    processed_img, b64_str, jpeg_bytes = process_sketch_image(raw_bytes, enhance_contrast=True, sharpen=True)

    assert processed_img.mode == "RGB"
    assert processed_img.size == (800, 600)
