import json
import logging
import os
import boto3
import uuid
from shared.utils import const, common_utils
import time
import traceback
from uwf_fsp_common_utility.aws.dynamodb.dynamodb_utils import get_records_by_primary_key, store_data_in_table, \
    update_data_in_table
from uwf_fsp_common_utility.aws.sns.sns_utils import sns_publish_message
from uwf_fsp_common_utility.aws.s3.s3_utils import copy_file_in_s3, read_from_s3, read_from_s3_by_encoding
from shared.config.fasttrack import config
from botocore.config import Config
from botocore.exceptions import ClientError

logger = logging.getLogger()
logger.setLevel(logging.INFO)

sfArn = os.environ['sfArn']
dashboard_operations_sns = os.getenv('dashboardOperationSNS')
fasttrack_metadata_caption_extraction_response_queue = os.getenv('fasttrackMetadataCaptionExtractionResponseQueue')
client = boto3.client('stepfunctions')
s3_client = boto3.client('s3')
segmentation_details_table = os.getenv(const.SEGMENTATION_DETAILS_TABLE)
segmentation_status_table = os.getenv(const.SEGMENTATION_STATUS_TABLE)
stage = os.getenv('stage')
region = os.getenv('region')
fasttrack_bucket = os.getenv(const.FASTTACK_BUCKET_NAME, f"fasttrack-submission-master-storage-{stage}-{region}")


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

                    filename = s3_object.get('key')
                    logger.info(f"Actual filename : {filename}")
                    if filename == const.FILE_RENAME_LOOKUP_CSV_PATH:
                        rows = common_utils.get_file_rename_lookup_csv_cached(force_refresh=True)
                        logger.info(f"File Rename Lookup CSV records loaded into cache: {len(rows)}")
                        return
                    rename_lookup = common_utils.get_file_rename_lookup(filename)
                    logger.info(
                        "File rename lookup: %s",
                        rename_lookup.to_dict(),
                    )
                    if rename_lookup.rename_required:
                        if common_utils.copy_and_rename_s3_object(
                            bucket_name, filename, rename_lookup.new_filename
                        ):
                            logger.info(
                                "Successfully renamed Old filename: %s to New filename: %s",
                                filename,
                                rename_lookup.new_filename,
                            )
                        return
                    if rename_lookup.status == "needs_review":
                        logger.warning(
                            "File rename needs manual review for %s -> %s "
                            "(confidence=%.1f%%, episode=%s); skipping auto-rename",
                            filename,
                            rename_lookup.new_filename,
                            rename_lookup.confidence,
                            rename_lookup.matched_episode,
                        )

                    key, dsid, extension, s3_type, audio_lang_code = get_file_name_details(s3_object)
                    print("key:", key, " dsid:", dsid, " extension:", extension, " s3_type:", s3_type, " audio_lang_code:", audio_lang_code)
                    # key = s3_object.get('key')
                    # dsid = key.split('.')[0]
                    # extension = key.split(".")[1]

                    if bool(extension) and extension.lower() in ['csv']:
                        # read csv from s3, convert to json and store in s3 bucket
                        file_data = read_from_s3_by_encoding(bucket_name, key, 'utf-8')
                        common_utils.convert_csv_to_json(file_data, bucket_name, key)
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
                                                              {'fileName': key, 'dsid': dsid})
                        if bool(req_info):
                            req_info = req_info[0]
                            check_assets_token = req_info.get('checkAssetsTaskToken', "")
                            response = {}
                            if "checkAssetsData" in req_info:
                                response = json.loads(req_info.get("checkAssetsData"))
                            if const.METADATA in response:
                                metadata = response.get(const.METADATA)
                                metadata_response = read_from_s3(bucket_name, key)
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

                    
                    
                    if s3_type in [const.VIDEO, const.CAPTION, const.AUDIO]:
                        update_old_db_records_with_new_filename(key, dsid, extension, s3_type, audio_lang_code)

                    req_info = get_records_by_primary_key(segmentation_details_table,
                                                          {'fileName': key, 'dsid': dsid})
                    if bool(req_info):
                        req_info = req_info[0]
                        fasttrack_status = req_info.get('fasttrackStatus')
                        if bool(fasttrack_status) and (fasttrack_status.lower() == 'failed' or fasttrack_status.lower() == 'succeeded'):
                            resubmit_request = prepare_line_item_resubmit_request(req_info)
                            sns_publish_message(resubmit_request, dashboard_operations_sns, 'json')
                            material_type = common_utils.get_material_type(key)
                            request_map = prepare_request_for_metadata_and_caption_extraction(bucket_name, key, dsid,
                                                                                              material_type)
                            # store_data_in_table(segmentation_details_table, {'hashID': hash_id, 'dsid': dsid})
                            update_data_in_table(segmentation_details_table, {'fileName': key, 'dsid': dsid},
                                                 {"metadataExtractionStatus": "In Progress",
                                                  "captionExtractionStatus": "In Progress", "fasttrackStatus": "In Progress"})
                            invoke_service(request_map, dsid)
                            return
                        material_type = common_utils.get_material_type(key)
                        request_map = prepare_request_for_metadata_and_caption_extraction(bucket_name, key,
                                                                                          dsid, material_type)
                        # store_data_in_table(segmentation_details_table, {'hashID': hash_id, 'dsid': dsid})
                        invoke_service(request_map, dsid)
                        return
                    else:
                        store_data_in_table(segmentation_details_table, {'fileName': key, 'dsid': dsid})

                    material_type = common_utils.get_material_type(key)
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
                            print("req_info>>>", req_info)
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
                                    
                                    resume_step_function_with_task_failure(req_info.get("checkAssetTaskToken"), error_code, error_message)
                                    resume_other_waiting_executions_with_task_failure(file_name, error_code, error_message)
                                elif body.get('status') == 'Failed':
                                    update_data_in_table(segmentation_details_table,
                                                         {'fileName': body.get('file'), 'dsid': body.get('dsid')},
                                                         {'fasttrackStatus': 'Failed'})
                                    
                                    error_code = body.get('errorCode')
                                    error_message = body.get('errorMessage')
                                    resume_step_function_with_task_failure(req_info.get("checkAssetTaskToken"), error_code, error_message)
                                    resume_other_waiting_executions_with_task_failure(file_name, error_code, error_message)
                                elif body.get('status') == 'Succeeded':
                                    metadata_extraction_status = req_info.get('metadataExtractionStatus')
                                    caption_extraction_status = req_info.get('captionExtractionStatus')
                                    check_assets_token = req_info.get('checkAssetsTaskToken')
                                    
                                    if bool(req_info.get('checkAssetsData')):
                                        metadataExtractionResponse = json.loads(req_info.get('metadataExtractionResponse'))
                                        response = prepare_send_task_success_response(req_info, file_name,
                                                                                  metadata_extraction_status,
                                                                                  caption_extraction_status, metadataExtractionResponse)    
                                        resume_step_function_with_task_success(check_assets_token, response)
                                        print ("primary order Resumed")
                                        # resume other waiting jobs with same fileName (from segmentation status table)
                                        resume_other_waiting_executions_with_task_success(file_name, metadata_extraction_status, caption_extraction_status, metadataExtractionResponse)
                                    else:
                                        logger.info(f"resuming only waiting for dependent file")
                                        resume_other_waiting_executions_with_task_success(file_name)

