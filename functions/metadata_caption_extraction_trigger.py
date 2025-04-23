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
fasttrack_metadata_caption_extraction_response_queue = os.getenv('fasttrackMetadataCaptionExtractionResponseQueue')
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
                    dsid = key.split('.')[0]
                    extension = key.split(".")[1]
                    req_info = get_records_by_primary_key(segmentation_details_table,
                                                          {'fileName': key, 'dsid': dsid})
                    if bool(req_info):
                        req_info = req_info[0]
                        if bool(req_info.get('checkAssetsData')):
                            response = json.loads(req_info.get("checkAssetsData"))
                            response.update({'file': key})
                            response.update({'status': 'Succeeded'})
                            response.update({'sst_id': ''})
                            response.update({'isMetadataExtractionRequired': True})
                            response.update({'fileName': key})
                            material_type = response.get('assetType')
                            correlation_data = response.get(const.CORRELATION_DATA)
                            correlation_data['assetType'] = response.get('assetType')
                            correlation_data['fileName'] = key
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
                            material_type = get_material_type(key)
                            request_map = prepare_request_for_metadata_and_caption_extraction(bucket_name, key,
                                                                                              dsid, material_type)
                            # store_data_in_table(segmentation_details_table, {'hashID': hash_id, 'dsid': dsid})
                            invoke_service(request_map, dsid)
                            return
                    else:
                        store_data_in_table(segmentation_details_table, {'fileName': key, 'dsid': dsid})

                    material_type = get_material_type(key)
                    request_map = prepare_request_for_metadata_and_caption_extraction(bucket_name, key, dsid, material_type)
                    # store_data_in_table(segmentation_details_table, {'hashID': hash_id, 'dsid': dsid})
                    invoke_service(request_map, dsid)
                elif "sqs" in record.get("eventSource"):
                    records = event.get('Records')
                    if records:
                        for record in records:
                            body = json.loads(record.get('body'))
                            if 'error' in body:
                                pass
                            elif body.get('status') == 'Failed':
                                pass
                            elif body.get('status') == 'Succeeded':
                                pass
                            else:
                                pass


def prepare_request_for_metadata_and_caption_extraction(bucket_name, key, dsid, material_type):
    request = dict()
    request['request_id'] = key
    request['dsid'] = dsid
    request['assetType'] = 'video'
    request['s3Bucket'] = bucket_name
    request['file'] = key
    request['isMetadataExtractionRequired'] = True
    request['responseQueue'] = fasttrack_metadata_caption_extraction_response_queue
    if bool(material_type) and material_type.lower() == const.VIDEO:
        request['isCaptionExtractionRequired'] = True
    return request


def invoke_service(request, dsid):
    execution_id = str(uuid.uuid4()) + "-" + str(int(time.time())) + "-" + dsid
    request["executionId"] = execution_id
    args = {"stateMachineArn": sfArn, "name": execution_id, "input": json.dumps(request)}

    print(client.start_execution(**args))
    response = {"id": args["name"]}
    logger.info("response: %s", response)
    return response


def get_material_type(file_name):
    extension = file_name.split(".")[-1]
    return const.VIDEO if extension.lower() == 'mxf' else const.CAPTION