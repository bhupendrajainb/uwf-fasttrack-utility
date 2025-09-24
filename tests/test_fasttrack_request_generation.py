import json
import pytest
from deepdiff import DeepDiff

with open("tests/requests/fasttrack_request_generation.json", 'r') as f:
    fasttrack_request_generation_1 = json.loads(f.read())


expectedCheckRequest = {'dsid': 'HDJ30094TEST', 'isAssetSelectionResponseRequired': True, 'materialType': 'Caption', 'fallbackProviderDetails': {'isFastTrackCaptionConversion': True, 'prefix': 'HDJ30094TEST', 'language': 'en-US', 'materialURL': ['http://endpoint-service.use1.stage.aws.viacbs.tech/endpoint-profile/api/v3/epd-service/4497401/material/4490660'], 'encodingPackageID': 'FTSTL252409T1', 'prefixType': 'dsid', 'type': 'Caption', 'flightStartTime': '2025-05-10T00:00:00Z', 's3Bucket': 'fasttrack-submission-master-storage-uat-us-east-1', 'jobType': {'video': ['mov', 'mxf'], 'caption': ['scc', 'timed text', 'timedtext'], 'subtitle': ['scc', 'vtt'], 'metadata': ['json']}}, 's3Bucket': 'fasttrack-submission-master-storage-uat-us-east-1', 'assetType': 'Caption', 'outputParams': {'isFastTrackCaptionConversion': True, 'isFastTrack': True, 'isS3Source': True, 'state': 'In Progress', 'status': 'In Progress'}}

class MockStepFunction:
    def __init__(self):
        pass

    def send_task_success(self, *args, **kwargs):
        return True


@pytest.mark.parametrize("event, context", [(fasttrack_request_generation_1, 'context1')])
def test_fasttrack_request_generation(monkeypatch, event, context):
    try:
        #setup_mock_request()
        monkeypatch.setenv('epd_host', 'http://endpoint-service.use1.stage.aws.viacbs.tech')
        monkeypatch.setenv('wfc_host', 'http://workflow-config-service.use1.prod.aws.viacbs.tech')
        monkeypatch.setenv('stage', 'uat')


        from functions import fasttrack_request_generation

        fasttrack_request_generation_response = fasttrack_request_generation.handler(event, context)
        fasttrack_request_generation_response.pop("request_id")
        print("\nFasttrack_request_Generation_Response: ", fasttrack_request_generation_response)
        print("ExpectedCheckRequest: ", expectedCheckRequest)
        ddiff = DeepDiff(expectedCheckRequest, fasttrack_request_generation_response, ignore_order=True)
        assert not ddiff

    except Exception as e:
        print("Exception in Fasttrack request generation: ", e)
        assert False