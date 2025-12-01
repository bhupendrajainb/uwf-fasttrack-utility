import json
import boto3
import pytest
from shared.CustomException import CustomException
from tests.test_fasttrack_utility_invoker import actual_response1, expected_response1

with open('tests/requests/send_final_response_request.json', 'r') as f:
    sendFileLookupResponse_request1 = json.loads(f.read())

actual_response1 = {}
expected_response1 = None
class MockStepFunction:
    def __init__(self):
        pass

    def send_task_success(self, *args, **kwargs):
        return True

    def send_message(self, *args, **kwargs):
        return "Response Message sent"

@pytest.mark.parametrize("event, context", [(sendFileLookupResponse_request1, 'context1')])
def test_send_file_lookup_response(monkeypatch, event, context):
    try:
        monkeypatch.setenv('epd_host', 'http://endpoint-service.use1.stage.aws.viacbs.tech')
        monkeypatch.setattr(boto3, 'client', lambda *args, **kwargs: MockStepFunction())
        from functions import send_file_lookup_response
        sendFileLookupResponse_response = send_file_lookup_response.handler(event, context)
        print("sendFileLookupResponse response=",sendFileLookupResponse_response)
        assert True
    except CustomException as ce:
        assert True
    except Exception as ex:
        print("Exception in send dile lookup response: ", ex)
        assert False