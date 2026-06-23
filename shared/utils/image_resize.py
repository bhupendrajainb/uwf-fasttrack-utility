import os

from PIL import Image, ImageColor, ImageDraw, ImageFont

from shared.enums.error_enum import ErrorEnum
from shared.ft_utility_error import FTUtilityError

FONT_FILE = os.getenv('FONT_FILE', '/opt/share/fonts/calibri.ttf')
FONT_FALLBACK_FILE = os.getenv('FONT_FALLBACK_FILE', '/opt/share/fonts/calibri.ttf')
FONT_SIZE = os.getenv('FONT_SIZE', '10')

LETTERBOX_SIZES = {
    (735, 1080),
    (220, 340),
    (1708, 2562),
}

YT_SIZE = (3840, 2160)
NET_POSTER_SIZE = (220, 340)

JPEG_EXTENSIONS = {'.jpg', '.jpeg'}
PNG_EXTENSIONS = {'.png'}

def parse_dimensions(width, height):
    """Validate and return width/height as positive integers."""
    try:
        parsed_width = int(width)
        parsed_height = int(height)
    except (TypeError, ValueError):
        raise FTUtilityError(
            ErrorEnum.INVALID_DIMENSIONS,
            width=width,
            height=height,
        )
    if parsed_width <= 0 or parsed_height <= 0:
        raise FTUtilityError(
            ErrorEnum.INVALID_DIMENSIONS,
            width=width,
            height=height,
        )
    return parsed_width, parsed_height


def get_file_extension(path):
    """Return the lowercase file extension including the dot."""
    return os.path.splitext(path)[1].lower()


def is_jpg_to_png_conversion(source_path, target_path):
    """Return True when the request converts a JPEG source to a PNG target."""
    return (
        get_file_extension(source_path) in JPEG_EXTENSIONS
        and get_file_extension(target_path) == '.png'
    )


def prepare_image_for_output(image, target_path):
    """Normalize image mode before saving to the requested output format."""
    target_ext = get_file_extension(target_path)
    if target_ext == '.png':
        if image.mode in ('RGBA', 'LA'):
            return image.convert('RGBA')
        return image.convert('RGB')
    if target_ext in JPEG_EXTENSIONS:
        return image.convert('RGB')
    return image.convert('RGB')


def resolve_font_file():
    """Return the configured font file, falling back when Calibri is not bundled."""
    if os.path.exists(FONT_FILE):
        return FONT_FILE
    if os.path.exists(FONT_FALLBACK_FILE):
        return FONT_FALLBACK_FILE
    return FONT_FILE


def resize_image(source_path, target_path, width, height, color='black', overlay_text=None):
    """
    Resize a FastTrack image using Pillow.

    Processing modes (matching existing PowerShell scripts):
      - 3840x2160: direct scale to exact dimensions
      - 735x1080, 1708x2562, 220x340: letterbox with colored background
      - other sizes: copy/convert without resizing, including JPG to PNG
      - 220x340 with overLayText: letterbox plus centered uppercase text overlay
    """
    parsed_width, parsed_height = parse_dimensions(width, height)

    try:
        with Image.open(source_path) as image:
            image = image.convert('RGB')

            if (parsed_width, parsed_height) == YT_SIZE:
                result = image.resize((parsed_width, parsed_height), Image.LANCZOS)
            elif (parsed_width, parsed_height) in LETTERBOX_SIZES:
                result = letterbox_image(image, parsed_width, parsed_height, color)
            else:
                result = image

            if overlay_text and (parsed_width, parsed_height) == NET_POSTER_SIZE:
                result = apply_text_overlay(result, overlay_text)

            save_image(result, target_path)
    except FTUtilityError:
        raise
    except Exception as exc:
        raise FTUtilityError(
            ErrorEnum.IMAGE_RESIZE_FAILED,
            details=str(exc),
        ) from exc


def letterbox_image(image, target_width, target_height, color):
    """Scale image to target width and center it on a colored background."""
    scaled_height = int(image.height * (target_width / image.width))
    resized = image.resize((target_width, scaled_height), Image.LANCZOS)
    background_color = ImageColor.getcolor(color, 'RGB')
    canvas = Image.new('RGB', (target_width, target_height), background_color)
    x_offset = (target_width - resized.width) // 2
    y_offset = (target_height - resized.height) // 2
    canvas.paste(resized, (x_offset, y_offset))
    return canvas


def apply_text_overlay(image, overlay_text, font_size=None):
    """Draw uppercase overlay text centered horizontally at 86% of image height."""
    font_path = resolve_font_file()
    if not os.path.exists(font_path):
        raise FTUtilityError(ErrorEnum.FONT_NOT_FOUND, path=font_path)

    text = overlay_text.upper()
    size = int(font_size or FONT_SIZE)

    try:
        draw = ImageDraw.Draw(image)
        font = ImageFont.truetype(font_path, size)
        bbox = draw.textbbox((0, 0), text, font=font, anchor='lt')
        text_width = bbox[2] - bbox[0]
        text_height = bbox[3] - bbox[1]
        x = (image.width - text_width) / 2
        y = (image.height * 0.86) - (text_height / 2)
        draw.text((x, y), text, font=font, fill='white')
        return image
    except FTUtilityError:
        raise
    except Exception as exc:
        raise FTUtilityError(
            ErrorEnum.TEXT_OVERLAY_FAILED,
            details=str(exc),
        ) from exc


def save_image(image, target_path):
    """Save image using the output file extension, including JPG to PNG conversion."""
    output_image = prepare_image_for_output(image, target_path)
    target_ext = get_file_extension(target_path)

    if target_ext in JPEG_EXTENSIONS:
        output_image.save(target_path, 'JPEG', quality=95)
    elif target_ext == '.png':
        output_image.save(target_path, 'PNG', optimize=True)
    else:
        output_image.save(target_path)
