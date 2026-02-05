import os
import logging
import json
import shared.utils.const as const
from uwf_fsp_common_utility.aws.dynamodb.dynamodb_utils import store_data_in_table, get_records_by_primary_key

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
    request_type = fallback_provider_details.get('requestType')
    encoding_package_id = fallback_provider_details.get(const.ENCODING_PACKAGE_ID)
    language = fallback_provider_details.get('language')
    
    # extension = ''
    # if s3_type.lower() == 'video':
    #     extension = 'mp4' if request_type == 'SingleSegmentation' else 'mxf'
    # elif s3_type.lower() == 'caption':
    #     extension = 'vtt' if request_type == 'SingleSegmentation' else 'scc'
    # elif s3_type.lower() == 'audio':
    #     extension = 'wav'

    
    extension = s3_type.lower()
    if s3_type.lower() == 'audio':
        file = prefix + "_" + language + "." + extension
    else:
        file = prefix + "." + extension
    correlation_data = event.get(const.CORRELATION_DATA)
    external_reference_id = correlation_data.get('externalReferenceId')
    work_order_code = correlation_data.get('workorderCode')
    line_item_id = external_reference_id.split("_")[1]
    omf_order_id = external_reference_id.split("_")[0]

    if bool(check_if_record_exists(file, prefix)):
        print(f"Record already exists for file: {file} and dsid: {prefix} in segmentation details table")
        store_data_in_table(segmentation_status_table, {const.FILE_NAME: file, const.LINE_ITEM_ID: line_item_id, 
                                                            'checkAssetsTaskToken': task_token,
                                                            'checkAssetsData': json.dumps(event),
                                                             const.ENCODING_PACKAGE_ID: encoding_package_id,
                                                             const.WORK_ORDER_CODE: work_order_code,
                                                             const.OMF_ORDER_ID: omf_order_id,
                                                             const.FASTTRACK_STATUS: const.WAITING})
    else:
        print(f"Inserting record for file: {file} and dsid: {prefix} in segmentation details table")
        store_data_in_table(segmentation_details_table,
                            {'fileName': file, 'dsid': prefix, 'workOrderCode': work_order_code, 'lineItemId': line_item_id,
                            'omfOrderId': omf_order_id, 'checkAssetsTaskToken': task_token,
                            'checkAssetsData': json.dumps(event), 'fasttrackStatus': const.WAITING})
    
def check_if_record_exists(file, dsid) -> bool:
    req_info = get_records_by_primary_key(segmentation_details_table,
                                                        {'fileName': file, 'dsid': dsid})
    return bool(req_info)
    

    
    
    
