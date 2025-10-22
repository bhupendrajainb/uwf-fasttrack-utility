import logging
import os
import time
import boto3
import json
import sys
import hashlib

import shared.utils.const as const
from botocore.config import Config
import shared.utils.sqs_invocation as sqs
import shared.utils.db_utils as db
from shared.config.fasttrack import config as err_config
from shared import error
from datetime import datetime

from uwf_fsp_common_utility.aws.dynamodb.dynamodb_utils import get_records_by_primary_key, update_data_in_table, \
    store_data_in_table

logger = logging.getLogger()
logger.setLevel(logging.DEBUG)

config = Config(retries={"mode": "standard"})

STEP_FUNCTIONS_CLIENT = boto3.client("stepfunctions", config=config)

response_queue = os.getenv('slingshotResponseQueue')
slingshot_request_queue = os.getenv('slingshotRequestQueue')
segmentation_details_table = os.getenv(const.SEGMENTATION_DETAILS_TABLE)
segmentation_status_table = os.getenv(const.SEGMENTATION_STATUS_TABLE)

def handler(event, context):
    print('Event of Caption Extraction: ', event)
    records = event.get("Records")
    task_token = event.get("taskToken")
    if records:
        for record in records:
            body = json.loads(record[const.BODY])
            correlation_data = body.get('correlationData')
            # req_info = db.fetch_request_info_by_id(correlation_data.get('request_asset_obj').get('request_id'), correlation_data.get('request_asset_obj').get('crid'))
            # req_info = db.fetch_request_info_by_id(correlation_data.get('request_id'), correlation_data.get('id'))
            s3_file_path = correlation_data.get('file_path')
            file_name = s3_file_path.split("/")[-1]
            key_dict = {"fileName": file_name, 'dsid': correlation_data.get('id')}
            line_item_id = correlation_data.get(const.LINE_ITEM_ID)
            status_key_dict = {"fileName": file_name, const.LINE_ITEM_ID: line_item_id}
            req_info = get_records_by_primary_key(segmentation_details_table, key_dict)[0]
            status_req_info = get_records_by_primary_key(segmentation_status_table, status_key_dict)
            if bool(status_req_info):
                status_req_info = list(filter(lambda x: x.get(const.LINE_ITEM_ID) == line_item_id, status_req_info))[0]
                task_token = status_req_info.get('captionExtractionTaskToken')

            status = body.get('status')
            if bool(status) and status.lower() in ['succeeded', 'failed']:
                response = body
                s3_file_path = correlation_data.get('file_path')
                file_name = s3_file_path.split("/")[-1]
                req_info['status'] = status
                # hash_id = str(hashlib.md5(s3_file_path.encode()).hexdigest())
                req_info = \
                get_records_by_primary_key(segmentation_details_table, {'fileName': file_name, 'dsid': correlation_data.get('id')})
                if bool(req_info):
                    req_info = req_info[0]
                    update_data_in_table(segmentation_details_table, {'fileName': file_name, 'dsid': correlation_data.get('id')},
                                         {'captionExtractionStatus': status, 'fasttrackStatus': status})
                else:
                    store_data_in_table(segmentation_details_table,
                                         {'fileName': file_name, 'dsid': correlation_data.get('id'), 'captionExtractionStatus': status, 'fasttrackStatus': status})
                request_asset_obj = correlation_data.get('request_asset_obj')
                if bool(request_asset_obj):
                    request_asset_obj = json.loads(request_asset_obj)
                    request_asset_obj['status'] = status
                    if bool(status) and status.lower() in ['failed']:
                        status = "Completed With Errors"
                        request_asset_obj['status'] = status
                        response['status'] = status
                    ffprobe_metadata = request_asset_obj.get('metadata')
                    response['metadata'] = ffprobe_metadata
                    response.update(request_asset_obj)
                    correlation_data['assetType'] = body.get('assetType')
                    correlation_data['request_asset_obj'] = json.dumps(request_asset_obj)
                    response.update({const.CORRELATION_DATA: correlation_data})
                logger.info(f"Caption Extraction Status: {status}")
                try:
                    STEP_FUNCTIONS_CLIENT.send_task_success(
                        taskToken=task_token,
                        output=json.dumps({'Payload': response})
                    )
                except Exception as e:
                    print("Some Exception occurred during sending success task token: ", e)
    else:
        input = event.get('input')

        step_info = input.get('stepInfo')
        if bool(step_info):
            step_info.append({"step": "Caption Extraction",
                              'requestSentOn': step_info[0].get('requestSentOn') if bool(step_info) else int(round(time.time() * 1000)),
                              'requestCompletedOn': int(round(time.time() * 1000))})

            input['stepInfo'] = step_info

        if 'parent_request_id' in input:
            request_id = input.get('parent_request_id')
        else:
            request_id = input.get('request_id')

        file_name = input.get('file')

        if 'crid' in input:
            id = input.get('crid')
        else:
            id = input.get('dsid')

        # req_info = db.fetch_request_info_by_id(request_id, id)
        line_item_id = input.get(const.LINE_ITEM_ID)
        key_dict = {'fileName': file_name, const.LINE_ITEM_ID: line_item_id}
        req_info = get_records_by_primary_key(segmentation_status_table, key_dict)
        print("req_info", req_info)
        print("taskToken", event.get("taskToken"))

        try:
            # db.update_request_info_caption_extraction_task_token(req_info)
            if bool(req_info):
                req_info = req_info[0]
                req_info["captionExtractionTaskToken"] = event.get("taskToken")
                req_info[const.UPDATEDON] = str(datetime.utcnow())
                update_data_in_table(segmentation_status_table, key_dict, {"captionExtractionTaskToken": event.get("taskToken")})
            else:
                data_dict = {'fileName': file_name, const.LINE_ITEM_ID: line_item_id, "captionExtractionTaskToken": event.get("taskToken")}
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
        file = input.get('file')
        metadata_file = input.get('metadata_file')
        fallback_provider_details = input.get('fallbackProviderDetails')
        s3_bucket = ''
        prefix_type = ''
        frame_rate = ''

        if fallback_provider_details:
            s3_bucket = fallback_provider_details.get('s3Bucket')
            prefix_type = fallback_provider_details.get('prefixType')
        else:
            s3_bucket = input.get('s3Bucket')
        file_name = const.S_3_S.format(s3_bucket, file)
        correlation_data = input.get(const.CORRELATION_DATA)
        request_asset_obj = correlation_data.get('request_asset_obj')
        if 'metadata' in input:
            ffprobe_metadata = input.get('metadata')
            frame_rate = ffprobe_metadata.get(file_name).get('frameRate')
            if bool(request_asset_obj):
                request_asset_obj = json.loads(request_asset_obj)
                request_asset_obj['metadata'] = ffprobe_metadata
                correlation_data['request_asset_obj'] = json.dumps(request_asset_obj)

        request_map['kind'] = 'timed-text-convert'
        request_map['profileId'] = 'extract-608-cc1-scc-servicing'
        request_map['source'] = file_name
        request_map['target'] = file_name.split(".")[0] + '.scc'
        request_map['language'] = 'en-US'
        attributes = dict()
        attributes['frameRate'] = frame_rate
        request_map['attributes'] = attributes

        correlation_data[const.REQUEST_ID] = request_id
        correlation_data['id'] = id
        correlation_data['assetType'] = input.get('assetType')
        correlation_data['file_path'] = file_name
        correlation_data[const.LINE_ITEM_ID] = line_item_id
        request_map.update({const.CORRELATION_DATA: correlation_data})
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