def prepare_request_for_metadata_and_caption_extraction(bucket_name, key, dsid, material_type):
    request = dict()
    request['request_id'] = key
    request['dsid'] = dsid
    request['assetType'] = material_type.lower()
    request['s3Bucket'] = bucket_name
    request['file'] = key
    if material_type in [const.VIDEO, const.CAPTION, const.AUDIO]:
        request['isMetadataExtractionRequired'] = True
    request['response_queue'] = fasttrack_metadata_caption_extraction_response_queue
    if bool(material_type) and material_type.lower() == const.VIDEO:
        request['isCaptionExtractionRequired'] = True
    if bool(material_type) and material_type.lower() in (const.CAPTION, const.AUDIO):
        request['video_file'] = common_utils.get_respective_video_file(key)
        if not request['video_file']:
            request[const.WAIT_FOR_DEPENDENT_FILE] = True
        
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


def resume_step_function_with_task_success(task_token, response):
        try:
            STEP_FUNCTIONS_CLIENT.send_task_success(
                taskToken=task_token,
                output=json.dumps(response)
            )
        except ClientError as e:
            error_code = e.response['Error']['Code']
            print("ClientError occurred during sending success task token: ", error_code)
        except Exception as e:
            print("Some Exception occurred during sending success task token: ", e)

