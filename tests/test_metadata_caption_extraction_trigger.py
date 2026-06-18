import json
import boto3
import pytest
from deepdiff import DeepDiff

with open('tests/requests/csvToJsonConversion.json', 'r') as f:
    segmentation_request1 = json.loads(f.read())

with open('tests/requests/metadataCaptionInvokerJSON.json', 'r') as f:
    segmentation_request2 = json.loads(f.read())

with open('tests/requests/HDSS2606A.csv', mode='r', encoding='utf-8') as f:
    reader = f.read()

with open('tests/requests/JsonData.json', 'r') as f:
    json_file_data = json.loads(f.read())

file_rename_lookup_csv_data = [{"Asset Series Name":"A-LEAGUE","Asset Episode Name":"MacarthurFC v CentralCoastMariners","DSID":"HDPPLUSALS252005FULL1","Audio":""},{"Asset Series Name":"WORLDCUP","Asset Episode Name":"WORLDCUP_Match_Replay_Costa_de_Marfil_Ecuador","DSID":"HDPPLUSWRC26011A","Audio":""},{"Asset Series Name":"WORLDCUP","Asset Episode Name":"WORLDCUP_Match_Replay_Costa_de_Marfil_Ecuador_Narracion_Ecuatoriana","DSID":"HDPPLUSWRC26012A","Audio":"Narracion_Ecuatoriana"},{"Asset Series Name":"WORLDCUP","Asset Episode Name":"WORLDCUP_Match_Replay_Costa_de_Marfil_Ecuador_Narracion_Ecuatoriana","DSID":"HDPPLUSWRC26011A","Audio":""}, {"Asset Series Name": "Mexico Backfill", "Asset Episode Name": "UFC_Fight_Night_Shauna_Bannon_vs_Nicolle_Caliari_Prelims_09A18_en-US.mp4", "DSID": "HDPPLUSUFF261101X1.mp4", "Audio": ""}]

