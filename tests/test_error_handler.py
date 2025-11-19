import json
import boto3
import pytest


with open('tests/requests/errorHandler_request.json', 'r') as f:
    errorHandler_request1 = json.loads(f.read())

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
        print("errorHandler_response = ",errorHandler_response)
        assert True
    except Exception as ex:
        print("Exception: ", ex)
        assert False