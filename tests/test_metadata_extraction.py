import json
import boto3
import pytest
from deepdiff import DeepDiff

with open('tests/requests/metadataExtractionRequest.json', 'r') as f:
    file_request = json.loads(f.read())


expectedMetadataExtractionRequest = {'sources': ['s3://fasttrack-submission-master-storage-uat-us-east-1/HDSS2606A.mov', 's3://fasttrack-submission-master-storage-uat-us-east-1/HDSS2606A.scc'], 'profileId': 'mediainfo', 'kind': 'metadata-extract', 'responseQueue': 'https://sqs.us-east-1.amazonaws.com/625692169445/uwf-uat-fasttrack-metadata-extraction-response.fifo'}

data_dict = {'fileName': 'HDSS2606A.scc', 'lineItemId': '201703923', 'metadataExtractionTaskToken': 'TESTTOKEN', 'updatedOn': '2025-09-01 15:02:42.569294'}
metadataExtractionRequest = None

class MockStepFunction:
    def __init__(self):
        pass
    def send_task_success(self, *args, **kwargs):
        return True
    def send_message(self, *args, **kwargs):
        return "Massage sent"

def mock_sqs(*args, **kwargs):
    global metadataExtractionRequest
    metadataExtractionRequest = json.loads(args[1])
    metadataExtractionRequest.pop("correlationData")
    print(metadataExtractionRequest)


@pytest.mark.parametrize("event, context", [(file_request, 'context1')])
def test_metadata_extraction(monkeypatch, event, context):
    try:
        monkeypatch.setenv('stage', 'uat')
        monkeypatch.setenv('epd_host', 'http://endpoint-service.use1.stage.aws.viacbs.tech')
        monkeypatch.setenv('segmentationDetailsTable', 'uwf-uat-segmentation-details-table')
        monkeypatch.setattr(boto3, 'client', lambda *args, **kwargs: MockStepFunction())
        monkeypatch.setenv('slingshotResponseQueue', 'https://sqs.us-east-1.amazonaws.com/625692169445/uwf-uat-fasttrack-metadata-extraction-response.fifo')
        monkeypatch.setenv('slingshotRequestQueue', ' https://sqs.us-east-1.amazonaws.com/625692169445/uwf-uat-slingshot-service-request')

        from shared.utils import sqs_invocation
        monkeypatch.setattr(sqs_invocation, 'send_to_sqs', mock_sqs)
        from functions import send_request_to_metadata_extraction

        monkeypatch.setattr(send_request_to_metadata_extraction, "store_data_in_table", lambda *args, **kwargs: data_dict)
        send_final_response = send_request_to_metadata_extraction.handler(event, context)
        ddiff = DeepDiff(metadataExtractionRequest, expectedMetadataExtractionRequest, ignore_order=True)
        assert not ddiff

    except Exception as e:
        print("Exception : ", e)
        assert False