request3 = {'Records': [{'messageId': '01c31ecf-7512-4389-ab85-a571abac8f1f', 'receiptHandle': 'AQEBtV04USCo/LZOjg2hs1txIptpDRGE6BmCHajUkYVv7CLbBx+9autsTIJroIG9ms195JOKueW+gqKJD2kQ6ZfD9CUshgkP+hTgRuu2MLOKi/lTU+BxZt7MSQfnj8xCEb6tAuN2fiTuwW3rk1R167d5XxiSK2Qe3kp5hv2+LVlzB882Lh4N23yjyvAcIdgBAMaEk7W5BaXGhyq3H4Crf9lzaXC+Jk6nv0ZdDTziU6dGwDwoYS1tyBMSpVPFR3YJqoSIkpJ2t2+HVBN7VG3iO8gGNWzU77fhPjhbyqt3VtF6NopBV8L9MJL3GheK6ISVQ2enBFls4CRTebRYMZZgqR6EwA==', 'body': '{"correlationData": {"executionId": "3eea56ed-0687-4c47-8fd7-37d70e86298e", "file_path": "s3://fasttrack-submission-master-storage-uat-us-east-1/HDJ30072A1_Rename.mxf", "file": "HDJ30072A1_Rename.mxf", "lineItemId": "1764150544", "id": "HDJ30072A1_Rename", "request_asset_obj": "{\\"request_id\\": \\"HDJ30072A1_Rename.mxf\\", \\"dsid\\": \\"HDJ30072A1_Rename\\", \\"assetType\\": \\"video\\", \\"s3Bucket\\": \\"fasttrack-submission-master-storage-uat-us-east-1\\", \\"file\\": \\"HDJ30072A1_Rename.mxf\\", \\"isMetadataExtractionRequired\\": true, \\"response_queue\\": \\"https://sqs.us-east-1.amazonaws.com/625692169445/uwf-uat-fasttrack-metadata-caption-extraction-response.fifo\\", \\"isCaptionExtractionRequired\\": true, \\"executionId\\": \\"7bae2bda-c67a-4d7d-bf7b-81a187233564-1764150544-HDJ30072A1_Rename\\", \\"lineItemId\\": \\"1764150544\\", \\"metadata\\": {\\"s3://fasttrack-submission-master-storage-uat-us-east-1/HDJ30072A1_Rename.mxf\\": {\\"audioBitsPerSample\\": \\"24\\", \\"audioSampleRate\\": \\"48000\\", \\"chromaSubsampling\\": \\"4:2:2\\", \\"colorSpace\\": \\"YUV\\", \\"dropFrame\\": \\"True\\", \\"duration\\": \\"733.299\\", \\"fileExtension\\": \\"mxf\\", \\"fileFormat\\": \\"MXF\\", \\"fileRuntime\\": \\"00:12:13.299\\", \\"fileSize\\": \\"5062247848\\", \\"frameCount\\": \\"21977\\", \\"frameRate\\": \\"29.97\\", \\"height\\": \\"1080\\", \\"pictureAverageFrameRate\\": \\"29.97\\", \\"pictureBitRate\\": \\"50000000\\", \\"pictureCodec\\": \\"MPEG Video\\", \\"pictureCodecIdentifier\\": \\"0D01030102046001-0401020201040300\\", \\"pictureDisplayAspectRatio\\": \\"16:9\\", \\"pictureFrameRate\\": \\"29.97\\", \\"pictureHeight\\": \\"1080\\", \\"pictureWidth\\": \\"1920\\", \\"pixelAspectRatio\\": \\"1.000\\", \\"primaryAudioCodec\\": \\"PCM\\", \\"scanType\\": \\"Interlaced\\", \\"startSmpte\\": \\"01:00:40;26\\", \\"startTimecode\\": \\"01:00:40;26\\", \\"timedTextLanguages\\": [\\"en\\", \\"en\\"], \\"timedTextStreamCount\\": \\"2\\", \\"trackChannels\\": [1, 1, 1, 1], \\"videoBitDepth\\": \\"8\\", \\"videoStartTime\\": \\"3640.904\\", \\"width\\": \\"1920\\", \\"audioPid\\": [3, 4, 5, 6]}}, \\"status\\": \\"Succeeded\\"}", "request_id": "HDJ30072A1_Rename.mxf", "wfResponseSqs": "https://sqs.us-east-1.amazonaws.com/625692169445/uwf-uat-fasttrack-caption-extraction-response.fifo", "assetType": "video"}, "sst_id": "sst-uat-us-east-1-e6e380f8-16d5-4ab8-b17f-1e2508a6a072", "status": "Succeeded", "percentageComplete": 100, "kind": "timed-text-convert", "executionId": "7bae2bda-c67a-4d7d-bf7b-81a187233564-1764150544-HDJ30072A1_Rename", "metadata": {"s3://fasttrack-submission-master-storage-uat-us-east-1/HDJ30072A1_Rename.mxf": {"audioBitsPerSample": "24", "audioSampleRate": "48000", "chromaSubsampling": "4:2:2", "colorSpace": "YUV", "dropFrame": "True", "duration": "733.299", "fileExtension": "mxf", "fileFormat": "MXF", "fileRuntime": "00:12:13.299", "fileSize": "5062247848", "frameCount": "21977", "frameRate": "29.97", "height": "1080", "pictureAverageFrameRate": "29.97", "pictureBitRate": "50000000", "pictureCodec": "MPEG Video", "pictureCodecIdentifier": "0D01030102046001-0401020201040300", "pictureDisplayAspectRatio": "16:9", "pictureFrameRate": "29.97", "pictureHeight": "1080", "pictureWidth": "1920", "pixelAspectRatio": "1.000", "primaryAudioCodec": "PCM", "scanType": "Interlaced", "startSmpte": "01:00:40;26", "startTimecode": "01:00:40;26", "timedTextLanguages": ["en", "en"], "timedTextStreamCount": "2", "trackChannels": [1, 1, 1, 1], "videoBitDepth": "8", "videoStartTime": "3640.904", "width": "1920", "audioPid": [3, 4, 5, 6]}}, "request_id": "HDJ30072A1_Rename.mxf", "dsid": "HDJ30072A1_Rename", "assetType": "video", "s3Bucket": "fasttrack-submission-master-storage-uat-us-east-1", "file": "HDJ30072A1_Rename.mxf", "isMetadataExtractionRequired": true, "response_queue": "https://sqs.us-east-1.amazonaws.com/625692169445/uwf-uat-fasttrack-metadata-caption-extraction-response.fifo", "isCaptionExtractionRequired": true, "lineItemId": "1764150544", "source": "s3", "outputParams": {"state": "Completed", "status": "Completed"}}', 'attributes': {'ApproximateReceiveCount': '1', 'AWSTraceHeader': 'Root=1-6926cd0e-481c2a3410d9a18e11c70693;Parent=695159bd91facb6e;Sampled=0;Lineage=2:31adf65b:0', 'SentTimestamp': '1764150950561', 'SequenceNumber': '18898366717053167616', 'MessageGroupId': 'uwf-fasttrack-utility', 'SenderId': 'AROAZDLRI2TS2E7BLLOOZ:uwf-fasttrack-utility-uat-sendFinalResponse', 'MessageDeduplicationId': '8fefa119-b209-4c71-aff2-ce64f6002de7', 'ApproximateFirstReceiveTimestamp': '1764150950561'}, 'messageAttributes': {}, 'md5OfBody': '5de3fa89915b8a9fd63345d20899eaf3', 'eventSource': 'aws:sqs', 'eventSourceARN': 'arn:aws:sqs:us-east-1:625692169445:uwf-uat-fasttrack-metadata-caption-extraction-response.fifo', 'awsRegion': 'us-east-1'}]}
request4 = {'Records': [{'messageId': '01c31ecf-7512-4389-ab85-a571abac8f1f', 'receiptHandle': 'AQEBtV04USCo/LZOjg2hs1txIptpDRGE6BmCHajUkYVv7CLbBx+9autsTIJroIG9ms195JOKueW+gqKJD2kQ6ZfD9CUshgkP+hTgRuu2MLOKi/lTU+BxZt7MSQfnj8xCEb6tAuN2fiTuwW3rk1R167d5XxiSK2Qe3kp5hv2+LVlzB882Lh4N23yjyvAcIdgBAMaEk7W5BaXGhyq3H4Crf9lzaXC+Jk6nv0ZdDTziU6dGwDwoYS1tyBMSpVPFR3YJqoSIkpJ2t2+HVBN7VG3iO8gGNWzU77fhPjhbyqt3VtF6NopBV8L9MJL3GheK6ISVQ2enBFls4CRTebRYMZZgqR6EwA==', 'body': '{"correlationData": {"executionId": "3eea56ed-0687-4c47-8fd7-37d70e86298e", "file_path": "s3://fasttrack-submission-master-storage-uat-us-east-1/HDJ30072A1_Rename.mxf", "file": "HDJ30072A1_Rename.mxf", "lineItemId": "1764150544", "id": "HDJ30072A1_Rename", "request_asset_obj": "{\\"request_id\\": \\"HDJ30072A1_Rename.mxf\\", \\"dsid\\": \\"HDJ30072A1_Rename\\", \\"assetType\\": \\"video\\", \\"s3Bucket\\": \\"fasttrack-submission-master-storage-uat-us-east-1\\", \\"file\\": \\"HDJ30072A1_Rename.mxf\\", \\"isMetadataExtractionRequired\\": true, \\"response_queue\\": \\"https://sqs.us-east-1.amazonaws.com/625692169445/uwf-uat-fasttrack-metadata-caption-extraction-response.fifo\\", \\"isCaptionExtractionRequired\\": true, \\"executionId\\": \\"7bae2bda-c67a-4d7d-bf7b-81a187233564-1764150544-HDJ30072A1_Rename\\", \\"lineItemId\\": \\"1764150544\\", \\"metadata\\": {\\"s3://fasttrack-submission-master-storage-uat-us-east-1/HDJ30072A1_Rename.mxf\\": {\\"audioBitsPerSample\\": \\"24\\", \\"audioSampleRate\\": \\"48000\\", \\"chromaSubsampling\\": \\"4:2:2\\", \\"colorSpace\\": \\"YUV\\", \\"dropFrame\\": \\"True\\", \\"duration\\": \\"733.299\\", \\"fileExtension\\": \\"mxf\\", \\"fileFormat\\": \\"MXF\\", \\"fileRuntime\\": \\"00:12:13.299\\", \\"fileSize\\": \\"5062247848\\", \\"frameCount\\": \\"21977\\", \\"frameRate\\": \\"29.97\\", \\"height\\": \\"1080\\", \\"pictureAverageFrameRate\\": \\"29.97\\", \\"pictureBitRate\\": \\"50000000\\", \\"pictureCodec\\": \\"MPEG Video\\", \\"pictureCodecIdentifier\\": \\"0D01030102046001-0401020201040300\\", \\"pictureDisplayAspectRatio\\": \\"16:9\\", \\"pictureFrameRate\\": \\"29.97\\", \\"pictureHeight\\": \\"1080\\", \\"pictureWidth\\": \\"1920\\", \\"pixelAspectRatio\\": \\"1.000\\", \\"primaryAudioCodec\\": \\"PCM\\", \\"scanType\\": \\"Interlaced\\", \\"startSmpte\\": \\"01:00:40;26\\", \\"startTimecode\\": \\"01:00:40;26\\", \\"timedTextLanguages\\": [\\"en\\", \\"en\\"], \\"timedTextStreamCount\\": \\"2\\", \\"trackChannels\\": [1, 1, 1, 1], \\"videoBitDepth\\": \\"8\\", \\"videoStartTime\\": \\"3640.904\\", \\"width\\": \\"1920\\", \\"audioPid\\": [3, 4, 5, 6]}}, \\"status\\": \\"Succeeded\\"}", "request_id": "HDJ30072A1_Rename.mxf", "wfResponseSqs": "https://sqs.us-east-1.amazonaws.com/625692169445/uwf-uat-fasttrack-caption-extraction-response.fifo", "assetType": "video"}, "sst_id": "sst-uat-us-east-1-e6e380f8-16d5-4ab8-b17f-1e2508a6a072", "status": "Succeeded", "percentageComplete": 100, "kind": "timed-text-convert", "executionId": "7bae2bda-c67a-4d7d-bf7b-81a187233564-1764150544-HDJ30072A1_Rename", "metadata": {"s3://fasttrack-submission-master-storage-uat-us-east-1/HDJ30072A1_Rename.mxf": {"audioBitsPerSample": "24", "audioSampleRate": "48000", "chromaSubsampling": "4:2:2", "colorSpace": "YUV", "dropFrame": "True", "duration": "733.299", "fileExtension": "mxf", "fileFormat": "MXF", "fileRuntime": "00:12:13.299", "fileSize": "5062247848", "frameCount": "21977", "frameRate": "29.97", "height": "1080", "pictureAverageFrameRate": "29.97", "pictureBitRate": "50000000", "pictureCodec": "MPEG Video", "pictureCodecIdentifier": "0D01030102046001-0401020201040300", "pictureDisplayAspectRatio": "16:9", "pictureFrameRate": "29.97", "pictureHeight": "1080", "pictureWidth": "1920", "pixelAspectRatio": "1.000", "primaryAudioCodec": "PCM", "scanType": "Interlaced", "startSmpte": "01:00:40;26", "startTimecode": "01:00:40;26", "timedTextLanguages": ["en", "en"], "timedTextStreamCount": "2", "trackChannels": [1, 1, 1, 1], "videoBitDepth": "8", "videoStartTime": "3640.904", "width": "1920", "audioPid": [3, 4, 5, 6]}}, "request_id": "HDJ30072A1_Rename.mxf", "dsid": "HDJ30072A1_Rename", "assetType": "video", "s3Bucket": "fasttrack-submission-master-storage-uat-us-east-1", "file": "HDJ30072A1_Rename.mxf", "isMetadataExtractionRequired": true, "response_queue": "https://sqs.us-east-1.amazonaws.com/625692169445/uwf-uat-fasttrack-metadata-caption-extraction-response.fifo", "isCaptionExtractionRequired": true, "lineItemId": "1764150544", "source": "s3", "outputParams": {"state": "Completed", "status": "Failed"}}', 'attributes': {'ApproximateReceiveCount': '1', 'AWSTraceHeader': 'Root=1-6926cd0e-481c2a3410d9a18e11c70693;Parent=695159bd91facb6e;Sampled=0;Lineage=2:31adf65b:0', 'SentTimestamp': '1764150950561', 'SequenceNumber': '18898366717053167616', 'MessageGroupId': 'uwf-fasttrack-utility', 'SenderId': 'AROAZDLRI2TS2E7BLLOOZ:uwf-fasttrack-utility-uat-sendFinalResponse', 'MessageDeduplicationId': '8fefa119-b209-4c71-aff2-ce64f6002de7', 'ApproximateFirstReceiveTimestamp': '1764150950561'}, 'messageAttributes': {}, 'md5OfBody': '5de3fa89915b8a9fd63345d20899eaf3', 'eventSource': 'aws:sqs', 'eventSourceARN': 'arn:aws:sqs:us-east-1:625692169445:uwf-uat-fasttrack-metadata-caption-extraction-response.fifo', 'awsRegion': 'us-east-1'}]}

