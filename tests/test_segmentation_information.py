import json
import pytest

with open('tests/requests/segmentationRequest1.json', 'r') as f:
    segmentation_request1 = json.loads(f.read())


@pytest.mark.parametrize("event, context", [(segmentation_request1, 'context1')])
def test_segmentation_request(monkeypatch, event, context):
    monkeypatch.setenv('epd_host', 'http://endpoint-service.use1.stage.aws.viacbs.tech')
    from functions.segmentation_information import handler
    segmentation_response = handler(event, context)
    print('Segmentation Response: ', segmentation_response)
    # ddiff = DeepDiff(fasttrack_video_slingshot_request, expected_slingshot_request, ignore_order=True)
    # assert not ddiff