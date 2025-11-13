import csv
import json
import logging
import os, boto3
import hashlib
import uuid
from shared.utils import const
from shared.utils import const,common_utils
import time

from uwf_fsp_common_utility.aws.dynamodb.dynamodb_utils import get_records_by_primary_key, store_data_in_table, \
    update_data_in_table
from uwf_fsp_common_utility.aws.sns.sns_utils import sns_publish_message
from uwf_fsp_common_utility.aws.s3.s3_utils import copy_file_in_s3, read_from_s3, read_from_s3_by_encoding,store_request_to_s3
from shared.config.fasttrack import config
from botocore.config import Config

logger = logging.getLogger()
logger.setLevel(logging.INFO)

sfArn = os.environ['sfArn']
dashboard_operations_sns = os.getenv('dashboardOperationSNS')
fasttrack_metadata_caption_extraction_response_queue = os.getenv('fasttrackMetadataCaptionExtractionResponseQueue')
client = boto3.client('stepfunctions')
segmentation_details_table = os.getenv(const.SEGMENTATION_DETAILS_TABLE)

botocore_config = Config(retries={"mode": "standard"})

STEP_FUNCTIONS_CLIENT = boto3.client("stepfunctions", config=botocore_config)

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

                    if bool(extension) and extension.lower() in ['csv']:
                        # read csv from s3, convert to json and store in s3 bucket
                        file_data = read_from_s3_by_encoding(bucket_name, key, 'utf-8')
                        common_utils.convert_csv_to_json(file_data,bucket_name,key)
                        return

                    if bool(extension) and extension.lower() in ['jpg', 'jpeg']:
                        req_info = get_records_by_primary_key(segmentation_details_table,
                                                              {'fileName': key, 'dsid': 'dsid'})
                        if bool(req_info):
                            req_info = req_info[0]
                            check_assets_token = req_info.get('checkAssetsTaskToken')
                            destination_bucket = req_info.get('destinationBucket')
                            destination_key = key_name = req_info.get('destinationKey')
                            source_key_name = key_name.split("/")[-1]
                            copy_file_in_s3(bucket_name, source_key_name, destination_bucket, destination_key)
                            response = json.loads(req_info.get("checkAssetsData"))
                            response['is_files_present'] = True
                            STEP_FUNCTIONS_CLIENT.send_task_success(
                                taskToken=check_assets_token,
                                output=json.dumps(response)
                            )
                            return

                    if bool(extension) and extension.lower() in ['json']:
                        req_info = get_records_by_primary_key(segmentation_details_table,
                                                              {'fileName': key, 'dsid': 'dsid'})
                        if bool(req_info):
                            req_info = req_info[0]
                            check_assets_token = req_info.get('checkAssetsTaskToken',"")
                            response = {}
                            if "checkAssetsData" in req_info:
                                response = json.loads(req_info.get("checkAssetsData"))
                            if const.METADATA in response:
                                metadata = response.get(const.METADATA)
                                metadata_response = read_from_s3(bucket, key)
                                for key, value in metadata.items():
                                    value[const.METADATA_CONTENT] = metadata_response
                                    metadata[key] = value
                                response[const.METADATA] = metadata
                            else:
                                response[const.METADATA_FILE] = key
                            STEP_FUNCTIONS_CLIENT.send_task_success(
                                taskToken=check_assets_token,
                                output=json.dumps(response)
                            )
                            return

                    req_info = get_records_by_primary_key(segmentation_details_table,
                                                          {'fileName': key, 'dsid': dsid})
                    if bool(req_info):
                        req_info = req_info[0]
                        fasttrack_status = req_info.get('fasttrackStatus')
                        if bool(fasttrack_status) and (fasttrack_status.lower() == 'failed' or fasttrack_status.lower() == 'succeeded'):
                            resubmit_request = prepare_line_item_resubmit_request(req_info)
                            sns_publish_message(resubmit_request, dashboard_operations_sns, 'json')
                            material_type = get_material_type(key)
                            request_map = prepare_request_for_metadata_and_caption_extraction(bucket_name, key, dsid,
                                                                                              material_type)
                            # store_data_in_table(segmentation_details_table, {'hashID': hash_id, 'dsid': dsid})
                            update_data_in_table(segmentation_details_table, {'fileName': key, 'dsid': dsid}, {"metadataExtractionStatus": "In Progress", "captionExtractionStatus": "In Progress", "fasttrackStatus": "In Progress"})
                            invoke_service(request_map, dsid)
                            return
                        # if bool(req_info.get('checkAssetsData')):
                        #     response = json.loads(req_info.get("checkAssetsData"))
                        #     response.update({'file': key})
                        #     response.update({'status': 'Succeeded'})
                        #     response.update({'sst_id': ''})
                        #     response.update({'isMetadataExtractionRequired': True})
                        #     response.update({'fileName': key})
                        #     material_type = response.get('assetType')
                        #     correlation_data = response.get(const.CORRELATION_DATA)
                        #     correlation_data['assetType'] = response.get('assetType')
                        #     correlation_data['fileName'] = key
                        #     correlation_data['request_asset_obj'] = json.dumps(response)
                        #     response.update({const.CORRELATION_DATA: correlation_data})
                        #     if bool(material_type) and material_type.lower() == const.VIDEO:
                        #         response['isCaptionExtractionRequired'] = True
                        #
                        #     try:
                        #         sf_client = boto3.client('stepfunctions')
                        #         sf_client.send_task_success(
                        #             taskToken=req_info.get("checkAssetsTaskToken"),
                        #             output=json.dumps(response)
                        #         )
                        #     except Exception as e:
                        #         print("Error in send_task_success: ", e)
                        #         return False
                        # else:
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
                            file_name = body.get('file')
                            dsid = body.get('dsid')
                            req_info = get_records_by_primary_key(segmentation_details_table,
                                                                  {'fileName': file_name, 'dsid': dsid})
                            if bool(req_info):
                                req_info = req_info[0]
                                if 'error' in body:
                                    update_data_in_table(segmentation_details_table,
                                                         {'fileName': body.get('file'), 'dsid': body.get('dsid')},
                                                         {'fasttrackStatus': 'Failed'})
                                    error_obj = body.get('error')
                                    if 'Cause' in error_obj.keys():
                                        error_json = json.loads(error_obj['Cause'])
                                        error_message = error_json.get('errorMessage')
                                        error_code = 'SR500'
                                    else:
                                        error_message = config["errors"]['GENERIC_DESCRIPTIVE_ERROR_MESSAGE'][
                                            'msg']
                                        error_code = config["errors"]['GENERIC_DESCRIPTIVE_ERROR_MESSAGE']['code']
                                    STEP_FUNCTIONS_CLIENT.send_task_failure(
                                        taskToken=req_info.get("checkAssetTaskToken"),
                                        error=error_code,
                                        cause=error_message
                                    )
                                    update_data_in_table(segmentation_details_table, {'fileName': body.get('file'), 'dsid': body.get('dsid')}, {'fasttrackStatus': 'Failed'})
                                elif body.get('status') == 'Failed':
                                    update_data_in_table(segmentation_details_table,
                                                         {'fileName': body.get('file'), 'dsid': body.get('dsid')},
                                                         {'fasttrackStatus': 'Failed'})
                                    STEP_FUNCTIONS_CLIENT.send_task_failure(
                                        taskToken=req_info.get("checkAssetTaskToken"),
                                        error=body.get('errorCode'),
                                        cause=body.get('errorMessage')
                                    )
                                elif body.get('status') == 'Succeeded':
                                    metadata_extraction_status = req_info.get('metadataExtractionStatus')
                                    caption_extraction_status = req_info.get('captionExtractionStatus')

                                    check_assets_token = req_info.get('checkAssetsTaskToken')
                                    if bool(req_info.get('checkAssetsData')):
                                        response = json.loads(req_info.get("checkAssetsData"))
                                        response.update({'file': file_name})
                                        response.update({'status': 'Succeeded'})
                                        response.update({'sst_id': ''})
                                        response.update({'kind': ''})
                                        response.update({'isMetadataExtractionRequired': False})
                                        response.update({'fileName': file_name})
                                        response.update({'source': 's3'})
                                        response.update({'metadata': json.loads(req_info.get('metadataExtractionResponse'))})
                                        material_type = response.get('assetType')
                                        correlation_data = response.get(const.CORRELATION_DATA)
                                        correlation_data['assetType'] = response.get('assetType')
                                        correlation_data['fileName'] = file_name
                                        correlation_data['request_asset_obj'] = json.dumps(response)
                                        response.update({const.CORRELATION_DATA: correlation_data})
                                        if not bool(metadata_extraction_status) or metadata_extraction_status.lower() == 'failed':
                                            response['isMetadataExtractionRequired'] = True
                                            if bool(material_type) and material_type.lower() == const.CAPTION:
                                                response['video_file'] = file_name.split(".")[0] + ".mxf"
                                        if bool(material_type) and material_type.lower() == const.VIDEO:
                                            if not bool(caption_extraction_status) or caption_extraction_status.lower() == 'failed':
                                                response['isCaptionExtractionRequired'] = True

                                        STEP_FUNCTIONS_CLIENT.send_task_success(
                                            taskToken=check_assets_token,
                                            output=json.dumps(response)
                                        )