req_info1 = [{'captionExtractionStatus': 'Succeeded', 'checkAssetsData': '{"dubbedLanguagesCard": null, "editCRID": null, "downConvertAspectRatio": "16:9", "requestType": "Program Segment", "languages": ["en-US"], "dsid": "HDJ30072A1_Rename", "audioLanguage": ["en-US"], "stitchGrpahics": [], "fallbackProviderDetails": {"path": "", "prefixType": "dsid", "flightStartTime": "2025-12-10T00:00:00-05:00", "selection": "dateAscending", "requestType": null, "prefix": "HDJ30072A1_Rename", "waitTillForFastTrack": "1800", "language": null, "type": "Video", "jobType": "{\\"video\\":[\\"mov\\",\\"mxf\\"],\\"caption\\":[\\"scc\\",\\"timed text\\",\\"timedtext\\"],\\"subtitle\\":[\\"scc\\",\\"vtt\\"], \\"metadata\\": [\\"json\\"]}", "s3Bucket": "fasttrack-submission-master-storage-uat-us-east-1"}, "skipDownload": false, "headPaddingFrames": "60", "assetType": "video", "timeOut": null, "isDependentMaterialOptional": false, "provider": "Vidispine", "tailPaddingFrames": "15", "assetId": "HDJ30072A1", "chooseAlternateSource": true, "assetTitle": "The Daily Show (30004) January 9, 2025 [HD Multiplatform] HD Multiplatform", "renditionDSID": null, "restorePath": "s3://uwf-fsp-wip-uat-us-east-1/cachedLocation", "timeIn": null, "downConvert": true, "fallBackProvider": "S3", "responseQueue": "https://sqs.us-east-1.amazonaws.com/625692169445/uwf-uat-smart-retrieval-response-shared10", "allowSubmissionMaster": false, "delay": 0, "enableDubCardRestAPICallLogic": "true", "isVMSRequest": false, "isBarcodeRequest": false, "request_id": "e21799dd-418a-4517-bfdc-7536da68dbd6-HDJ30072A1", "priority": 1, "rushReason": "NA", "correlationData": {"externalReferenceId": "201757195_201757202", "correlationData": "FTS3Sti261104_c5e4d999-79cd-463a-ac1b-54d792fe517d", "processInstanceId": "e32c60cb-caab-11f0-bf2d-06df8444800f", "workorderCode": "FTS3Sti261104", "sourceSystem": "UWF4", "ignoreErrorAndProcess": true}, "enableVMSRestAPI": true, "reEncode": true, "present_in_central_repo": false, "material_id": null, "video_material_id": null, "source": "s3", "parent_request_id": "e32c60cb-caab-11f0-bf2d-06df8444800f-201757202-FTS3Sti261104", "stepInfo": [{"requestSentOn": 1764150038722, "requestCompletedOn": 1764150041384, "step": "Check asset in vidispine"}], "Repository": "vidispine", "response_queue": "https://sqs.us-east-1.amazonaws.com/625692169445/uwf-uat-smart-retrieval-check-assets-in-s3-response.fifo", "isFilePresent": false}', 'checkAssetsTaskToken': 'AQCEAAAAKgAAAAMAAAAAAAAAATk8cFIlEYLtSA7pUmtICmAqi9NiXzeOke9ifAo4Xs4aSeUdesjSJU/xvhw+i/RFv5a/d3HHIJC3mLtIxZRSmZiUD/RKst5IaTcWq1VCnizFi3ob8m3gPMynK4zZG9c4BZFXgC6xy9T1fIihOdxMwrsWanl9aZwhnh2WgS6oL4FmHI0CJfyJCeyKFbPkOEtoMxAt2yUNJLESzDtUX7iBG4o0JB5c9fsQrmLdFALtOAJwhMSx7u36cyNSXq9zOqMt1EO53f/0MsVPOgs4S/++Flmx0/jCypEtJn8vCIPV54JneV+c+7FQdllgkMnu83LKIzF0tNA2faI/jR96au1d1X32FzYcbX7zX5m/SXcVSS2GM/5aA66R+LlFcznCgmbLtiTugM4XHLi4as3jQiLw8TYx75IG0K7KCXdWeLvoSlWB8vNfd4zz3jY7PkpiMNhXqfDl0Gqv0/OAle1oWHr1hDmrh2jjnEHQZTWsDr68jzq0m2tQaOEjyNWzIxF4VIgwoAz8wMDveecjHJj80OjSZGZXU1AALQPAJVdBpyhDBvZTXszu3zZ0vipzlSzVQjHcN8mcfdQTMUMfk+72EOJ/+8YtXxtIvivpRcMisgxOcNtnat7sR2oYU3Ef9BpTu6iYRMFR', 'fasttrackStatus': 'Succeeded', 'fileName': 'HDJ30072A1_Rename.mxf', 'lineItemId': '201757202', 'metadataExtractionResponse': '{"s3://fasttrack-submission-master-storage-uat-us-east-1/HDJ30072A1_Rename.mxf": {"audioBitsPerSample": "24", "audioSampleRate": "48000", "chromaSubsampling": "4:2:2", "colorSpace": "YUV", "dropFrame": "True", "duration": "733.299", "fileExtension": "mxf", "fileFormat": "MXF", "fileRuntime": "00:12:13.299", "fileSize": "5062247848", "frameCount": "21977", "frameRate": "29.97", "height": "1080", "pictureAverageFrameRate": "29.97", "pictureBitRate": "50000000", "pictureCodec": "MPEG Video", "pictureCodecIdentifier": "0D01030102046001-0401020201040300", "pictureDisplayAspectRatio": "16:9", "pictureFrameRate": "29.97", "pictureHeight": "1080", "pictureWidth": "1920", "pixelAspectRatio": "1.000", "primaryAudioCodec": "PCM", "scanType": "Interlaced", "startSmpte": "01:00:40;26", "startTimecode": "01:00:40;26", "timedTextLanguages": ["en", "en"], "timedTextStreamCount": "2", "trackChannels": [1, 1, 1, 1], "videoBitDepth": "8", "videoStartTime": "3640.904", "width": "1920", "audioPid": [3, 4, 5, 6]}}', 'metadataExtractionStatus': 'Succeeded', 'omfOrderId': '201757195', 'workOrderCode': 'FTS3Sti261104', 'dsid': 'HDJ30072A1_Rename'}]
expected_stored_request = json_file_data
expected_stored_request1 = {'request_id': 'HDSS2606ATest.json', 'dsid': 'HDSS2606ATest', 'assetType': '', 's3Bucket': 'fasttrack-submission-master-storage-uat-us-east-1', 'file': 'HDSS2606ATest.json', 'response_queue': None, 'executionId': 'b67cde86-7102-4569-b921-c1c9d5ce7a0c-1763559810-HDSS2606ATest', 'lineItemId': '1763559810'}
expected_stored_request2 = {'dubbedLanguagesCard': None, 'editCRID': None, 'downConvertAspectRatio': '16:9', 'requestType': 'Program Segment', 'languages': ['en-US'], 'dsid': 'HDJ30072A1_Rename', 'audioLanguage': ['en-US'], 'stitchGrpahics': [], 'fallbackProviderDetails': {'path': '', 'prefixType': 'dsid', 'flightStartTime': '2025-12-10T00:00:00-05:00', 'selection': 'dateAscending', 'requestType': None, 'prefix': 'HDJ30072A1_Rename', 'waitTillForFastTrack': '1800', 'language': None, 'type': 'Video', 'jobType': '{"video":["mov","mxf"],"caption":["scc","timed text","timedtext"],"subtitle":["scc","vtt"], "metadata": ["json"]}', 's3Bucket': 'fasttrack-submission-master-storage-uat-us-east-1'}, 'skipDownload': False, 'headPaddingFrames': '60', 'assetType': 'video', 'timeOut': None, 'isDependentMaterialOptional': False, 'provider': 'Vidispine', 'tailPaddingFrames': '15', 'assetId': 'HDJ30072A1', 'chooseAlternateSource': True, 'assetTitle': 'The Daily Show (30004) January 9, 2025 [HD Multiplatform] HD Multiplatform', 'renditionDSID': None, 'restorePath': 's3://uwf-fsp-wip-uat-us-east-1/cachedLocation', 'timeIn': None, 'downConvert': True, 'fallBackProvider': 'S3', 'responseQueue': 'https://sqs.us-east-1.amazonaws.com/625692169445/uwf-uat-smart-retrieval-response-shared10', 'allowSubmissionMaster': False, 'delay': 0, 'enableDubCardRestAPICallLogic': 'true', 'isVMSRequest': False, 'isBarcodeRequest': False, 'request_id': 'e21799dd-418a-4517-bfdc-7536da68dbd6-HDJ30072A1', 'priority': 1, 'rushReason': 'NA', 'correlationData': {'externalReferenceId': '201757195_201757202', 'correlationData': 'FTS3Sti261104_c5e4d999-79cd-463a-ac1b-54d792fe517d', 'processInstanceId': 'e32c60cb-caab-11f0-bf2d-06df8444800f', 'workorderCode': 'FTS3Sti261104', 'sourceSystem': 'UWF4', 'ignoreErrorAndProcess': True, 'assetType': 'video', 'fileName': 'HDJ30072A1_Rename.mxf', 'request_asset_obj': '{"dubbedLanguagesCard": null, "editCRID": null, "downConvertAspectRatio": "16:9", "requestType": "Program Segment", "languages": ["en-US"], "dsid": "HDJ30072A1_Rename", "audioLanguage": ["en-US"], "stitchGrpahics": [], "fallbackProviderDetails": {"path": "", "prefixType": "dsid", "flightStartTime": "2025-12-10T00:00:00-05:00", "selection": "dateAscending", "requestType": null, "prefix": "HDJ30072A1_Rename", "waitTillForFastTrack": "1800", "language": null, "type": "Video", "jobType": "{\\"video\\":[\\"mov\\",\\"mxf\\"],\\"caption\\":[\\"scc\\",\\"timed text\\",\\"timedtext\\"],\\"subtitle\\":[\\"scc\\",\\"vtt\\"], \\"metadata\\": [\\"json\\"]}", "s3Bucket": "fasttrack-submission-master-storage-uat-us-east-1"}, "skipDownload": false, "headPaddingFrames": "60", "assetType": "video", "timeOut": null, "isDependentMaterialOptional": false, "provider": "Vidispine", "tailPaddingFrames": "15", "assetId": "HDJ30072A1", "chooseAlternateSource": true, "assetTitle": "The Daily Show (30004) January 9, 2025 [HD Multiplatform] HD Multiplatform", "renditionDSID": null, "restorePath": "s3://uwf-fsp-wip-uat-us-east-1/cachedLocation", "timeIn": null, "downConvert": true, "fallBackProvider": "S3", "responseQueue": "https://sqs.us-east-1.amazonaws.com/625692169445/uwf-uat-smart-retrieval-response-shared10", "allowSubmissionMaster": false, "delay": 0, "enableDubCardRestAPICallLogic": "true", "isVMSRequest": false, "isBarcodeRequest": false, "request_id": "e21799dd-418a-4517-bfdc-7536da68dbd6-HDJ30072A1", "priority": 1, "rushReason": "NA", "correlationData": {"externalReferenceId": "201757195_201757202", "correlationData": "FTS3Sti261104_c5e4d999-79cd-463a-ac1b-54d792fe517d", "processInstanceId": "e32c60cb-caab-11f0-bf2d-06df8444800f", "workorderCode": "FTS3Sti261104", "sourceSystem": "UWF4", "ignoreErrorAndProcess": true, "assetType": "video", "fileName": "HDJ30072A1_Rename.mxf"}, "enableVMSRestAPI": true, "reEncode": true, "present_in_central_repo": false, "material_id": null, "video_material_id": null, "source": "s3", "parent_request_id": "e32c60cb-caab-11f0-bf2d-06df8444800f-201757202-FTS3Sti261104", "stepInfo": [{"requestSentOn": 1764150038722, "requestCompletedOn": 1764150041384, "step": "Check asset in vidispine"}], "Repository": "vidispine", "response_queue": "https://sqs.us-east-1.amazonaws.com/625692169445/uwf-uat-smart-retrieval-check-assets-in-s3-response.fifo", "isFilePresent": false, "file": "HDJ30072A1_Rename.mxf", "status": "Succeeded", "sst_id": "", "kind": "", "isMetadataExtractionRequired": false, "fileName": "HDJ30072A1_Rename.mxf", "metadata": {"s3://fasttrack-submission-master-storage-uat-us-east-1/HDJ30072A1_Rename.mxf": {"audioBitsPerSample": "24", "audioSampleRate": "48000", "chromaSubsampling": "4:2:2", "colorSpace": "YUV", "dropFrame": "True", "duration": "733.299", "fileExtension": "mxf", "fileFormat": "MXF", "fileRuntime": "00:12:13.299", "fileSize": "5062247848", "frameCount": "21977", "frameRate": "29.97", "height": "1080", "pictureAverageFrameRate": "29.97", "pictureBitRate": "50000000", "pictureCodec": "MPEG Video", "pictureCodecIdentifier": "0D01030102046001-0401020201040300", "pictureDisplayAspectRatio": "16:9", "pictureFrameRate": "29.97", "pictureHeight": "1080", "pictureWidth": "1920", "pixelAspectRatio": "1.000", "primaryAudioCodec": "PCM", "scanType": "Interlaced", "startSmpte": "01:00:40;26", "startTimecode": "01:00:40;26", "timedTextLanguages": ["en", "en"], "timedTextStreamCount": "2", "trackChannels": [1, 1, 1, 1], "videoBitDepth": "8", "videoStartTime": "3640.904", "width": "1920", "audioPid": [3, 4, 5, 6]}}}'}, 'enableVMSRestAPI': True, 'reEncode': True, 'present_in_central_repo': False, 'material_id': None, 'video_material_id': None, 'source': 's3', 'parent_request_id': 'e32c60cb-caab-11f0-bf2d-06df8444800f-201757202-FTS3Sti261104', 'stepInfo': [{'requestSentOn': 1764150038722, 'requestCompletedOn': 1764150041384, 'step': 'Check asset in vidispine'}], 'Repository': 'vidispine', 'response_queue': 'https://sqs.us-east-1.amazonaws.com/625692169445/uwf-uat-smart-retrieval-check-assets-in-s3-response.fifo', 'isFilePresent': False, 'file': 'HDJ30072A1_Rename.mxf', 'status': 'Succeeded', 'sst_id': '', 'kind': '', 'isMetadataExtractionRequired': False, 'fileName': 'HDJ30072A1_Rename.mxf', 'metadata': {'s3://fasttrack-submission-master-storage-uat-us-east-1/HDJ30072A1_Rename.mxf': {'audioBitsPerSample': '24', 'audioSampleRate': '48000', 'chromaSubsampling': '4:2:2', 'colorSpace': 'YUV', 'dropFrame': 'True', 'duration': '733.299', 'fileExtension': 'mxf', 'fileFormat': 'MXF', 'fileRuntime': '00:12:13.299', 'fileSize': '5062247848', 'frameCount': '21977', 'frameRate': '29.97', 'height': '1080', 'pictureAverageFrameRate': '29.97', 'pictureBitRate': '50000000', 'pictureCodec': 'MPEG Video', 'pictureCodecIdentifier': '0D01030102046001-0401020201040300', 'pictureDisplayAspectRatio': '16:9', 'pictureFrameRate': '29.97', 'pictureHeight': '1080', 'pictureWidth': '1920', 'pixelAspectRatio': '1.000', 'primaryAudioCodec': 'PCM', 'scanType': 'Interlaced', 'startSmpte': '01:00:40;26', 'startTimecode': '01:00:40;26', 'timedTextLanguages': ['en', 'en'], 'timedTextStreamCount': '2', 'trackChannels': [1, 1, 1, 1], 'videoBitDepth': '8', 'videoStartTime': '3640.904', 'width': '1920', 'audioPid': [3, 4, 5, 6]}}}
stored_request = {}
actual_stored_request = {}
task_request = {}


