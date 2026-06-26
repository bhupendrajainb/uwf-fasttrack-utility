import json
import logging
import os
import tempfile

import boto3
from botocore.config import Config
from botocore.exceptions import ClientError

import shared.utils.const as const
import shared.utils.sqs_invocation as sqs
from shared.enums.error_enum import ErrorEnum
from shared.ft_utility_error import FTUtilityError
from shared.utils.image_resize import resize_image

logger = logging.getLogger()
logger.setLevel(logging.INFO)

# Prevent boto3/botocore request-tracing noise from flooding CloudWatch.
for _noisy_logger in ('botocore', 'boto3', 'urllib3', 's3transfer'):
    logging.getLogger(_noisy_logger).setLevel(logging.WARNING)

config = Config(retries={'mode': 'standard'})
s3_client = boto3.client('s3', config=config)


def handler(event, context):
    """Process SQS messages requesting FastTrack image resize via Pillow."""
    logger.info('ResizeFastTrackImage event: %s', event)
    records = event.get('Records', [])
    for record in records:
        process_record(record)
    return event


def process_record(record):
    """Parse one SQS record, resize the image, and publish the response."""
    body = json.loads(record[const.BODY])
    correlation_data = body.get('correlationData', {})
    response_queue = body.get('responseQueue')
    resize_request = body.get('imageResizeRequest', {})

    validate_response_queue(response_queue)

    source_image = resize_request.get('sourceImage')
    target_file_name = resize_request.get('targetFileName')
    overlay_text = resize_request.get('overLayText')
    color = resize_request.get('color', 'black')
    width = resize_request.get('width')
    height = resize_request.get('height')
    rencode = parse_rencode(resize_request.get('rencode'))

    try:
        if not source_image or not target_file_name or width is None or height is None:
            raise FTUtilityError(ErrorEnum.MISSING_REQUIRED_FIELDS)

        source_bucket, source_key = resolve_s3_location(source_image)
        target_bucket, target_key = resolve_s3_location(target_file_name, default_bucket=source_bucket)

        if not rencode and target_object_exists(target_bucket, target_key):
            logger.info(
                'Skipping resize; reusing existing target s3://%s/%s',
                target_bucket,
                target_key,
            )
            response = build_success_response(
                body,
                target_bucket,
                target_key,
                width,
                height,
                reused_existing_target=True,
            )
            send_response(response_queue, response)
            return

        if not rencode:
            logger.info(
                'Target not found at s3://%s/%s; resizing despite rencode=false',
                target_bucket,
                target_key,
            )

        # Local temp files are cleaned up automatically when the context exits.
        # S3 source and target objects are intentionally retained after upload.
        with tempfile.TemporaryDirectory() as work_dir:
            source_path = os.path.join(work_dir, os.path.basename(source_key))
            target_path = os.path.join(work_dir, os.path.basename(target_key))

            logger.info('Downloading s3://%s/%s', source_bucket, source_key)
            download_from_s3(source_bucket, source_key, source_path)

            logger.info(
                'Resizing image to %sx%s from %s to %s',
                width,
                height,
                source_path,
                target_path,
            )
            resize_image(
                source_path,
                target_path,
                width,
                height,
                color=color,
                overlay_text=overlay_text,
            )

            logger.info('Uploading s3://%s/%s', target_bucket, target_key)
            upload_to_s3(target_bucket, target_key, target_path)

        response = build_success_response(body, target_bucket, target_key, width, height)
    except FTUtilityError as exc:
        logger.error('Image resize failed for source %s: %s', source_image, exc.message)
        response = build_failure_response(body, exc)
        if not correlation_data.get('ignoreErrorAndProcess', False):
            send_response(response_queue, response)
            raise
    except Exception as exc:
        logger.exception('Unexpected image resize failure for source %s', source_image)
        utility_error = FTUtilityError(ErrorEnum.UNEXPECTED_ERROR, details=str(exc))
        response = build_failure_response(body, utility_error)
        if not correlation_data.get('ignoreErrorAndProcess', False):
            send_response(response_queue, response)
            raise utility_error from exc

    send_response(response_queue, response)


def parse_rencode(value, default=True):
    """Return True when the image should be resized; False to reuse an existing target."""
    if value is None:
        return default
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        normalized = value.strip().lower()
        if normalized in ('true', '1', 'yes'):
            return True
        if normalized in ('false', '0', 'no'):
            return False
    return bool(value)


def target_object_exists(bucket, key):
    """Return True when the target image already exists in S3."""
    try:
        s3_client.head_object(Bucket=bucket, Key=key)
        return True
    except ClientError as exc:
        error_code = exc.response.get('Error', {}).get('Code', '')
        if error_code in ('404', 'NoSuchKey', 'NotFound'):
            return False
        raise FTUtilityError(
            ErrorEnum.S3_HEAD_FAILED,
            bucket=bucket,
            key=key,
            details=str(exc),
        ) from exc


def validate_response_queue(response_queue):
    """Ensure the caller provided a response queue URL."""
    if not response_queue:
        raise FTUtilityError(ErrorEnum.MISSING_RESPONSE_QUEUE)


def resolve_s3_location(path, default_bucket=None):
    """
    Resolve an image path to bucket/key.
    Accepts s3:// URIs or bare filenames (resolved against the fasttrack bucket).
    """
    if path.startswith('s3://'):
        without_scheme = path[5:]
        bucket, key = without_scheme.split('/', 1)
        return bucket, key

    bucket = default_bucket or os.getenv('fasttrack_bucket')
    if not bucket:
        raise FTUtilityError(ErrorEnum.FASTTRACK_BUCKET_NOT_CONFIGURED)
    return bucket, path.lstrip('/')


def download_from_s3(bucket, key, local_path):
    """Download a source image from S3 to local Lambda storage."""
    try:
        s3_client.download_file(bucket, key, local_path)
    except ClientError as exc:
        raise FTUtilityError(
            ErrorEnum.S3_DOWNLOAD_FAILED,
            bucket=bucket,
            key=key,
            details=str(exc),
        ) from exc


def upload_to_s3(bucket, key, local_path):
    """Upload the resized image from local Lambda storage to S3."""
    try:
        s3_client.upload_file(local_path, bucket, key)
    except ClientError as exc:
        raise FTUtilityError(
            ErrorEnum.S3_UPLOAD_FAILED,
            bucket=bucket,
            key=key,
            details=str(exc),
        ) from exc


def build_success_response(
    request_body,
    target_bucket,
    target_key,
    width,
    height,
    reused_existing_target=False,
):
    """Build the activity response payload for a successful resize."""
    target_s3_path = const.S_3_S.format(target_bucket, target_key)
    response = {
        'status': 'succeeded',
        'correlationData': request_body.get('correlationData'),
        'imageResizeRequest': request_body.get('imageResizeRequest'),
        'targetFileName': request_body.get('imageResizeRequest', {}).get('targetFileName'),
        'targetS3Path': target_s3_path,
        'width': width,
        'height': height,
    }
    if reused_existing_target:
        response['reusedExistingTarget'] = True
    return response


def build_failure_response(request_body, error: FTUtilityError):
    """Build the activity response payload for a failed resize."""
    return {
        'status': 'failed',
        'errorCode': error.error_code,
        'errorMessage': error.message,
        'correlationData': request_body.get('correlationData'),
        'imageResizeRequest': request_body.get('imageResizeRequest'),
    }


def send_response(response_queue, response):
    """Send the processing result to the caller's response queue."""
    sqs.send_to_sqs(response_queue, json.dumps(response))