def prepare_request_for_metadata_and_caption_extraction(bucket_name, key, dsid, material_type):
    request = dict()
    request['request_id'] = key
    request['dsid'] = dsid
    request['assetType'] = material_type.lower()
    request['s3Bucket'] = bucket_name
    request['file'] = key
    request['isMetadataExtractionRequired'] = True
    request['response_queue'] = fasttrack_metadata_caption_extraction_response_queue
    if bool(material_type) and material_type.lower() == const.VIDEO:
        request['isCaptionExtractionRequired'] = True
    if bool(material_type) and material_type.lower() == const.CAPTION:
        request['video_file'] = key.split(".")[0] + ".mxf"
    return request


def invoke_service(request, dsid):
    current_timestamp = str(int(time.time()))
    execution_id = str(uuid.uuid4()) + "-" + current_timestamp + "-" + dsid
    request["executionId"] = execution_id
    request[const.LINE_ITEM_ID] = current_timestamp
    args = {"stateMachineArn": sfArn, "name": execution_id, "input": json.dumps(request)}

    print(client.start_execution(**args))
    response = {"id": args["name"]}
    logger.info("response: %s", response)
    return response


def get_material_type(file_name):
    extension = file_name.split(".")[-1]
    return const.VIDEO if extension.lower() == 'mxf' else const.CAPTION


def prepare_line_item_resubmit_request(data):
    line_item_resubmit_request = dict()
    line_item = dict()
    line_items = list()
    line_item_resubmit_request['type'] = 'line-resubmit'
    line_item['lineItemId'] = data.get('lineItemId')
    line_item['omfOrderId'] = data.get('omfOrderId')
    line_item['reEncode'] = True
    line_item['uwfInstance'] = 'shared10'
    line_items.append(line_item)
    line_item_resubmit_request['lineItems'] = line_items
    return line_item_resubmit_request