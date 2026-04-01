import json
import boto3
import pytest
from deepdiff import DeepDiff
with open('tests/requests/segmentationRequest1.json', 'r') as f:
    segmentation_request1 = json.loads(f.read())


with open('tests/requests/HDSS2606A.json', 'r') as f:
    segmentation_file_response = json.loads(f.read())

expected_fasttrack_segmentation_response = {'isDependentMaterialOptional': True, 'languages': ['en-US', 'ko-KR', 'en-GB'], 'provider': 'vidispine', 'assetId': 'HDSS2606A', 'chooseAlternateSource': False, 'audioLanguage': ['en-US', 'ko-KR', 'en-GB'], 'restorePath': 's3://uwf-fsp-wip-uat-us-east-1/cachedLocation', 'fallBackProvider': 'S3', 'fallbackProviderDetails': {'path': '', 'prefixType': 'dsid', 'flightStartTime': '2025-06-24T00:00:00Z', 'selection': 'dateAscending', 'requestType': 'segmentation', 'prefix': 'HDSS2606A', 'waitTillForFastTrack': '1800', 'language': None, 'type': 'Video', 'jobType': '{"video":["mov","mxf"],"caption":["scc","timed text","timedtext"],"subtitle":["scc","vtt"],"metadata": ["json"]}', 's3Bucket': 'fasttrack-submission-master-storage-uat-us-east-1'}, 'skipDownload': False, 'assetType': 'video', 'responseQueue': 'https://sqs.us-east-1.amazonaws.com/625692169445/uwf-uat-smart-retrieval-response-shared10', 'enableNewVidispineAPI': True, 'allowSubmissionMaster': False, 'delay': 0, 'enableDubCardRestAPICallLogic': 'true', 'isVMSRequest': False, 'isBarcodeRequest': False, 'request_id': '89242ae3-a30c-42af-8109-d4aaf3702d50-HDSS2606A', 'priority': 1, 'rushReason': 'NA', 'correlationData': {'externalReferenceId': '201680417_201680418', 'correlationData': 'PTSFASTSEG1108T1_295d7f26-34fd-4f10-8177-d217b909e2cc', 'processInstanceId': '870efcf5-769b-11f0-86f7-124e73f1868b', 'workorderCode': 'PTSFASTSEG1108T1', 'sourceSystem': 'UWF4', 'ignoreErrorAndProcess': True}, 'enableVMSRestAPI': True, 'reEncode': True, 'present_in_central_repo': False, 'material_id': None, 'video_material_id': None, 'source': 's3', 'parent_request_id': '870efcf5-769b-11f0-86f7-124e73f1868b-201680418-PTSFASTSEG1108T1', 'dsid': 'HDSS2606A', 'stepInfo': [{'step': 'File Lookup in S3', 'requestSentOn': 1754907119582, 'requestCompletedOn': 1754907119582}], 'Repository': 'vidispine', 'file': 'HDSS2606A.mov', 'kind': '', 'lineItemId': '201680418', 'isMetadataExtractionRequired': True, 'isCaptionExtractionRequired': False, 'metadata': {'s3://fasttrack-submission-master-storage-uat-us-east-1/HDSS2606A.mov': {'audioBitsPerSample': '24', 'audioSampleRate': '48000', 'chromaSubsampling': '4:2:2', 'colorSpace': 'YUV', 'dropFrame': 'False', 'duration': '1439.104', 'fileExtension': 'mov', 'fileFormat': 'MOV', 'fileRuntime': '00:23:59.104', 'fileSize': '30836611128', 'frameCount': '34504', 'frameRate': '23.98', 'height': '1080', 'pictureAverageFrameRate': '23.98', 'pictureBitRate': '162196956', 'pictureCodec': 'ProRes', 'pictureCodecIdentifier': 'apch', 'pictureDisplayAspectRatio': '16:9', 'pictureFrameRate': '23.98', 'pictureHeight': '1080', 'pictureWidth': '1920', 'pixelAspectRatio': '1.000', 'primaryAudioCodec': 'PCM', 'scanType': 'Progressive', 'startSmpte': '00:58:27:00', 'startTimecode': '00:58:27:00', 'trackChannels': [1, 1, 1, 1, 1, 1, 1, 1], 'videoStartTime': '3510.507', 'width': '1920', 'audioPid': [2, 3, 4, 5, 6, 7, 8, 9], 'metadata_content': {'validatedSegments': {'occurrences': [{'category': 'Black', 'name': 'Black', 'location': {'start': '00:58:27:00', 'end': '00:58:29:23'}}, {'category': 'Bars and Tone', 'name': 'Bars and Tone', 'location': {'start': '00:58:30:00', 'end': '00:59:29:23'}}, {'category': 'Black', 'name': 'Black', 'location': {'start': '00:59:30:00', 'end': '00:59:39:23'}}, {'category': 'Head Slate', 'name': 'Head Slate', 'location': {'start': '00:59:40:00', 'end': '00:59:49:23'}}, {'category': 'Black', 'name': 'Black', 'location': {'start': '00:59:50:00', 'end': '00:59:59:23'}}, {'category': 'Company/Production Logo', 'name': 'Company/Production Logo', 'location': {'start': '01:00:00:00', 'end': '01:00:02:23'}}, {'category': 'Generic Intro', 'name': 'Generic Intro', 'location': {'start': '01:00:03:00', 'end': '01:00:34:23'}}, {'category': 'Skip Intro', 'name': 'Skip Intro', 'location': {'start': '01:00:03:00', 'end': '01:00:34:23'}}, {'category': 'Black', 'name': 'Black', 'location': {'start': '01:00:35:00', 'end': '01:00:36:23'}}, {'category': 'Program', 'name': 'Program', 'segmentDSID': 'HDSS2606A1', 'location': {'start': '01:00:37:00', 'end': '01:09:32:04'}}, {'category': 'Black', 'name': 'Black', 'location': {'start': '01:09:32:05', 'end': '01:09:34:02'}}, {'category': 'Program', 'name': 'Program', 'segmentDSID': 'HDSS2606A2', 'location': {'start': '01:09:34:03', 'end': '01:15:56:11'}}, {'category': 'Black', 'name': 'Black', 'location': {'start': '01:15:56:12', 'end': '01:15:58:10'}}, {'category': 'Program', 'name': 'Program', 'segmentDSID': 'HDSS2606A3', 'location': {'start': '01:15:58:11', 'end': '01:21:49:15'}}, {'category': 'Black', 'name': 'Black', 'location': {'start': '01:21:49:16', 'end': '01:21:51:13'}}, {'category': 'End Credits', 'name': 'End Credits', 'location': {'start': '01:21:51:14', 'end': '01:22:16:15'}}, {'category': 'Skip End Credits', 'name': 'Skip End Credits', 'location': {'start': '01:22:15:13', 'end': '01:22:21:15'}}, {'category': 'Copyright Card', 'name': 'Copyright Card', 'location': {'start': '01:22:16:16', 'end': '01:22:18:15'}}, {'category': 'Company/Production Logo', 'name': 'Company/Production Logo', 'location': {'start': '01:22:18:16', 'end': '01:22:21:15'}}], 'audioPrograms': [{'layout': 'Stereo', 'language': 'en-US', 'profanity': 'censored', 'music': True, 'effects': True, 'dialog': True, 'channelNumber': 1}]}}}}, 'metadata_file': 'HDSS2606A.json'}



