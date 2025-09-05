import json
import boto3
import pytest
from deepdiff import DeepDiff

with open('tests/requests/captionExtractionRequest.json', 'r') as f:
    file_request = json.loads(f.read())

expectedCaptionExtractionRequest = {'kind': 'timed-text-convert', 'profileId': 'extract-608-cc1-scc-servicing', 'source': 's3://fasttrack-submission-master-storage-uat-us-east-1/HDJ30086A4.mxf', 'target': 's3://fasttrack-submission-master-storage-uat-us-east-1/HDJ30086A4.scc', 'language': 'en-US', 'attributes': {'frameRate': '29.97'}, 'responseQueue': 'https://sqs.us-east-1.amazonaws.com/625692169445/uwf-uat-fasttrack-metadata-extraction-response.fifo'}

data_dict = {'fileName': 'HDJ30086A4.mxf','lineItemId': '1756802987', 'captionExtractionTaskToken': 'TESTTOKEN'}
key_dict = {'fileName': 'HDJ30086A4.mxf', 'lineItemId': '1756802987'}

captionExtractionRequest = None

class MockStepFunction:
    def __init__(self):
        pass
    def send_task_success(self, *args, **kwargs):
        return True
    def send_message(self, *args, **kwargs):
        return "Massage sent"

def mock_sqs(*args, **kwargs):
    global captionExtractionRequest
    captionExtractionRequest = json.loads(args[1])
    captionExtractionRequest.pop("correlationData")
    print(captionExtractionRequest)


@pytest.mark.parametrize("event, context", [(file_request, 'context1')])
def test_caption_extraction(monkeypatch, event, context):
    try:
        monkeypatch.setenv('stage', 'uat')
        monkeypatch.setenv('epd_host', 'http://endpoint-service.use1.stage.aws.viacbs.tech')
        monkeypatch.setenv('segmentationDetailsTable', 'uwf-uat-segmentation-details-table')
        monkeypatch.setattr(boto3, 'client', lambda *args, **kwargs: MockStepFunction())
        monkeypatch.setenv('slingshotResponseQueue', 'https://sqs.us-east-1.amazonaws.com/625692169445/uwf-uat-fasttrack-metadata-extraction-response.fifo')
        monkeypatch.setenv('slingshotRequestQueue', ' https://sqs.us-east-1.amazonaws.com/625692169445/uwf-uat-slingshot-service-request')
        monkeypatch.setenv('segmentation_status_table', 'uwf-uat-segmentation-status-table')

        from shared.utils import sqs_invocation
        monkeypatch.setattr(sqs_invocation, 'send_to_sqs', mock_sqs)
        from functions import caption_extraction
        monkeypatch.setattr(caption_extraction, "store_data_in_table", lambda *args, **kwargs: None)
        monkeypatch.setattr(caption_extraction, "get_records_by_primary_key", lambda *args, **kwargs: None)

        caption_extraction_response = caption_extraction.handler(event, context)
        ddiff = DeepDiff(captionExtractionRequest, expectedCaptionExtractionRequest, ignore_order=True)
        assert not ddiff

    except Exception as e:
        print("Exception : ", e)
        assert False
