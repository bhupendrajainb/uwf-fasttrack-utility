import logging
import os
from datetime import datetime

import boto3
import json

import shared.utils.const as const

from uwf_fsp_common_utility.aws.s3.s3_utils import check_file_exists_in_s3, read_from_s3
from dateutil import parser
from uwf_fsp_common_utility.aws.dynamodb.dynamodb_utils import get_records_by_primary_key, store_data_in_table, \
    update_data_in_table

logger = logging.getLogger()
logger.setLevel(logging.DEBUG)

segmentation_details_table = os.getenv('segmentationDetailsTable')

s3_client = boto3.client("s3")


def handler(event, context):
    response = {}
    print('Event of S3 Check File: ', event)
    task_token = event.get('taskToken')
    event = event.get('input')

    fallback_provider_details = event.get('fallbackProviderDetails')
    s3_type = fallback_provider_details['type']
    bucket_name = fallback_provider_details['s3Bucket']
    prefix = fallback_provider_details.get(const.SEGMENTATION_PREFIX)
    allowed_format_for_type = json.loads(fallback_provider_details.get('jobType'))
    extension = allowed_format_for_type.get(const.METADATA)[0]
    metadata_file_name = f"{prefix}.{extension}"
    metadata_file = check_file_exists_in_s3(bucket_name, metadata_file_name)
    if not bool(metadata_file):
        flight_start_time = fallback_provider_details.get('flightStartTime')
        start_time = parser.parse(flight_start_time)
        time_zone_info = start_time.tzinfo
        current_date_time = datetime.now(tz=time_zone_info)
        if current_date_time < start_time:

            correlation_data = event.get(const.CORRELATION_DATA)
            external_reference_id = correlation_data.get('externalReferenceId')
            work_order_code = correlation_data.get('workorderCode')
            line_item_id = external_reference_id.split("_")[1]
            omf_order_id = external_reference_id.split("_")[0]
            metadata_file = f"{prefix}.{extension}"
            store_data_in_table(segmentation_details_table,
                                {'fileName': metadata_file, 'dsid': prefix, 'workOrderCode': work_order_code, 'lineItemId': line_item_id, 'omfOrderId': omf_order_id,'checkAssetsTaskToken': task_token, 'checkAssetsData': json.dumps(event), 'fasttrackStatus': const.WAITING})
            event['isPollingRequired'] = True
            event['waitTill'] = int(fallback_provider_details.get('waitTillForFastTrack', 120))
        else:
            raise Exception('No files found in S3 for ' + s3_type + ' with prefix ' + prefix)
    else:
        event[const.METADATA_FILE] = metadata_file
        correlation_data = event.get(const.CORRELATION_DATA)
        external_reference_id = correlation_data.get('externalReferenceId')
        work_order_code = correlation_data.get('workorderCode')
        line_item_id = external_reference_id.split("_")[1]
        omf_order_id = external_reference_id.split("_")[0]
        req_info = get_records_by_primary_key(segmentation_details_table, {'fileName': metadata_file, 'dsid': prefix})
        if bool(req_info):
            update_data_in_table(segmentation_details_table, {'fileName': metadata_file, 'dsid': prefix}, {'lineItemId': line_item_id, 'omfOrderId': omf_order_id})
        else:
            store_data_in_table(segmentation_details_table, {'fileName': metadata_file, 'dsid': prefix, 'workOrderCode': work_order_code, 'lineItemId': line_item_id, 'omfOrderId': omf_order_id})
        metadata_response = read_from_s3(bucket_name, metadata_file_name)
        if const.METADATA in event:
            metadata = event.get(const.METADATA)
            for key, value in metadata.items():
                value[const.METADATA_CONTENT] = metadata_response
                metadata[key] = value

        try:
            sf_client = boto3.client('stepfunctions')
            sf_client.send_task_success(
                taskToken=task_token,
                output=json.dumps(event)
            )
        except Exception as e:
            print("Error in send_task_success: ", e)
            return False

    return event
