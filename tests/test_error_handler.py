import json
import boto3
import pytest
from deepdiff import DeepDiff

with open('tests/requests/errorHandler_request.json', 'r') as f:
    errorHandler_request1 = json.loads(f.read())

expected_response1 = {'dubbedLanguagesCard': None, 'editCRID': None, 'downConvertAspectRatio': '16:9', 'requestType': 'Program Segment', 'languages': ['en-US'], 'dsid': 'HDJ30119A1', 'stitchGrpahics': [], 'fallbackProviderDetails': {'isFastTrackCaptionConversion': True, 'path': '', 'prefixType': 'dsid', 'flightStartTime': '2025-09-29T10:30:00-05:00', 'selection': 'dateAscending', 'requestType': None, 'prefix': 'HDJ30119A1', 'waitTillForFastTrack': '1800', 'language': 'en-US', 'type': 'Caption', 'jobType': '{"video":["mov","mxf"],"caption":["scc","timed text","timedtext"],"subtitle":["scc","vtt"], "metadata": ["json"]}', 's3Bucket': 'fasttrack-submission-master-storage-uat-us-east-1'}, 'skipDownload': False, 'headPaddingFrames': '60', 'assetType': 'caption', 'timeOut': None, 'isDependentMaterialOptional': False, 'provider': 'Vidispine', 'tailPaddingFrames': '15', 'assetId': 'HDJ30119A1', 'chooseAlternateSource': False, 'assetTitle': 'The Daily Show (30004) January 9, 2025 [HD Multiplatform] HD Multiplatform', 'renditionDSID': None, 'restorePath': 's3://uwf-fsp-wip-uat-us-east-1/cachedLocation', 'timeIn': None, 'fallBackProvider': 'S3', 'responseQueue': 'https://sqs.us-east-1.amazonaws.com/625692169445/uwf-uat-smart-retrieval-response-shared10', 'allowSubmissionMaster': False, 'use_subtitle_source': True, 'delay': 60, 'enableDubCardRestAPICallLogic': 'true', 'isVMSRequest': False, 'isBarcodeRequest': False, 'request_id': 'eb97bc37-1a97-421a-a35b-74b0f4d2f3cc-HDJ30119A1', 'priority': 1, 'rushReason': 'NA', 'correlationData': {'externalReferenceId': '201752467_201752475', 'correlationData': 'FASTIMGT1_ca150352-545e-48b5-b2a4-592b4c606717', 'processInstanceId': 'b2b2e3f0-beed-11f0-90c5-06a775ca9979', 'workorderCode': 'FASTIMGT1', 'sourceSystem': 'UWF4', 'ignoreErrorAndProcess': True}, 'enableVMSRestAPI': True, 'reEncode': True, 'present_in_central_repo': False, 'material_id': None, 'video_material_id': None, 'source': None, 'parent_request_id': 'b2b2e3f0-beed-11f0-90c5-06a775ca9979-201752475-FASTIMGT1', 'stepInfo': [{'requestSentOn': 1762858935991, 'requestCompletedOn': 1762858936931, 'step': 'Check asset in vidispine'}], 'Repository': 'vidispine', 'response_queue': 'https://sqs.us-east-1.amazonaws.com/625692169445/uwf-ug-smart-retrieval-check-assets-in-s3-response.fifo', 'error': {'Error': 'Exception', 'Cause': '{"errorMessage": "No files found in Bucket fasttrack-submission-master-storage-uat-us-east-1 for Caption with HDJ30119A1", "errorType": "Exception", "requestId": "bbc5a928-8758-40ac-9b10-bc200a7000e8", "stackTrace": ["  File \\"/var/task/functions/check_file_in_s3_bucket.py\\", line 65, in handler\\n    raise Exception(f\'No files found in Bucket {bucket_name} for {s3_type} with {prefix}\')\\n"]}'}, 'errorMessage': 'No files found in Bucket fasttrack-submission-master-storage-uat-us-east-1 for Caption with HDJ30119A1'}

class MockStepFunction:
    def __init__(self):
        pass

    def send_task_success(self, *args, **kwargs):
        return True

    def send_message(self, *args, **kwargs):
        return "Response Message sent"

@pytest.mark.parametrize("event, context", [(errorHandler_request1, 'context1')])
def test_error_handler(monkeypatch, event, context):
    try:
        monkeypatch.setenv('epd_host', 'http://endpoint-service.use1.stage.aws.viacbs.tech')
        monkeypatch.setattr(boto3, 'client', lambda *args, **kwargs: MockStepFunction())
        from functions import error_handler
        errorHandler_response = error_handler.handler(event, context)
        diff = DeepDiff(expected_response1, errorHandler_response, ignore_order=True)
        assert not diff
    except Exception as ex:
        print("Exception: ", ex)
        assert False