def mock_store_request_to_s3(bucket_name, file_name, data):
    global stored_request
    stored_request = data

class MockStepFunction:
    def __init__(self):
        pass
    def send_task_success(self, *args, **kwargs):
        global task_request
        task_request = json.loads(kwargs['output'])
        return task_request

    def start_execution(self, *args, **kwargs):
        global actual_stored_request
        actual_stored_request = json.loads(kwargs['input'])
        return actual_stored_request



@pytest.mark.parametrize("event, context", [(segmentation_request1, 'context1')])
def test_csvToJsonConversion(monkeypatch, event, context):
    try:
        monkeypatch.setenv('epd_host', 'http://endpoint-service.use1.stage.aws.viacbs.tech')
        monkeypatch.setenv('sfArn','arn:aws:states:us-east-1:625692169445:stateMachine:uwf-uat-fasttrack-caption-conversion-state-machine-shared10')
        monkeypatch.setattr(boto3, 'client', lambda *args, **kwargs: MockStepFunction())
        from shared.utils import common_utils
        from functions import metadata_caption_extraction_trigger
        monkeypatch.setattr(metadata_caption_extraction_trigger,"read_from_s3_by_encoding", lambda *args, **kwargs:reader )
        monkeypatch.setattr(common_utils, "store_request_to_s3", mock_store_request_to_s3)
        metadata_caption_extraction_trigger.handler(event, context)
        ddiff = DeepDiff(stored_request, expected_stored_request, ignore_order=True)
        assert not ddiff
    except Exception as ex:
         print("Exception in csv to json conversion: ", ex)
         assert False

