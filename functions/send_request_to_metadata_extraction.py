import logging
import os

import boto3
import json
import sys
import hashlib
import time

import shared.utils.const as const
from botocore.config import Config
import shared.utils.sqs_invocation as sqs
import shared.utils.db_utils as db
from shared.config.fasttrack import config as err_config
from shared import error
from datetime import datetime
from uwf_fsp_common_utility.aws.dynamodb.dynamodb_utils import get_records_by_primary_key, store_data_in_table, update_data_in_table
from uwf_fsp_common_utility.aws.s3.s3_utils import read_from_s3

logger = logging.getLogger()
logger.setLevel(logging.DEBUG)

config = Config(retries={"mode": "standard"})

STEP_FUNCTIONS_CLIENT = boto3.client("stepfunctions", config=config)

response_queue = os.getenv('slingshotResponseQueue')
slingshot_request_queue = os.getenv('slingshotRequestQueue')
segmentation_details_table = os.getenv(const.SEGMENTATION_DETAILS_TABLE)
segmentation_status_table = os.getenv(const.SEGMENTATION_STATUS_TABLE)


def handler(event, context):
    print('Event of Send Metadata Extraction Request: ', event)
    records = event.get("Records")
    task_token = event.get("taskToken")
    response = dict()
    if records:
        for record in records:
            body = json.loads(record[const.BODY])
            correlation_data = body.get('correlationData')
            request_asset_obj = correlation_data.get('request_asset_obj')
            # req_info = db.fetch_request_info_by_id(correlation_data.get('request_asset_obj').get('request_id'), correlation_data.get('request_asset_obj').get('crid'))
            # req_info = db.fetch_request_info_by_id(correlation_data.get('request_id'), correlation_data.get('id'))
            status = body.get('status')
            req_info = {}
            if bool(status) and status.lower() in ['succeeded', 'failed']:
                if 'metadata' in body:
                    response = body
                    if bool(request_asset_obj):
                        request_asset_obj = json.loads(request_asset_obj)
                        asset_type = request_asset_obj.get('assetType')
                        fallback_provider_details = request_asset_obj.get('fallbackProviderDetails')
                        bucket_name = ''
                        if fallback_provider_details:
                            bucket_name = fallback_provider_details.get('s3Bucket')
                        else:
                            bucket_name = request_asset_obj.get('s3Bucket')
                        ffprobe_metadata = body.get('metadata')
                        if const.METADATA_FILE in request_asset_obj:
                            metadata_file_name = request_asset_obj.get(const.METADATA_FILE)
                            metadata_file_response = read_from_s3(bucket_name, metadata_file_name)
                            for data in ffprobe_metadata.keys():
                                ffprobe_metadata[data][const.METADATA_CONTENT] = metadata_file_response
                        response['metadata'] = ffprobe_metadata
                        s3_path = list(ffprobe_metadata.keys())[0]
                        file_name = s3_path.split("/")[-1]
                        hash_id = str(hashlib.md5(s3_path.encode()).hexdigest())
                        sort_key_id = correlation_data.get('id')
                        file = correlation_data.get('file')
                        line_item_id = correlation_data.get(const.LINE_ITEM_ID)
                        # if bool(asset_type) and asset_type.lower() not in ['caption']:
                        req_info = get_records_by_primary_key(segmentation_details_table, {'fileName': file, 'dsid': sort_key_id})
                        status_req_info = get_records_by_primary_key(segmentation_status_table, {'fileName': file, const.LINE_ITEM_ID: line_item_id})
                        if bool(status_req_info):
                            status_req_info = list(filter(lambda x: x.get(const.LINE_ITEM_ID) == line_item_id, status_req_info))[0]
                            task_token = status_req_info.get('metadataExtractionTaskToken')
                        if bool(req_info):
                            req_info = req_info[0]
                            update_data_in_table(segmentation_details_table, {'fileName': file, 'dsid': sort_key_id},
                                                 {'metadataExtractionStatus': status, 'metadataExtractionResponse': json.dumps(ffprobe_metadata), 'fasttrackStatus': status})
                        else:
                            store_data_in_table(segmentation_details_table, {'fileName': file, 'dsid': sort_key_id, 'metadataExtractionResponse': json.dumps(ffprobe_metadata),
                                                     'metadataExtractionStatus': status, 'fasttrackStatus': status})
                        print(f'File Name for S3 Path: {s3_path} is {file}')
                        response.update(request_asset_obj)
                        response.update({'sst-id': ''})
                        correlation_data['assetType'] = body.get('assetType')
                        correlation_data['request_asset_obj'] = json.dumps(request_asset_obj)
                        response.update({const.CORRELATION_DATA: correlation_data})
                if bool(status) and status.lower() in ['failed']:
                    response = body
                try:
                    STEP_FUNCTIONS_CLIENT.send_task_success(
                        taskToken=task_token,
                        output=json.dumps(response)
                    )
                except Exception as e:
                    print("Some Exception occurred during sending success task token: ", e)
    elif event.get("input") and event.get("executionId") and event.get("taskToken"):
        input = event.get('input')

        file_name = input.get('file')

        if 'parent_request_id' in input:
            request_id = input.get('parent_request_id')
        else:
            request_id = input.get('request_id')

        if 'crid' in input:
            id = input.get('crid')
        else:
            id = input.get('dsid')

        step_info = input.get('stepInfo')
        if bool(step_info):
            step_info.append({"step": "Metadata Extraction",
                              'requestSentOn': step_info[0].get('requestSentOn') if bool(step_info) else int(round(time.time() * 1000)),
                              'requestCompletedOn': int(round(time.time() * 1000))})

            input['stepInfo'] = step_info

        # req_info = db.fetch_request_info_by_id(request_id, id)
        line_item_id = input.get(const.LINE_ITEM_ID)
        # key_dict = {'fileName': file_name, const.LINE_ITEM_ID: line_item_id}
        # req_info = get_records_by_primary_key(segmentation_status_table, key_dict)[0]
        # print("req_info", req_info)
        print("taskToken", event.get("taskToken"))
        # req_info["metadataExtractionTaskToken"] = event.get("taskToken")
        # req_info[const.UPDATEDON] = str(datetime.utcnow())
        data_dict = {'fileName': file_name,
                     const.LINE_ITEM_ID: line_item_id,
                     "metadataExtractionTaskToken": event.get("taskToken"),
                     const.UPDATEDON: str(datetime.utcnow())}
        try:
            # db.update_request_info_metadata_extraction_task_token(req_info)
            store_data_in_table(segmentation_status_table, data_dict)
        except Exception as e:
            exc_type, exc_obj, exc_tb = sys.exc_info()
            fname = os.path.split(exc_tb.tb_frame.f_code.co_filename)[1]
            logger.error(
                f"DB operation Exception type: {exc_type.__name__}, exception is: {exc_obj}, filename: {fname}, line number: {exc_tb.tb_lineno}"
            )
            code = err_config["errors"]["ERROR_IN_DB_UPDATE_OPERATION_FOR_REQUEST"]["code"]
            msg = err_config["errors"]["ERROR_IN_DB_UPDATE_OPERATION_FOR_REQUEST"]["msg"]
            raise error.WorkflowExcepion(context.function_name, code, msg, event)

        request_map = dict()
        sources = []
        file = input.get('file')
        fallback_provider_details = input.get('fallbackProviderDetails', {})
        s3_bucket = ''
        if fallback_provider_details:
            s3_bucket = fallback_provider_details.get('s3Bucket')
        else:
            s3_bucket = input.get('s3Bucket')
        file_name = const.S_3_S.format(s3_bucket, file)
        asset_type = input.get('assetType')
        is_fasttrack_caption_conversion = fallback_provider_details.get(const.IS_FASTTRACK_CAPTION_CONVERSION)
        if bool(asset_type) and asset_type.lower() == 'caption' and not bool(is_fasttrack_caption_conversion):
            video_file = input.get('video_file')
            video_file_name = const.S_3_S.format(s3_bucket, video_file)
            sources.append(video_file_name)
        sources.append(file_name)
        correlation_data = input.get(const.CORRELATION_DATA, {})
        correlation_data[const.REQUEST_ID] = request_id
        correlation_data['file'] = file
        correlation_data['id'] = id
        correlation_data['assetType'] = input.get('assetType')
        correlation_data[const.LINE_ITEM_ID] = line_item_id
        correlation_data['request_asset_obj'] = json.dumps(input)
        request_map.update({const.CORRELATION_DATA: correlation_data})
        request_map.update({const.SOURCES: sources})
        request_map.update({'profileId': 'mediainfo'})
        request_map.update({const.KIND: const.METADATA_EXTRACT})
        request_map.update({const.RESPONSEQUEUE: response_queue})
        try:
            response = sqs.send_to_sqs(
                slingshot_request_queue,
                json.dumps(request_map)
            )
            print("*****queue response*****", response)
        except Exception as e:
            print('Exception occurred during invoking metadata extraction: ', e)
    return event
