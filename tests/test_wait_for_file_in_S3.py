import json
import boto3
import pytest

with open('tests/requests/waitForFileInS3_request_video.json', 'r') as f:
    request1 = json.loads(f.read())

with open('tests/requests/waitForFileInS3_request_caption.json', 'r') as f:
    request2 = json.loads(f.read())


class MockStepFunction:
    def __init__(self):
        pass

    def send_task_success(self, *args, **kwargs):
        return True

    def send_message(self, *args, **kwargs):
        return "Response Message sent"

@pytest.mark.parametrize("event, context", [(request1, 'context1'),(request2, 'context2')])
def test_wait_for_file_in_s3(monkeypatch, event, context):
    try:
        monkeypatch.setenv('epd_host', 'http://endpoint-service.use1.stage.aws.viacbs.tech')
        monkeypatch.setattr(boto3, 'client', lambda *args, **kwargs: MockStepFunction())
        from functions import wait_for_file_in_s3
        monkeypatch.setattr(wait_for_file_in_s3,"store_data_in_table", lambda *args, **kwargs: None)
        monkeypatch.setattr(wait_for_file_in_s3,"get_records_by_primary_key", lambda *args, **kwargs: None)
        actualResponse1 = wait_for_file_in_s3.handler(event, context)
        assert True
    except Exception as ex:
        print("Exception in wait for file in s3: ", ex)
        assert False