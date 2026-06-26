import json

import boto3
import pytest
from botocore.exceptions import ClientError
from deepdiff import DeepDiff

from shared.enums.error_enum import ErrorEnum
from shared.ft_utility_error import FTUtilityError

with open('tests/requests/resizeFastTrackImageRequest.json', 'r') as request_file:
    resize_request_body = json.loads(request_file.read())

resize_sqs_event = {
    'Records': [{
        'messageId': '288bd869-6b43-4ad2-9ed7-2eda8377ffda',
        'body': json.dumps(resize_request_body),
        'eventSource': 'aws:sqs',
        'eventSourceARN': 'arn:aws:sqs:us-east-1:617721543900:uwf-prod-fasttrack-image-resize-request',
        'awsRegion': 'us-east-1',
    }]
}

expected_success_response = {
    'status': 'succeeded',
    'correlationData': resize_request_body['correlationData'],
    'imageResizeRequest': resize_request_body['imageResizeRequest'],
    'targetFileName': 'HDPPLUSUFF260401X_test.jpg',
    'targetS3Path': 's3://fasttrack-submission-master-storage-uat-us-east-1/HDPPLUSUFF260401X_test.jpg',
    'width': 735,
    'height': 1080,
}

actual_response = None
actual_resize_args = None


class MockS3Client:
    target_exists = False

    def download_file(self, bucket, key, local_path):
        with open(local_path, 'wb') as output_file:
            output_file.write(b'fake-image-data')

    def upload_file(self, local_path, bucket, key):
        return True

    def head_object(self, Bucket, Key):
        if self.target_exists:
            return {'ContentLength': 12345}
        raise ClientError(
            {'Error': {'Code': '404', 'Message': 'Not Found'}},
            'HeadObject',
        )


def mock_send_to_sqs(url, message_body, delay_sec=0):
    global actual_response
    actual_response = json.loads(message_body)
    return {'MessageId': 'test-message-id'}


def mock_resize_image(source_path, target_path, width, height, color='black', overlay_text=None):
    global actual_resize_args
    actual_resize_args = {
        'source_path': source_path,
        'target_path': target_path,
        'width': width,
        'height': height,
        'color': color,
        'overlay_text': overlay_text,
    }


@pytest.mark.parametrize('event, context', [(resize_sqs_event, 'context1')])
def test_resize_fasttrack_image_success(monkeypatch, event, context):
    global actual_response, actual_resize_args
    actual_response = None
    actual_resize_args = None

    monkeypatch.setenv(
        'fasttrack_bucket',
        'fasttrack-submission-master-storage-uat-us-east-1',
    )
    monkeypatch.setattr(boto3, 'client', lambda *args, **kwargs: MockS3Client())

    from shared.utils import sqs_invocation
    monkeypatch.setattr(sqs_invocation, 'send_to_sqs', mock_send_to_sqs)

    from functions import resize_fasttrack_image
    monkeypatch.setattr(resize_fasttrack_image, 'resize_image', mock_resize_image)

    response = resize_fasttrack_image.handler(event, context)
    assert response == event

    diff = DeepDiff(actual_response, expected_success_response, ignore_order=True)
    assert not diff

    assert actual_resize_args['width'] == 735
    assert actual_resize_args['height'] == 1080
    assert actual_resize_args['color'] == 'black'
    assert actual_resize_args['overlay_text'] == 'ArunText'


@pytest.mark.parametrize('event, context', [(resize_sqs_event, 'context1')])
def test_resize_fasttrack_image_failure_without_ignore_error(monkeypatch, event, context):
    global actual_response
    actual_response = None

    monkeypatch.setenv(
        'fasttrack_bucket',
        'fasttrack-submission-master-storage-uat-us-east-1',
    )
    monkeypatch.setattr(boto3, 'client', lambda *args, **kwargs: MockS3Client())

    from shared.utils import sqs_invocation
    monkeypatch.setattr(sqs_invocation, 'send_to_sqs', mock_send_to_sqs)

    from functions import resize_fasttrack_image

    def raise_resize_error(*args, **kwargs):
        raise FTUtilityError(
            ErrorEnum.IMAGE_RESIZE_FAILED,
            details='test error',
        )

    monkeypatch.setattr(resize_fasttrack_image, 'resize_image', raise_resize_error)

    with pytest.raises(FTUtilityError) as exc_info:
        resize_fasttrack_image.handler(event, context)

    assert exc_info.value.error_code == ErrorEnum.IMAGE_RESIZE_FAILED.error_code
    assert actual_response['status'] == 'failed'
    assert actual_response['errorCode'] == ErrorEnum.IMAGE_RESIZE_FAILED.error_code
    assert 'test error' in actual_response['errorMessage']


