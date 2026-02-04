import os
import logging
import json
import boto3

from uwf_fsp_common_utility.aws.s3.s3_utils import get_all_files_in_s3, copy_file_in_s3
from uwf_fsp_common_utility.aws.dynamodb.dynamodb_utils import get_records_by_primary_key
from botocore.config import Config
from shared.utils import const

logger = logging.getLogger()
logger.setLevel(logging.DEBUG)

fasttrack_bucket = os.getenv('fasttrack_bucket')
segmentation_details_table = os.getenv('segmentationDetailsTable')

botocore_config = Config(retries={"mode": "standard"})

STEP_FUNCTIONS_CLIENT = boto3.client("stepfunctions", config=botocore_config)


def handler(event, context):
    files = get_all_files_in_s3(bucket_name=fasttrack_bucket, prefix='')
    print(f"Files in bucket {fasttrack_bucket}: {files}")
    for file in files:
        file_name = file['Key']
        dsid = file_name.split('.')[0]
        extension = file_name.split(".")[-1]
        s3_type = 'video' if extension.lower() in ['mov', 'mpg', 'mp4'] else 'subtitle' if extension.lower() in ['srt', 'vtt'] else None
        if s3_type is None:
            print(f"Skipping file {file_name} with unsupported extension {extension}")
            continue
        file_name_ex = file_name.replace(extension, s3_type)
        req_info = get_records_by_primary_key(segmentation_details_table, {'fileName': file_name_ex, 'dsid': dsid})
        if bool(req_info):
            req_info = req_info[0]
            check_assets_token = req_info.get('checkAssetsTaskToken')
            destination_bucket = req_info.get('destinationBucket')
            destination_key = req_info.get('destinationKey')
            response = dict()
            if "checkAssetsData" in req_info:
                response = json.loads(req_info.get("checkAssetsData"))
            fasttrack_status = req_info.get('fasttrackStatus', '')
            if bool(fasttrack_status) and fasttrack_status.lower() == 'waiting':
                if bool(extension) and extension.lower() in ['jpg', 'jpeg', 'png']:
                    copy_file_in_s3(source_bucket_name=fasttrack_bucket,
                                    source_key=file_name,
                                    destination_bucket_name=destination_bucket,
                                    destination_key=destination_key)
                    print(f"File {file_name} copied to {destination_bucket}/{destination_key}")
                    response['is_files_present'] = True
                else:
                    metadata_extraction_status = req_info.get('metadataExtractionStatus')
                    caption_extraction_status = req_info.get('captionExtractionStatus')
                    response.update({'file': file_name})
                    response.update({'status': 'Succeeded'})
                    response.update({'sst_id': ''})
                    response.update({'isMetadataExtractionRequired': True})
                    response.update({'fileName': file_name})
                    material_type = response.get('assetType')
                    correlation_data = response.get(const.CORRELATION_DATA)
                    correlation_data['assetType'] = response.get('assetType')
                    correlation_data['fileName'] = file_name
                    correlation_data['request_asset_obj'] = json.dumps(response)
                    response.update({const.CORRELATION_DATA: correlation_data})
                    if not bool(metadata_extraction_status) or metadata_extraction_status.lower() == 'failed':
                        response['isMetadataExtractionRequired'] = True
                    if bool(material_type) and material_type.lower() == const.VIDEO:
                        if not bool(caption_extraction_status) or caption_extraction_status.lower() == 'failed':
                            response['isCaptionExtractionRequired'] = True
                STEP_FUNCTIONS_CLIENT.send_task_success(
                    taskToken=check_assets_token,
                    output=json.dumps(response)
                )
                return