def resume_step_function_with_task_failure(task_token, error_code=None, error_message=None):
        try:
            STEP_FUNCTIONS_CLIENT.send_task_failure(
                taskToken=task_token,
                error=error_code,
                cause=error_message
            )
        except ClientError as e:
            error_code = e.response['Error']['Code']
            print("ClientError occurred during sending failure task token: ", error_code)
        except Exception as e:
            print("Some Exception occurred during sending failure task token: ", e)


def get_file_name_details(s3_object):
    key = s3_object.get('key')
    s3_type = common_utils.get_material_type(key)
    extension = key.split(".")[-1]
    dsid = key.split('.')[0]
    audio_lang_code = None 
    if s3_type == const.AUDIO:
        audio_lang_code = dsid.split("_")[-1]
        dsid = dsid.split("_")[0]
        
        
    return key, dsid, extension, s3_type, audio_lang_code        

def prepare_send_task_success_response(req_info, file_name, metadata_extraction_status = None, caption_extraction_status = None, metadataExtractionResponse = None):
    response = json.loads(req_info.get("checkAssetsData"))
    response.update({'file': file_name})
    response.update({'status': 'Succeeded'})
    response.update({'sst_id': ''})
    response.update({'kind': ''})
    response.update({'isMetadataExtractionRequired': False})
    response.update({'fileName': file_name})
    response.update({'source': 's3'})
    if metadata_extraction_status and bool(metadataExtractionResponse):
        response.update({'metadata': metadataExtractionResponse})
    material_type = response.get('assetType')
    correlation_data = response.get(const.CORRELATION_DATA)
    correlation_data['assetType'] = response.get('assetType')
    correlation_data['fileName'] = file_name
    correlation_data['request_asset_obj'] = json.dumps(response)
    response.update({const.CORRELATION_DATA: correlation_data})
    if not bool(metadata_extraction_status) or metadata_extraction_status.lower() == 'failed':
        response['isMetadataExtractionRequired'] = True
        if bool(material_type) and material_type.lower() == const.CAPTION:
            response['video_file'] = common_utils.get_respective_video_file(file_name)
    if bool(material_type) and material_type.lower() == const.VIDEO:
        if not bool(caption_extraction_status) or caption_extraction_status.lower() == 'failed':
            response['isCaptionExtractionRequired'] = True
    return response

def resume_other_waiting_executions_with_task_success(file_name, metadata_extraction_status = None , caption_extraction_status = None, metadataExtractionResponse = None):
    print(f"resume_other_waiting_executions_with_task_success fileName: {file_name}")
    try:
        status_table_records = get_records_by_primary_key(segmentation_status_table, {'fileName': file_name})
        if bool(status_table_records):
            for req_info in status_table_records:
                check_assets_token = req_info.get('checkAssetsTaskToken')
                line_item_id = req_info.get('lineItemId')
                key_dict = {const.FILE_NAME: file_name, const.LINE_ITEM_ID: line_item_id}
                if req_info.get(const.FASTTRACK_STATUS) == const.WAITING and bool(req_info.get('checkAssetsData')):
                    if req_info.get(const.WAIT_FOR_DEPENDENT_FILE):         
                        print(f"Resuming waiting for dependent file executions for file: {file_name}")
                        response = task_success_response_for_waiting_for_dependent_file(req_info, file_name)
                    else:
                        response = prepare_send_task_success_response(req_info, file_name, metadata_extraction_status, caption_extraction_status, metadataExtractionResponse)
                    resume_step_function_with_task_success(check_assets_token, response)
                    print(f"restarted: {key_dict}")   
                    update_data_in_table(segmentation_status_table, key_dict, {const.FASTTRACK_STATUS: "Succeeded"})
        else:
            print (f"No other waiting jobs found to resume for filename: {file_name}")
    except Exception as e:
        print (f"Error - resume_other_waiting_executions_with_task_success fileName: {file_name}, error: {str(e)}")
        print(traceback.print_exc())

