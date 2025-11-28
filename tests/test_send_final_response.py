import json
import boto3
import pytest


with open('tests/requests/send_final_response_request.json', 'r') as f:
    sendFinalResponse_request = json.loads(f.read())

with open('tests/requests/send_final_response_request1.json', 'r') as f:
    sendFinalResponse_request1 = json.loads(f.read())

class MockStepFunction:
    def __init__(self):
        pass

    def send_task_success(self, *args, **kwargs):
        return True

    def send_message(self, *args, **kwargs):
        return "Response Message sent"

@pytest.mark.parametrize("event, context", [(sendFinalResponse_request, 'context1'),(sendFinalResponse_request1, 'context2')])
def test_send_final_response(monkeypatch, event, context):
    try:
        monkeypatch.setenv('epd_host', 'http://endpoint-service.use1.stage.aws.viacbs.tech')
        monkeypatch.setattr(boto3, 'client', lambda *args, **kwargs: MockStepFunction())
        from functions import send_final_response
        sendFinalResponse_request1_response = send_final_response.handler(event, context)
        print("sendFinalResponse response=",sendFinalResponse_request1_response)
        assert True
    except Exception as ex:
        print("Exception in send final response: ", ex)
        assert False