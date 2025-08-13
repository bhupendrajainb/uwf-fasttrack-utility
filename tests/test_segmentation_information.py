import json
import pytest

with open('tests/requests/segmentationRequest1.json', 'r') as f:
    segmentation_request1 = json.loads(f.read())


@pytest.mark.parametrize("event, context", [(segmentation_request1, 'context1')])
def test_segmentation_request(monkeypatch, event, context):
    monkeypatch.setenv('epd_host', 'http://endpoint-service.use1.stage.aws.viacbs.tech')
    from uwf_fsp_common_utility.aws.dynamodb import dynamodb_utils
    monkeypatch.setattr(dynamodb_utils, "update_data_in_table", lambda *args, **kwargs: True)
    monkeypatch.setattr(dynamodb_utils, "store_data_in_table", lambda *args, **kwargs: True)
    from functions import segmentation_information
    monkeypatch.setattr(segmentation_information, "check_file_exists_in_s3", lambda *args, **kwargs: True)

    segmentation_response = segmentation_information.handler(event, context)
    print('Segmentation Response: ', segmentation_response)
    # ddiff = DeepDiff(fasttrack_video_slingshot_request, expected_slingshot_request, ignore_order=True)
    # assert not ddiff