def task_success_response_for_waiting_for_dependent_file(req_info, file_name):
    response = json.loads(req_info.get("checkAssetsData"))
    response['video_file'] = file_name
    response.pop(const.WAIT_FOR_DEPENDENT_FILE, None)
    return response


def resume_other_waiting_executions_with_task_failure(file_name, error_code=None, error_message=None):
    print(f"resume_other_waiting_executions_with_task_failure fileName: {file_name}")
    try:
        status_table_records = get_records_by_primary_key(segmentation_status_table, {'fileName': file_name})
        if bool(status_table_records):
            for req_info in status_table_records:
                    check_assets_token = req_info.get('checkAssetsTaskToken')
                    line_item_id = req_info.get('lineItemId')
                    key_dict = {const.FILE_NAME: file_name, const.LINE_ITEM_ID: line_item_id}
                    if req_info.get(const.FASTTRACK_STATUS) == const.WAITING:
                        resume_step_function_with_task_failure(check_assets_token, error_code, error_message)
                        print(f"resumed with Failed: {key_dict}")
                        update_data_in_table(segmentation_status_table, key_dict, {const.FASTTRACK_STATUS: "Failed"})
        else:
            print (f"No other waiting jobs found to resume for filename: {file_name}")
    except Exception as e:
        print (f"Error - resume_other_waiting_executions_with_task_failure fileName: {file_name}, error: {str(e)}")
        print(traceback.print_exc())
        

def update_old_db_records_with_new_filename(key, dsid, extension, s3_type, audio_lang_code):
    try:
        # update record in segmentation details table
        if s3_type == const.AUDIO and audio_lang_code:
            fileNameWithS3Type = dsid + "_" + audio_lang_code + "." + s3_type.lower()
        else:
            fileNameWithS3Type = dsid + "." + s3_type.lower()
        req_info_SD_table = get_records_by_primary_key(segmentation_details_table,
                                                          {'fileName': fileNameWithS3Type, 'dsid': dsid})
        if bool(req_info_SD_table):
            req_info_SD_table = req_info_SD_table[0]
            req_info_SD_table.update({'fileName': key})
            store_data_in_table(segmentation_details_table, req_info_SD_table)
            # delete old record
            delete_data_in_table(segmentation_details_table, {'fileName': fileNameWithS3Type, 'dsid': dsid})
            print (f"Updated old record with new fileName: {key} in segmentation_details_table and deleted old record with fileName: {fileNameWithS3Type}")
        else:
            print (f"No old records found in segmentation_details_table for old_file_name: {fileNameWithS3Type}")
        
        # update record in segmentation status table
        status_table_records = get_records_by_primary_key(segmentation_status_table,{'fileName': fileNameWithS3Type})
        if bool(status_table_records):
            for record in status_table_records:
                record.update({'fileName': key})
                store_data_in_table(segmentation_status_table, record)
                # delete old record
                line_item_id = record.get('lineItemId')
                delete_data_in_table(segmentation_status_table, {'fileName': fileNameWithS3Type, 'lineItemId': line_item_id})        
            print (f"Updated old records with new fileName: {key} in segmentation_status_table and deleted old records with fileName: {fileNameWithS3Type}")
        else:
            print (f"No old records found in segmentation_status_table for old_file_name: {fileNameWithS3Type}")
        
    except Exception as e:
        print (f"Error segmentation_details_table - update_old_db_records_with_new_filename old_file_name: {fileNameWithS3Type}, error: {str(e)}")
        print(traceback.print_exc())



def delete_data_in_table(table_name: str, key_dict: dict) -> None:
    """Delete data in table

    This method is used to delete the data in dynamodb table

    :param table_name: The name of the table
    :param key_dict: The key dict of the data e.g. {"id": "123"}
    :return: None"""
    table = boto3.resource('dynamodb').Table(table_name)
    print(table.delete_item(Key=key_dict))