@pytest.mark.parametrize("event, context", [(segmentation_request2, 'context2')])
def test_metadataCaptionTrigger_s3(monkeypatch, event, context):
    try:
        monkeypatch.setenv('epd_host', 'http://endpoint-service.use1.stage.aws.viacbs.tech')
        monkeypatch.setenv('sfArn','arn:aws:states:us-east-1:625692169445:stateMachine:uwf-uat-fasttrack-caption-conversion-state-machine-shared10')
        monkeypatch.setenv('segmentation_details_table','uwf-uat-segmentation-details-table')
        monkeypatch.setattr(boto3, 'client', lambda *args, **kwargs: MockStepFunction())
        from shared.utils import common_utils
        from functions import metadata_caption_extraction_trigger
        monkeypatch.setattr(metadata_caption_extraction_trigger,"read_from_s3_by_encoding", lambda *args, **kwargs:None )
        monkeypatch.setattr(metadata_caption_extraction_trigger,"store_data_in_table", lambda *args, **kwargs:None )
        monkeypatch.setattr(common_utils, "store_request_to_s3", mock_store_request_to_s3)
        monkeypatch.setattr(metadata_caption_extraction_trigger,"get_records_by_primary_key", lambda *args, **kwargs:None )
        metadata_caption_extraction_trigger.handler(event, context)
        actual_stored_request.pop("executionId")
        expected_stored_request1.pop("executionId")
        actual_stored_request.pop("lineItemId")
        expected_stored_request1.pop("lineItemId")
        ddiff = DeepDiff(actual_stored_request, expected_stored_request1, ignore_order=True)
        assert not ddiff
    except Exception as ex:
         print("Exception in test metadata caption extraction: ", ex)
         assert False


