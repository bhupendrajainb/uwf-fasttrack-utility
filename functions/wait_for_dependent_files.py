import logging
import os
from datetime import datetime
import boto3
import json
from shared.utils import const, common_utils
from dateutil import parser
from uwf_fsp_common_utility.aws.dynamodb.dynamodb_utils import store_data_in_table
from uwf_fsp_common_utility.aws.s3.s3_utils import read_from_s3

logger = logging.getLogger()
logger.setLevel(logging.DEBUG)

segmentation_status_table = os.getenv(const.SEGMENTATION_STATUS_TABLE)
s3_client = boto3.client("s3")


def handler(event, context):
    print('Event of wait for dependent files: ', event)
    task_token = event.get('taskToken')
    event = event.get('input')
    prefix = event.get('dsid')
    line_item_id = event.get('lineItemId')
    video_file = event.get('video_file')

    # check if video present in s3, if not present then update the record in dynamodb with waitForDependentFile as true and return
    # if not bool(video_file):
    #     video_file = common_utils.get_respective_video_file(event.get('file'))
    
    if not bool(video_file) and task_token is not None:
        print(f"Dependent video file is not present in s3 for file: {event.get('fileName')}. Updating the record in dynamodb with waitForDependentFile as true.")
        wait_for_file = prefix + "." + const.VIDEO
        store_data_in_table(segmentation_status_table, {
            const.FILE_NAME: wait_for_file,
            const.LINE_ITEM_ID: line_item_id,
            'checkAssetsTaskToken': task_token,
            'checkAssetsData': json.dumps(event),
            const.FASTTRACK_STATUS: const.WAITING,
            const.WAIT_FOR_DEPENDENT_FILE: True
            })
    else:
        event['video_file'] = video_file
        event.pop(const.WAIT_FOR_DEPENDENT_FILE, None)
        try:
            sf_client = boto3.client('stepfunctions')
            sf_client.send_task_success(
                taskToken=task_token,
                output=json.dumps(event)
            )
        except Exception as e:
            print("Error in send_task_success: ", e)
            return False