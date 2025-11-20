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
    region = 'us-east-1'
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