@pytest.mark.parametrize("event, context", [(request3, 'context3'),(request4, 'context4')])
def test_metadataCaptionTrigger_sqs(monkeypatch, event, context):
    try:
        monkeypatch.setenv('epd_host', 'http://endpoint-service.use1.stage.aws.viacbs.tech')
        monkeypatch.setenv('sfArn','arn:aws:states:us-east-1:625692169445:stateMachine:uwf-uat-fasttrack-caption-conversion-state-machine-shared10')
        monkeypatch.setenv('segmentation_details_table','uwf-uat-segmentation-details-table')
        monkeypatch.setattr(boto3, 'client', lambda *args, **kwargs: MockStepFunction())
        from shared.utils import common_utils
        from functions import metadata_caption_extraction_trigger
        monkeypatch.setattr(metadata_caption_extraction_trigger,"read_from_s3_by_encoding", lambda *args, **kwargs:None )
        monkeypatch.setattr(metadata_caption_extraction_trigger,"store_data_in_table", lambda *args, **kwargs:None )
        monkeypatch.setattr(common_utils, "store_request_to_s3", mock_store_request_to_s3)
        monkeypatch.setattr(metadata_caption_extraction_trigger,"get_records_by_primary_key", lambda *args, **kwargs:req_info1 )
        metadata_caption_extraction_trigger.handler(event, context)
        ddiff = DeepDiff(task_request, expected_stored_request2, ignore_order=True)
        assert not ddiff
    except Exception as ex:
         print("Exception in test metadata caption extraction: ", ex)
         assert False


