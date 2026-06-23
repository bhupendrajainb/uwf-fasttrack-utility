import os
import tempfile

import pytest
from PIL import Image

from shared.enums.error_enum import ErrorEnum
from shared.ft_utility_error import FTUtilityError
from shared.utils.image_resize import (
    is_jpg_to_png_conversion,
    letterbox_image,
    parse_dimensions,
    resize_image,
)


class TestParseDimensions:
    def test_parse_valid_dimensions(self):
        assert parse_dimensions(735, 1080) == (735, 1080)

    def test_parse_string_dimensions(self):
        assert parse_dimensions('735', '1080') == (735, 1080)

    def test_parse_dimensions_invalid_raises(self):
        with pytest.raises(FTUtilityError) as exc_info:
            parse_dimensions('abc', 1080)
        assert exc_info.value.error_code == ErrorEnum.INVALID_DIMENSIONS.error_code


class TestLetterboxImage:
    def test_letterbox_centers_image_on_background(self):
        source = Image.new('RGB', (1000, 500), color='white')
        result = letterbox_image(source, 735, 1080, 'black')
        assert result.size == (735, 1080)
        assert result.getpixel((0, 0)) == (0, 0, 0)
        assert result.getpixel((367, 540)) == (255, 255, 255)


class TestFormatConversion:
    def test_is_jpg_to_png_conversion(self):
        assert is_jpg_to_png_conversion('/tmp/source.jpg', '/tmp/target.png') is True
        assert is_jpg_to_png_conversion('/tmp/source.jpeg', '/tmp/target.png') is True
        assert is_jpg_to_png_conversion('/tmp/source.png', '/tmp/target.jpg') is False

    def test_jpg_to_png_conversion_without_resize(self):
        with tempfile.TemporaryDirectory() as work_dir:
            source_path = os.path.join(work_dir, 'HDPPLUSUFF260401X.jpg')
            target_path = os.path.join(work_dir, 'HDPPLUSUFF260401X.png')
            Image.new('RGB', (1920, 1080), color=(255, 0, 0)).save(source_path, 'JPEG')

            resize_image(source_path, target_path, 1920, 1080)

            with open(target_path, 'rb') as png_file:
                assert png_file.read(8) == b'\x89PNG\r\n\x1a\n'

            result = Image.open(target_path)
            assert result.format == 'PNG'
            assert result.size == (1920, 1080)

    def test_jpg_to_png_conversion_with_letterbox(self):
        with tempfile.TemporaryDirectory() as work_dir:
            source_path = os.path.join(work_dir, 'source.jpg')
            target_path = os.path.join(work_dir, 'target.png')
            Image.new('RGB', (1000, 800), color='white').save(source_path, 'JPEG')

            resize_image(source_path, target_path, 735, 1080, color='black')

            result = Image.open(target_path)
            assert result.format == 'PNG'
            assert result.size == (735, 1080)


class TestResizeImage:
    def test_poster_735x1080_letterbox(self):
        with tempfile.TemporaryDirectory() as work_dir:
            source_path = os.path.join(work_dir, 'source.jpg')
            target_path = os.path.join(work_dir, 'target.jpg')
            Image.new('RGB', (1000, 800), color='white').save(source_path)

            resize_image(source_path, target_path, 735, 1080, color='black')

            result = Image.open(target_path)
            assert result.size == (735, 1080)

    def test_youtube_3840x2160_scale(self):
        with tempfile.TemporaryDirectory() as work_dir:
            source_path = os.path.join(work_dir, 'source.jpg')
            target_path = os.path.join(work_dir, 'target.jpg')
            Image.new('RGB', (1920, 1080), color='white').save(source_path)

            resize_image(source_path, target_path, 3840, 2160)

            result = Image.open(target_path)
            assert result.size == (3840, 2160)

    def test_simple_copy_for_default_size(self):
        with tempfile.TemporaryDirectory() as work_dir:
            source_path = os.path.join(work_dir, 'source.jpg')
            target_path = os.path.join(work_dir, 'target.png')
            Image.new('RGB', (1920, 1080), color='white').save(source_path)

            resize_image(source_path, target_path, 1920, 1080)

            result = Image.open(target_path)
            assert result.size == (1920, 1080)

    def test_net_poster_applies_text_overlay(self, monkeypatch):
        font_path = 'layers/packages/share/fonts/calibri.ttf'
        if not os.path.exists(font_path):
            pytest.skip('Font asset not built')

        with tempfile.TemporaryDirectory() as work_dir:
            source_path = os.path.join(work_dir, 'source.jpg')
            target_path = os.path.join(work_dir, 'target.jpg')
            Image.new('RGB', (800, 1200), color='white').save(source_path)

            monkeypatch.setattr(
                'shared.utils.image_resize.resolve_font_file',
                lambda: font_path,
            )

            resize_image(
                source_path,
                target_path,
                220,
                340,
                color='black',
                overlay_text='ArunText',
            )

            result = Image.open(target_path)
            assert result.size == (220, 340)

    def test_missing_source_raises(self):
        with pytest.raises(FTUtilityError) as exc_info:
            resize_image('/tmp/missing.jpg', '/tmp/target.jpg', 735, 1080)
        assert exc_info.value.error_code == ErrorEnum.IMAGE_RESIZE_FAILED.error_code
