from enum import Enum


class ErrorEnum(Enum):
    """FastTrack Utility error codes and message templates for image resize operations."""

    MISSING_RESPONSE_QUEUE = (
        'FTIR001',
        'responseQueue is required in the request',
    )
    MISSING_REQUIRED_FIELDS = (
        'FTIR002',
        'sourceImage, targetFileName, width, and height are required in imageResizeRequest',
    )
    FASTTRACK_BUCKET_NOT_CONFIGURED = (
        'FTIR003',
        'fasttrack_bucket environment variable is not configured',
    )
    INVALID_DIMENSIONS = (
        'FTIR004',
        'Invalid width or height: width={width}, height={height}. Expected positive integers',
    )
    IMAGE_RESIZE_FAILED = (
        'FTIR006',
        'Image resize failed: {details}',
    )
    S3_DOWNLOAD_FAILED = (
        'FTIR007',
        'Failed to download source image from s3://{bucket}/{key}: {details}',
    )
    S3_UPLOAD_FAILED = (
        'FTIR008',
        'Failed to upload resized image to s3://{bucket}/{key}: {details}',
    )
    S3_HEAD_FAILED = (
        'FTIR009',
        'Failed to check target image at s3://{bucket}/{key}: {details}',
    )
    UNEXPECTED_ERROR = (
        'FTIR500',
        'Unexpected error during image resize: {details}',
    )
    FONT_NOT_FOUND = (
        'FTIR010',
        'Font file not found at {path}',
    )
    TEXT_OVERLAY_FAILED = (
        'FTIR011',
        'Failed to apply text overlay: {details}',
    )

    @property
    def error_code(self):
        return self.value[0]

    @property
    def message_template(self):
        return self.value[1]
