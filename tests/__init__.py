from pytest import MonkeyPatch

mp = MonkeyPatch()

mp.setenv("AWS_DEFAULT_REGION", "us-east-1")
mp.setenv("AWS_REGION", "us-east-1")
mp.setenv("DYNAMODB_TABLE_NAME", "segmentationDetailsTable")
mp.setenv("segmentationDetailsTable", "segmentationDetailsTable")