def test_metadataCaptionTrigger_s3_filerename_success(monkeypatch):
    try:
        monkeypatch.setenv('epd_host', 'http://endpoint-service.use1.stage.aws.viacbs.tech')
        monkeypatch.setenv('sfArn','arn:aws:states:us-east-1:625692169445:stateMachine:uwf-uat-fasttrack-caption-conversion-state-machine-shared10')
        monkeypatch.setenv('segmentation_details_table','uwf-uat-segmentation-details-table')
        monkeypatch.setenv('S3_STATIC_BUCKET','uwf-fsp-static-uat-us-east-1')
        monkeypatch.setenv('FILE_RENAME_LOOKUP_CSV', 'fasttrack/file_rename_lookup.csv')
        from shared.utils import common_utils
        monkeypatch.setattr(common_utils, "get_file_rename_lookup_csv_cached", lambda *args, **kwargs:file_rename_lookup_csv_data)
        filename = "A-LEAGUE_Match_Replay_MacarthurFC_CentralCoastMariners_6re5yzu_en-US.mp4"
        file_rename_require, new_filename = common_utils.get_file_rename_lookup(filename)
        assert file_rename_require == True
        assert new_filename == "HDPPLUSALS252005FULL1.mp4"
    except Exception as ex:
         print("Exception in test file rename logic", ex)
         assert False


def test_metadataCaptionTrigger_s3_filerename_fail(monkeypatch):
    try:
        monkeypatch.setenv('epd_host', 'http://endpoint-service.use1.stage.aws.viacbs.tech')
        monkeypatch.setenv('sfArn','arn:aws:states:us-east-1:625692169445:stateMachine:uwf-uat-fasttrack-caption-conversion-state-machine-shared10')
        monkeypatch.setenv('segmentation_details_table','uwf-uat-segmentation-details-table')
        monkeypatch.setenv('S3_STATIC_BUCKET','uwf-fsp-static-uat-us-east-1')
        monkeypatch.setenv('FILE_RENAME_LOOKUP_CSV', 'fasttrack/file_rename_lookup.csv')
        from shared.utils import common_utils
        monkeypatch.setattr(common_utils, "get_file_rename_lookup_csv_cached", lambda *args, **kwargs:file_rename_lookup_csv_data)
        filename = "HDPPLUSALS252005FULL1.mp4"
        file_rename_require, new_filename = common_utils.get_file_rename_lookup(filename)
        assert file_rename_require == False
        assert new_filename == ""
    except Exception as ex:
         print("Exception in test file rename logic", ex)
         assert False


