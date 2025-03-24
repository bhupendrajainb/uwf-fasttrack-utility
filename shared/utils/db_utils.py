import json
import logging
import boto3
from boto3.dynamodb.conditions import Key, Attr
from datetime import datetime
from dateutil.relativedelta import relativedelta
import shared.utils.const as const
import os

logger = logging.getLogger()
logger.setLevel(logging.INFO)

table_name = os.getenv('ASSET_INFO_TABLE_NAME')
request_table_name = os.getenv('REQUEST_DETAILS_TABLE_NAME')
status_table_name = os.getenv('STATUS_DETAILS_TABLE_NAME')
# request_table_name = 'uwf-' + os.getenv('stage') + '-smart-retrieval-order-details'
# request_table_name = 'uwf-' + os.getenv('stage') + '-smart-retrieval-request-details'
asset_retrieval_table_name = 'uwf-' + os.getenv('stage') + '-asset-retrieval-jobid-status-table'

# status_table_name = 'uwf-' +os.getenv('stage') + '-smart-retrieval-status-details'

def save_request_details(data):
    print('****data****',data)
    expiration_time = datetime.strptime(datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S'),
                                        '%Y-%m-%d %H:%M:%S') + relativedelta(months=1)
    expiration_time = int(str(expiration_time.timestamp()).split('.')[0])
    data[const.EXPIRATIONTIME] = expiration_time
    logger.info("inside store record in db")
    table = boto3.resource(const.DYNAMODB).Table(request_table_name)
    print(table.put_item(Item=data))



def fetch_request_info_by_id(srId, dsid):
    logger.info("srid: {} dsid: {} table: {}".format(srId, dsid, request_table_name))
    table = boto3.resource(const.DYNAMODB).Table(request_table_name)
    logger.info('table details : {}'.format(table))
    response = table.query(
        KeyConditionExpression=Key('srId').eq(str(srId)) & Key('dsid').eq(str(dsid)),
        # FilterExpression=Attr('dsid').eq(dsid)
    )
    if response[const.ITEMS] and len(response[const.ITEMS]) > 0:
        data = response[const.ITEMS]
        return data[0]
    else:
        return None


def update_request_info_metadata_extraction_task_token(data):
    logger.info("inside update record in db")
    table = boto3.resource(const.DYNAMODB).Table(request_table_name)
    response = table.update_item(
        Key={
            'srId': str(data['srId']),
            'dsid': str(data['dsid'])
        },
        UpdateExpression='SET metadataExtractionTaskToken = :val1, updatedOn = :val2',
        ExpressionAttributeValues={
            ':val1': data['metadataExtractionTaskToken'],
            ':val2': data[const.UPDATEDON]
        }
    )
    logger.info("updated record with id {}".format(response))


def update_request_info_caption_extraction_task_token(data):
    logger.info("inside update record in db")
    table = boto3.resource(const.DYNAMODB).Table(request_table_name)
    response = table.update_item(
        Key={
            'srId': str(data['srId']),
            'dsid': str(data['dsid'])
        },
        UpdateExpression='SET captionExtractionTaskToken = :val1, updatedOn = :val2',
        ExpressionAttributeValues={
            ':val1': data['captionExtractionTaskToken'],
            ':val2': data[const.UPDATEDON]
        }
    )
    logger.info("updated record with id {}".format(response))

def updated_caption_extraction_status_in_request_info(data):
    logger.info("inside update record in db")
    table = boto3.resource(const.DYNAMODB).Table(request_table_name)
    response = table.update_item(
        Key={
            'srId': str(data['srId']),
            'dsid': str(data['dsid'])
        },
        UpdateExpression='SET captionExtractionStatus = :val1',
        ExpressionAttributeValues={
            ':val1': data['status']
        }
    )
    logger.info("updated record with id {}".format(response))