def test_missing_response_queue_raises_error():
    from functions import resize_fasttrack_image

    body = dict(resize_request_body)
    body.pop('responseQueue')
    record = {'body': json.dumps(body)}

    with pytest.raises(FTUtilityError) as exc_info:
        resize_fasttrack_image.process_record(record)

    assert exc_info.value.error_code == ErrorEnum.MISSING_RESPONSE_QUEUE.error_code


def test_resolve_s3_location_with_filename(monkeypatch):
    monkeypatch.setenv('fasttrack_bucket', 'my-fasttrack-bucket')
    from functions import resize_fasttrack_image

    bucket, key = resize_fasttrack_image.resolve_s3_location('image.jpg')
    assert bucket == 'my-fasttrack-bucket'
    assert key == 'image.jpg'


def test_resolve_s3_location_with_s3_uri(monkeypatch):
    from functions import resize_fasttrack_image

    bucket, key = resize_fasttrack_image.resolve_s3_location(
        's3://custom-bucket/path/to/image.jpg',
    )
    assert bucket == 'custom-bucket'
    assert key == 'path/to/image.jpg'


def test_resolve_s3_location_missing_bucket_raises(monkeypatch):
    monkeypatch.delenv('fasttrack_bucket', raising=False)
    from functions import resize_fasttrack_image

    with pytest.raises(FTUtilityError) as exc_info:
        resize_fasttrack_image.resolve_s3_location('image.jpg')

    assert exc_info.value.error_code == ErrorEnum.FASTTRACK_BUCKET_NOT_CONFIGURED.error_code


def test_rencode_false_reuses_existing_target(monkeypatch):
    global actual_response, actual_resize_args
    actual_response = None
    actual_resize_args = None

    body = dict(resize_request_body)
    body['imageResizeRequest'] = dict(body['imageResizeRequest'])
    body['imageResizeRequest']['rencode'] = False

    event = {
        'Records': [{
            'messageId': '288bd869-6b43-4ad2-9ed7-2eda8377ffda',
            'body': json.dumps(body),
            'eventSource': 'aws:sqs',
            'eventSourceARN': 'arn:aws:sqs:us-east-1:617721543900:uwf-prod-fasttrack-image-resize-request',
            'awsRegion': 'us-east-1',
        }]
    }

    monkeypatch.setenv(
        'fasttrack_bucket',
        'fasttrack-submission-master-storage-uat-us-east-1',
    )
    MockS3Client.target_exists = True
    monkeypatch.setattr(boto3, 'client', lambda *args, **kwargs: MockS3Client())

    from shared.utils import sqs_invocation
    monkeypatch.setattr(sqs_invocation, 'send_to_sqs', mock_send_to_sqs)

    from functions import resize_fasttrack_image
    monkeypatch.setattr(resize_fasttrack_image, 'resize_image', mock_resize_image)

    resize_fasttrack_image.handler(event, 'context1')

    assert actual_response['status'] == 'succeeded'
    assert actual_response['reusedExistingTarget'] is True
    assert actual_resize_args is None


def test_rencode_false_missing_target_still_resizes(monkeypatch):
    global actual_response, actual_resize_args
    actual_response = None
    actual_resize_args = None

    body = dict(resize_request_body)
    body['imageResizeRequest'] = dict(body['imageResizeRequest'])
    body['imageResizeRequest']['rencode'] = False

    event = {
        'Records': [{
            'messageId': '288bd869-6b43-4ad2-9ed7-2eda8377ffda',
            'body': json.dumps(body),
            'eventSource': 'aws:sqs',
            'eventSourceARN': 'arn:aws:sqs:us-east-1:617721543900:uwf-prod-fasttrack-image-resize-request',
            'awsRegion': 'us-east-1',
        }]
    }

    monkeypatch.setenv(
        'fasttrack_bucket',
        'fasttrack-submission-master-storage-uat-us-east-1',
    )
    MockS3Client.target_exists = False
    monkeypatch.setattr(boto3, 'client', lambda *args, **kwargs: MockS3Client())

    from shared.utils import sqs_invocation
    monkeypatch.setattr(sqs_invocation, 'send_to_sqs', mock_send_to_sqs)

    from functions import resize_fasttrack_image
    monkeypatch.setattr(resize_fasttrack_image, 'resize_image', mock_resize_image)

    resize_fasttrack_image.handler(event, 'context1')

    assert actual_response['status'] == 'succeeded'
    assert 'reusedExistingTarget' not in actual_response
    assert actual_resize_args is not None
    assert actual_resize_args['width'] == 735


@pytest.mark.parametrize(
    'value, expected',
    [
        (None, True),
        (True, True),
        (False, False),
        ('true', True),
        ('false', False),
    ],
)
def test_parse_rencode(value, expected):
    from functions import resize_fasttrack_image

    assert resize_fasttrack_image.parse_rencode(value) is expected
