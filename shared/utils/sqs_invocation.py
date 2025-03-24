import boto3
import uuid
import os

from botocore.config import Config

config = Config(
    retries={
        'mode': 'standard'
    }
)
def send_to_sqs(url, input_json_str, delay_sec=0):
    print(f"sending message to {url} with body: {input_json_str}")
    region = ''
    if 'us-east-1' in url:
        region = 'us-east-1'
    elif 'eu-west-1' in url:
        region = 'eu-west-1'
    if bool(region):
        sqs = boto3.client('sqs', config=config, region_name=region)
    else:
        sqs = boto3.client('sqs', config=config)

    if url.endswith(".fifo"):
        uid = str(uuid.uuid4())
        response = sqs.send_message(
            QueueUrl=url,
            MessageBody=input_json_str,
            MessageDeduplicationId=uid,
            MessageGroupId="uwf-fasttrack-utility"
        )
    else:
        response = sqs.send_message(
            QueueUrl=url,
            MessageBody=input_json_str,
            DelaySeconds=delay_sec
        )
    return response


def send_request_to_sqs_name(sqs_name, input_json_str, msg_group_id, delaysecond=0):
    print(f"sending message to {sqs_name} with body: {input_json_str}")
    sqs_obj = boto3.client('sqs', endpoint_url='https://sqs.'+os.getenv('region')+'.amazonaws.com/')
    sqs_obj_res = sqs_obj.get_queue_url(QueueName=sqs_name)
    url = sqs_obj_res['QueueUrl']
    print('Queue url: ', url)
    uid = str(uuid.uuid4())
    response = sqs_obj.send_message(
        DelaySeconds= delaysecond,
        QueueUrl=url,
        MessageBody=input_json_str,
        MessageDeduplicationId=uid,
        MessageGroupId=msg_group_id
    )
    print('Queue response: ',response)
    return response
