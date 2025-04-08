import json
import logging
import os, boto3
import hashlib
import uuid
from shared.utils import const
import time

from uwf_fsp_common_utility.aws.dynamodb.dynamodb_utils import get_records_by_primary_key, store_data_in_table, \
    update_data_in_table


logger = logging.getLogger()
logger.setLevel(logging.INFO)

sfArn = os.environ['sfArn']
client = boto3.client('stepfunctions')
segmentation_details_table = os.getenv(const.SEGMENTATION_DETAILS_TABLE)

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
                    req_info = get_records_by_primary_key(segmentation_details_table,
                                                          {'hashID': hash_id, 'dsid': dsid})
                    if bool(req_info):
                        req_info = req_info[0]
                        response = json.loads(req_info.get("checkAssetsData"))
                        response.update({'file': key})
                        response.update({'status': 'Succeeded'})
                        response.update({'sst_id': ''})
                        response.update({'isMetadataExtractionRequired': True})
                        response.update({'hashId': hash_id})
                        material_type = response.get('assetType')
                        correlation_data = response.get(const.CORRELATION_DATA)
                        correlation_data['assetType'] = response.get('assetType')
                        correlation_data['hashId'] = hash_id
                        correlation_data['request_asset_obj'] = json.dumps(response)
                        response.update({const.CORRELATION_DATA: correlation_data})
                        if bool(material_type) and material_type.lower() == const.VIDEO:
                            event['isCaptionExtractionRequired'] = True

                        try:
                            sf_client = boto3.client('stepfunctions')
                            sf_client.send_task_success(
                                taskToken=req_info.get("checkAssetsTaskToken"),
                                output=json.dumps(response)
                            )
                        except Exception as e:
                            print("Error in send_task_success: ", e)
                            return False
                    else:
                        store_data_in_table(segmentation_details_table, {'hashID': hash_id, 'dsid': dsid})
                    if extension in ['mov', 'mxf']:
                        request_map = prepare_request_for_metadata_and_caption_extraction(bucket_name, key, hash_id, dsid)
                        # store_data_in_table(segmentation_details_table, {'hashID': hash_id, 'dsid': dsid})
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