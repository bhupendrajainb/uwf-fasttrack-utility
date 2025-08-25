import os
import logging
import json
import shared.utils.const as const

from uwf_fsp_common_utility.aws.dynamodb.dynamodb_utils import get_records_by_primary_key, store_data_in_table, \
    update_data_in_table

logger = logging.getLogger()
logger.setLevel(logging.DEBUG)

segmentation_details_table = os.getenv('segmentationDetailsTable')
segmentation_status_table = os.getenv(const.SEGMENTATION_STATUS_TABLE)

def handler(event, context):
    print('Wait for file in s3 event: ', event)
    task_token = event.get('taskToken')
    event = event.get('input')
    fallback_provider_details = event['fallbackProviderDetails']
    s3_type = fallback_provider_details['type']
    prefix = fallback_provider_details.get('prefix')
    extension = ''
    if s3_type.lower() == 'video':
        extension = 'mxf'
    elif s3_type.lower() == 'caption':
        extension = 'scc'
    file = prefix + "." + extension
    correlation_data = event.get(const.CORRELATION_DATA)
    external_reference_id = correlation_data.get('externalReferenceId')
    work_order_code = correlation_data.get('workorderCode')
    line_item_id = external_reference_id.split("_")[1]
    omf_order_id = external_reference_id.split("_")[0]
    store_data_in_table(segmentation_details_table,
                        {'fileName': file, 'dsid': prefix, 'workOrderCode': work_order_code, 'lineItemId': line_item_id,
                         'omfOrderId': omf_order_id, 'checkAssetsTaskToken': task_token,
                         'checkAssetsData': json.dumps(event), 'fasttrackStatus': const.WAITING})
