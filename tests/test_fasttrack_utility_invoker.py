import json
import boto3
import pytest
from deepdiff import DeepDiff

from tests.test_error_handler import expected_response1

fasttrackRequest1 = {'Records': [{'messageId': '288bd869-6b43-4ad2-9ed7-2eda8377ffda', 'receiptHandle': 'AQEBJaOAGbBbnY8yVZjj5NRdkrC0Byo3V8dqYeF1Y/DcFP2n0C0QrSn2PEEgSXyo/qr/2eYKhnjCxCcQk3WgaCVAexfqFJlW/fQdCPbYI+TupYV/P4PZMPLsdW9zMqphhAdyQ4nM2cAUVGcpuUIFm/VMI7RTJxV88S2oTWU9VT+4iVpQ+zrcJU1YT95038Ycgm8EqKiFOhFOmkwwSxl6y5B78f2oQtX74rnI17nYUkTUmcBR9HpWx9FuOj56GB4lTfnT3R4ZdslQzKozo0JExNWP9W5B4cCBI7bpv+qh2Heni7i2i7UD//VbBx59mv3f7xpcU8FWFYb7xzMtQ1hNRHi7F2HfO+MRvHMvszmf47wMWJAJcnFINeHNT0bQsbxcw2Lo+uVhXeW5BiOv6deWPW8+or1rTNQ84zsZDP8X9V2Nx30=', 'body': '{"files":["s3:\\/\\/uwf-fsp-wip-uat-us-east-1\\/customized\\/PP_AMZN_ARTWORK\\/COMEDYCENTRAL_Image_Fail_test_series\\/COMEDYCENTRAL_Image_Fail_test_season_en-US_4x3.jpg"],"request_id":"236fe68b-4e8d-4984-a189-81f27a8c2a51-testCompDel03-201753458-image","materialType":"Image","fallbackProviderDetails":{"prefix":"COMEDYCENTRAL_Image_Fail_test_season_en-US_4x3","encodingPackageID":"FTS3StiImgFail301001S","prefixType":"dsid","type":"Image","flightStartTime":"2025-05-10T00:00:00Z","s3Bucket":"fasttrack-submission-master-storage-uat-us-east-1","jobType":"{\\"video\\":[\\"mov\\",\\"mxf\\"],\\"caption\\":[\\"scc\\",\\"timed text\\",\\"timedtext\\"],\\"subtitle\\":[\\"scc\\",\\"vtt\\"],\\"metadata\\": [\\"json\\"], \\"image\\": [\\"jpg\\", \\"jpeg\\", \\"png\\"]}"},"s3Bucket":"fasttrack-submission-master-storage-uat-us-east-1","correlationData":{"externalReferenceId":"201753455_201753458","correlationData":"testCompDel03_14df703e-fe1d-4a6e-9c8c-9e945a3e4c60","processInstanceId":"6295495b-bfd7-11f0-9528-06c235aa1eb9","workorderCode":"testCompDel03","sourceSystem":"UWF4","ignoreErrorAndProcess":false},"responseQueue":"https:\\/\\/sqs.us-east-1.amazonaws.com\\/625692169445\\/uwf-uat-activity-response-shared10"}', 'attributes': {'ApproximateReceiveCount': '1', 'SentTimestamp': '1762959232017', 'SenderId': 'AROAZDLRI2TS3S4K7VUQP:df7dd5989e26498da690eed2976b868f', 'ApproximateFirstReceiveTimestamp': '1762959243067'}, 'messageAttributes': {}, 'md5OfBody': '130fad81bb87c074b943c81fedb260b2', 'eventSource': 'aws:sqs', 'eventSourceARN': 'arn:aws:sqs:us-east-1:625692169445:uwf-uat-fasttrack-utility-request', 'awsRegion': 'us-east-1'}]}
expected_response1 = {'files': ['s3://uwf-fsp-wip-uat-us-east-1/customized/PP_AMZN_ARTWORK/COMEDYCENTRAL_Image_Fail_test_series/COMEDYCENTRAL_Image_Fail_test_season_en-US_4x3.jpg'], 'request_id': '236fe68b-4e8d-4984-a189-81f27a8c2a51-testCompDel03-201753458-image', 'materialType': 'Image', 'fallbackProviderDetails': {'prefix': 'COMEDYCENTRAL_Image_Fail_test_season_en-US_4x3', 'encodingPackageID': 'FTS3StiImgFail301001S', 'prefixType': 'dsid', 'type': 'Image', 'flightStartTime': '2025-05-10T00:00:00Z', 's3Bucket': 'fasttrack-submission-master-storage-uat-us-east-1', 'jobType': '{"video":["mov","mxf"],"caption":["scc","timed text","timedtext"],"subtitle":["scc","vtt"],"metadata": ["json"], "image": ["jpg", "jpeg", "png"]}'}, 's3Bucket': 'fasttrack-submission-master-storage-uat-us-east-1', 'correlationData': {'externalReferenceId': '201753455_201753458', 'correlationData': 'testCompDel03_14df703e-fe1d-4a6e-9c8c-9e945a3e4c60', 'processInstanceId': '6295495b-bfd7-11f0-9528-06c235aa1eb9', 'workorderCode': 'testCompDel03', 'sourceSystem': 'UWF4', 'ignoreErrorAndProcess': False}, 'responseQueue': 'https://sqs.us-east-1.amazonaws.com/625692169445/uwf-uat-activity-response-shared10', 'response_queue': 'https://sqs.us-east-1.amazonaws.com/625692169445/uwf-uat-activity-response-shared10'}
actual_response1 = {}
class MockStepFunction:
    def __init__(self):
        pass

    def send_task_success(self, *args, **kwargs):
        return True

    def send_message(self, *args, **kwargs):
        return "Response Message sent"

    def start_execution(self, *args, **kwargs):
        global actual_response1
        actual_response1 = json.loads(kwargs.get('input'))
        return {"executionArn": "arn:aws:states:us-east-1:123456789012:execution:stateMachineName:executionName", "startDate": "2024-06-01T12:00:00Z"}

@pytest.mark.parametrize("event, context", [(fasttrackRequest1, 'context1')])
def test_fasttrack_utility_invoker(monkeypatch, event, context):
    try:
        monkeypatch.setenv('epd_host', 'http://endpoint-service.use1.stage.aws.viacbs.tech')
        monkeypatch.setattr(boto3, 'client', lambda *args, **kwargs: MockStepFunction())
        from functions import fasttrack_utility_invoker
        sendFinalResponse_request1_response = fasttrack_utility_invoker.handler(event, context)

        diff = DeepDiff(actual_response1,expected_response1,ignore_order=True)
        assert not diff
    except Exception as ex:
        print("Exception while testing segmentation: ", ex)
        assert False