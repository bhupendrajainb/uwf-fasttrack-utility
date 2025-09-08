import json
import pytest
from deepdiff import DeepDiff

with open("tests/requests/check_file_in_s3_request_HDSS2606A.json", 'r') as f:
    check_file_in_s3_request_1 = json.loads(f.read())

with open("tests/responses/check_file_in_s3_response_HDSS2606A.json", 'r') as f:
    check_file_in_s3_response_1 = json.loads(f.read())

fallbackProviderDetails = {'captionExtraction': 'timed-text-convert', 'flightStartTime': '2025-06-24T00:00:00Z', 'jobType': '{"video":["mov","mxf"],"caption":["scc","timed text","timedtext"],"subtitle":["scc","vtt"],"metadata": ["json"]}', 'language': 'en-US', 'path': '', 'prefix': 'HDSS2606A', 'prefixType': 'dsid', 'requestType': 'segmentation', 's3Bucket': 'fasttrack-submission-master-storage-uat-us-east-1', 'selection': 'dateAscending', 'type': 'Caption', 'waitTillForFastTrack': '1800'}
expectedCheckFileRequest = {'isDependentMaterialOptional': True, 'languages': ['en-US'], 'provider': 'vidispine', 'assetId': 'HDSS2606A', 'chooseAlternateSource': False, 'restorePath': 's3://uwf-fsp-wip-uat-us-east-1/cachedLocation', 'fallBackProvider': 'S3', 'fallbackProviderDetails': {'path': '', 'prefixType': 'dsid', 'flightStartTime': '2025-06-24T00:00:00Z', 'selection': 'dateAscending', 'requestType': 'segmentation', 'prefix': 'HDSS2606A', 'captionExtraction': 'timed-text-convert', 'waitTillForFastTrack': '1800', 'language': 'en-US', 'type': 'Caption', 'jobType': '{"video":["mov","mxf"],"caption":["scc","timed text","timedtext"],"subtitle":["scc","vtt"],"metadata": ["json"]}', 's3Bucket': 'fasttrack-submission-master-storage-uat-us-east-1'}, 'skipDownload': False, 'assetType': 'caption', 'responseQueue': 'https://sqs.us-east-1.amazonaws.com/625692169445/uwf-uat-smart-retrieval-response-shared10', 'enableNewVidispineAPI': True, 'allowSubmissionMaster': False, 'use_subtitle_source': False, 'delay': 60, 'enableDubCardRestAPICallLogic': 'true', 'isVMSRequest': False, 'isBarcodeRequest': False, 'request_id': '0a6e14d3-da2f-4ad4-99e3-2b9838af2832-HDSS2606A', 'priority': 1, 'rushReason': 'NA', 'enableVMSRestAPI': True, 'reEncode': True, 'present_in_central_repo': False, 'material_id': None, 'video_material_id': None, 'source': 's3', 'parent_request_id': 'f87ab600-8288-11f0-90d6-12d58a490a2b-201703923-PTSFASTSEG2608T1', 'dsid': 'HDSS2606A', 'Repository': 'vidispine', 'file': 'HDSS2606A.scc', 'kind': '', 'lineItemId': '201703923', 'video_file': 'HDSS2606A.mov', 'status': 'Succeeded', 'sst_id': '', 'isMetadataExtractionRequired': True}


class MockStepFunction:
    def __init__(self):
        pass

    def send_task_success(self, *args, **kwargs):
        return True


@pytest.mark.parametrize("event, context", [(check_file_in_s3_request_1, 'context1')])
def test_check_file_in_s3_bucket(monkeypatch, event, context):
    try:
        #setup_mock_request()
        monkeypatch.setenv('epd_host', 'http://endpoint-service.use1.stage.aws.viacbs.tech')
        monkeypatch.setenv('wfc_host', 'http://workflow-config-service.use1.prod.aws.viacbs.tech')
        monkeypatch.setenv('stage', 'uat')

        from functions import check_file_in_s3_bucket

        # Mock dependencies
        monkeypatch.setattr(check_file_in_s3_bucket,"get_files", lambda *args, **kwargs:[{"Key":"HDSS2606A.mov","Size":"10KB","LastModified":""},{"Key":"HDSS2606A.scc","Size":"10KB","LastModified":""},{"Key":"HDSS2606B.mov","Size":"10KB","LastModified":""},{"Key":"HDSS2606B.scc","Size":"10KB","LastModified":""}] )
        monkeypatch.setattr(check_file_in_s3_bucket, "get_records_by_primary_key", lambda *args, **kwargs: None)
        monkeypatch.setattr(check_file_in_s3_bucket, "store_data_in_table", lambda *args, **kwargs: None)

        check_file_in_s3_response = check_file_in_s3_bucket.handler(event, context)
        check_file_in_s3_response.pop("stepInfo")
        check_file_in_s3_response.pop("correlationData")
        print("Check File in S3 Response: ", check_file_in_s3_response)
        ddiff = DeepDiff(check_file_in_s3_response, expectedCheckFileRequest, ignore_order=True)
        assert not ddiff

    except Exception as e:
        print("Exception while executing check file in s3: ", e)
        assert False