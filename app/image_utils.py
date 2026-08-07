import io
import base64
import numpy as np
from PIL import Image, ImageEnhance, ImageFilter
import cv2
from app.config import settings

def decode_image_bytes(image_input: bytes | str) -> Image.Image:
    """Decode raw bytes or base64 data URL into PIL Image."""
    if isinstance(image_input, str):
        if image_input.startswith("data:image"):
            # Strip data URL header e.g. "data:image/png;base64,"
            image_input = image_input.split(",", 1)[1]
        image_bytes = base64.b64decode(image_input)
    else:
        image_bytes = image_input

    image = Image.open(io.BytesIO(image_bytes))
    return image

def process_sketch_image(
    image_input: bytes | str,
    max_dim: int = settings.MAX_IMAGE_DIM,
    enhance_contrast: bool = True,
    sharpen: bool = True
) -> tuple[Image.Image, str, bytes]:
    """
    Preprocess sketch image for VLM consumption:
    1. Resize down if largest dimension exceeds max_dim (preserving aspect ratio)
    2. Convert to RGB mode
    3. Apply contrast enhancement and edge sharpening for low-contrast pencil sketches
    Returns: (PIL.Image, base64_str, jpeg_bytes)
    """
    img = decode_image_bytes(image_input)
    
    # 1. Convert to RGB
    if img.mode != "RGB":
        img = img.convert("RGB")

    # 2. Resize maintaining aspect ratio
    width, height = img.size
    if max(width, height) > max_dim:
        if width > height:
            new_w = max_dim
            new_h = int(height * (max_dim / width))
        else:
            new_h = max_dim
            new_w = int(width * (max_dim / height))
        img = img.resize((new_w, new_h), Image.Resampling.LANCZOS)

    # 3. Enhance sketch contrast and sharpen if enabled
    if enhance_contrast or sharpen:
        # Convert PIL to OpenCV BGR array for adaptive threshold / sharpening
        img_np = np.array(img)
        gray = cv2.cvtColor(img_np, cv2.COLOR_RGB2GRAY)
        
        if enhance_contrast:
            # Contrast Limited Adaptive Histogram Equalization (CLAHE)
            clahe = cv2.createCLAHE(clipLimit=2.5, tileGridSize=(8, 8))
            gray_enhanced = clahe.apply(gray)
            # Blend back with original image to preserve subtle details
            gray_blended = cv2.addWeighted(gray, 0.4, gray_enhanced, 0.6, 0)
            img_np = cv2.cvtColor(gray_blended, cv2.COLOR_GRAY2RGB)
        
        img = Image.fromarray(img_np)
        
        if sharpen:
            # Apply unsharp mask filter via PIL
            enhancer = ImageEnhance.Sharpness(img)
            img = enhancer.enhance(1.8)

    # Convert processed PIL image to bytes and Base64 string
    buffer = io.BytesIO()
    img.save(buffer, format="JPEG", quality=90)
    jpeg_bytes = buffer.getvalue()
    base64_str = base64.b64encode(jpeg_bytes).decode("utf-8")

    return img, base64_str, jpeg_bytes