def test_metadataCaptionTrigger_s3_filerename_ufc_success(monkeypatch):
    try:
        monkeypatch.setenv('epd_host', 'http://endpoint-service.use1.stage.aws.viacbs.tech')
        monkeypatch.setenv('sfArn','arn:aws:states:us-east-1:625692169445:stateMachine:uwf-uat-fasttrack-caption-conversion-state-machine-shared10')
        monkeypatch.setenv('segmentation_details_table','uwf-uat-segmentation-details-table')
        monkeypatch.setenv('S3_STATIC_BUCKET','uwf-fsp-static-uat-us-east-1')
        monkeypatch.setenv('FILE_RENAME_LOOKUP_CSV', 'fasttrack/file_rename_lookup.csv')
        from shared.utils import common_utils
        monkeypatch.setattr(common_utils, "get_file_rename_lookup_csv_cached", lambda *args, **kwargs: file_rename_lookup_csv_data)
        filename = "UFC_Fight_Night_Shauna_Bannon_vs_Nicolle_Caliari_Prelims_09A18_en-US.mp4"
        file_rename_require, new_filename = common_utils.get_file_rename_lookup(filename)
        assert file_rename_require == True
        assert new_filename == "HDPPLUSUFF261101X1.mp4"
    except Exception as ex:
         print("Exception in test UFC file rename logic", ex)
         assert False


def test_metadataCaptionTrigger_s3_filerename_worldcup_success(monkeypatch):
    try:
        monkeypatch.setenv('epd_host', 'http://endpoint-service.use1.stage.aws.viacbs.tech')
        monkeypatch.setenv('sfArn','arn:aws:states:us-east-1:625692169445:stateMachine:uwf-uat-fasttrack-caption-conversion-state-machine-shared10')
        monkeypatch.setenv('segmentation_details_table','uwf-uat-segmentation-details-table')
        monkeypatch.setenv('S3_STATIC_BUCKET','uwf-fsp-static-uat-us-east-1')
        monkeypatch.setenv('FILE_RENAME_LOOKUP_CSV', 'fasttrack/file_rename_lookup.csv')
        from shared.utils import common_utils
        monkeypatch.setattr(common_utils, "get_file_rename_lookup_csv_cached", lambda *args, **kwargs:file_rename_lookup_csv_data)
        filename = "WORLDCUP_Match_Replay_Costa_de_Marfil_Ecuador.mp4"
        file_rename_require, new_filename = common_utils.get_file_rename_lookup(filename)
        assert file_rename_require == True
        assert new_filename == "HDPPLUSWRC26011A.mp4"
    except Exception as ex:
         print("Exception in test file rename logic", ex)
         assert False


def test_metadataCaptionTrigger_s3_filerename_worldcup_audio_success(monkeypatch):
    try:
        monkeypatch.setenv('epd_host', 'http://endpoint-service.use1.stage.aws.viacbs.tech')
        monkeypatch.setenv('sfArn','arn:aws:states:us-east-1:625692169445:stateMachine:uwf-uat-fasttrack-caption-conversion-state-machine-shared10')
        monkeypatch.setenv('segmentation_details_table','uwf-uat-segmentation-details-table')
        monkeypatch.setenv('S3_STATIC_BUCKET','uwf-fsp-static-uat-us-east-1')
        monkeypatch.setenv('FILE_RENAME_LOOKUP_CSV', 'fasttrack/file_rename_lookup.csv')
        from shared.utils import common_utils
        monkeypatch.setattr(common_utils, "get_file_rename_lookup_csv_cached", lambda *args, **kwargs:file_rename_lookup_csv_data)
        filename = "WORLDCUP_Match_Replay_Costa_de_Marfil_Ecuador_Narracion_Ecuatoriana.mp4"
        file_rename_require, new_filename = common_utils.get_file_rename_lookup(filename)
        assert file_rename_require == True
        assert new_filename == "HDPPLUSWRC26012A.mp4"
    except Exception as ex:
         print("Exception in test file rename logic", ex)
         assert False


def test_metadataCaptionTrigger_s3_filerename_worldcup_fail(monkeypatch):
    try:
        monkeypatch.setenv('epd_host', 'http://endpoint-service.use1.stage.aws.viacbs.tech')
        monkeypatch.setenv('sfArn','arn:aws:states:us-east-1:625692169445:stateMachine:uwf-uat-fasttrack-caption-conversion-state-machine-shared10')
        monkeypatch.setenv('segmentation_details_table','uwf-uat-segmentation-details-table')
        monkeypatch.setenv('S3_STATIC_BUCKET','uwf-fsp-static-uat-us-east-1')
        monkeypatch.setenv('FILE_RENAME_LOOKUP_CSV', 'fasttrack/file_rename_lookup.csv')
        from shared.utils import common_utils
        monkeypatch.setattr(common_utils, "get_file_rename_lookup_csv_cached", lambda *args, **kwargs:file_rename_lookup_csv_data)
        filename = "WORLDCUP_Match_Replay_'Costa_de_Marfil_Ecuador_Narracion_Ecuatoriana.mp4"
        file_rename_require, new_filename = common_utils.get_file_rename_lookup(filename)
        assert file_rename_require == False
        assert new_filename == ""
    except Exception as ex:
        print("Exception in test file rename logic", ex)
        assert False