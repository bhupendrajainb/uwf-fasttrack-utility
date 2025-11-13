import json
import boto3
import pytest
from deepdiff import DeepDiff
import csv

with open('tests/requests/csvToJsonConversion.json', 'r') as f:
    segmentation_request1 = json.loads(f.read())

with open('tests/requests/HDSS2606A.csv', mode='r', encoding='utf-8') as f:
    reader = f.read()

with open('tests/requests/JsonData.json', 'r') as f:
    json_file_data = json.loads(f.read())

expected_stored_request = json_file_data
stored_request = {}
def mock_store_request_to_s3(bucket_name, file_name, data):
    global stored_request
    stored_request = data

class MockStepFunction:
    def __init__(self):
        pass
    def send_task_success(self, *args, **kwargs):
        return True

@pytest.mark.parametrize("event, context", [(segmentation_request1, 'context1')])
def test_csvToJsonConversion(monkeypatch, event, context):
    try:
        monkeypatch.setenv('epd_host', 'http://endpoint-service.use1.stage.aws.viacbs.tech')
        monkeypatch.setenv('sfArn','arn:aws:states:us-east-1:625692169445:stateMachine:uwf-uat-fasttrack-caption-conversion-state-machine-shared10')
        monkeypatch.setattr(boto3, 'client', lambda *args, **kwargs: MockStepFunction())
        from shared.utils import common_utils
        from functions import metadata_caption_extraction_trigger
        monkeypatch.setattr(metadata_caption_extraction_trigger, "store_request_to_s3", mock_store_request_to_s3)
        monkeypatch.setattr(metadata_caption_extraction_trigger,"read_from_s3_by_encoding", lambda *args, **kwargs:reader )
        monkeypatch.setattr(common_utils, "store_request_to_s3", mock_store_request_to_s3)
        metadata_caption_extraction_trigger.handler(event, context)
        print('stored_request: ', stored_request)
        print('expected_stored_request: ', expected_stored_request)
        ddiff = DeepDiff(stored_request, expected_stored_request, ignore_order=True)
        assert not ddiff
    except Exception as ex:
         print("Exception in csv to json conversion: ", ex)
         assert False