class MockStepFunction:
    def __init__(self):
        pass

    def send_task_success(self, *args, **kwargs):
        return True

@pytest.mark.parametrize("event, context", [(segmentation_request1, 'context1')])
def test_segmentation_request(monkeypatch, event, context):
    try:
        monkeypatch.setenv('epd_host', 'http://endpoint-service.use1.stage.aws.viacbs.tech')
        monkeypatch.setattr(boto3, 'client', lambda *args, **kwargs: MockStepFunction())
        from functions import segmentation_information
        monkeypatch.setattr(segmentation_information, "check_file_exists_in_s3", lambda *args, **kwargs: True)
        monkeypatch.setattr(segmentation_information, "read_from_s3", lambda *args, **kwargs: segmentation_file_response)

        segmentation_response = segmentation_information.handler(event, context)
        print('Segmentation Response: ', segmentation_response)
        ddiff = DeepDiff(segmentation_response, expected_fasttrack_segmentation_response, ignore_order=True)
        assert not ddiff
    except Exception as ex:
        print("Exception while testing segmentation: ", ex)
        assert False


@pytest.mark.parametrize("event, context", [(segmentation_request1, 'context1')])
def test_segmentation_request_exception(monkeypatch, event, context):
    monkeypatch.setenv('epd_host','http://endpoint-service.use1.stage.aws.viacbs.tech')
    monkeypatch.setattr( boto3, 'client', lambda *args, **kwargs: MockStepFunction())

    from functions import segmentation_information
    monkeypatch.setattr(segmentation_information,"check_file_exists_in_s3",lambda *args, **kwargs: False)
    monkeypatch.setattr(segmentation_information,"read_from_s3", lambda *args, **kwargs: None )

    with pytest.raises(Exception) as e:
        segmentation_information.handler(event, context)
    print("Exception message: ", str(e.value))