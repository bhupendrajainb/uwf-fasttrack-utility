from pytest import MonkeyPatch

mp = MonkeyPatch()

mp.setenv("AWS_DEFAULT_REGION", "us-east-1")
mp.setenv("AWS_REGION", "us-east-1")
mp.setenv("DYNAMODB_TABLE_NAME", "segmentationDetailsTable")
mp.setenv("segmentationDetailsTable", "segmentationDetailsTable")
mp.setenv('AWS_ACCESS_KEY_ID', 'TEST_AWS_ACCESS_KEY_ID')
mp.setenv('AWS_SECRET_ACCESS_KEY', 'TEST_AWS_SECRET_ACCESS_KEY')
mp.setenv('AWS_SESSION_TOKEN', 'TEST_AWS_SESSION_TOKEN')