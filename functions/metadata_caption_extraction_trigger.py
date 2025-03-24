import json
import logging
import os, boto3
import hashlib
import uuid
import shared.utils.db_utils as db
import time


logger = logging.getLogger()
logger.setLevel(logging.INFO)

sfArn = os.environ['sfArn']
client = boto3.client('stepfunctions')

def handler(event, context):
    print('Event of triggering metadata and caption extraction: ', event)
    records = event.get("Records")
    if records:
        for record in records:
            print('Record: ', record)
            if 'eventSource' in record:
                if "s3" in record.get("eventSource"):
                    s3_event_source = record.get("s3")
                    bucket = s3_event_source.get('bucket')
                    s3_object = s3_event_source.get('object')
                    bucket_name = bucket.get('name')
                    key = s3_object.get('key')
                    s3_path = 's3://' + bucket_name + '/' + key
                    hash_id = str(hashlib.md5(s3_path.encode()).hexdigest())
                    print("Hash Id of uploaded file: ", hash_id)
                    dsid = key.split('.')[0]
                    extension = key.split(".")[1]
                    if extension in ['mov', 'mxf']:
                        request_map = prepare_request_for_metadata_and_caption_extraction(bucket_name, key, hash_id, dsid)
                        db.save_request_details({'srId': hash_id, 'dsid': dsid})
                        invoke_service(request_map, hash_id, dsid)


def prepare_request_for_metadata_and_caption_extraction(bucket_name, key, hash_id, dsid):
    request = dict()
    request['request_id'] = hash_id
    request['dsid'] = dsid
    request['assetType'] = 'video'
    request['s3Bucket'] = bucket_name
    request['file'] = key
    request['isMetadataExtractionRequired'] = True
    request['isCaptionExtractionRequired'] = True
    return request


def invoke_service(request, hash_id, dsid):
    execution_id = str(int(time.time())) + "-" + hash_id + "-" + dsid
    request["executionId"] = execution_id
    args = {"stateMachineArn": sfArn, "name": execution_id, "input": json.dumps(request)}

    print(client.start_execution(**args))
    response = {"id": args["name"]}
    logger.info("response: %s", response)
    return response