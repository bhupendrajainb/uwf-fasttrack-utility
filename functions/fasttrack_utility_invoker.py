import copy

import boto3
import json
import os
import uuid
import sys
import logging

logger = logging.getLogger()
logger.setLevel(logging.DEBUG)
env = os.getenv('ENV')
SF_ARN = os.getenv('sfArn')
client = boto3.client('stepfunctions')


def handler(event, context):
    print('event: ', event)
    records = event["Records"]
    for record in records:
        body = record["body"]
        invoke_service(json.loads(body))


def invoke_service(sf_request):
    sf_arn = SF_ARN
    response_queue = copy.deepcopy(sf_request.get("responseQueue"))
    sf_request["response_queue"] = response_queue
    try:
        response = client.start_execution(
            stateMachineArn=sf_arn,
            name=sf_request.get('request_id'),
            input=json.dumps(sf_request)
        )
        logging.info(f"response: {response}")
    except Exception as e:
        print("Exception while invoking the step function: ", e)
        exc_type, exc_obj, exc_tb = sys.exc_info()
        fname = os.path.split(exc_tb.tb_frame.f_code.co_filename)[1]
        logger.error(
            f"Request id: {sf_request.get('request_id')}, exception type: {exc_type.__name__}, exception is: {exc_obj}, filename: {fname}, line number: {exc_tb.tb_lineno}")

        if exc_type.__name__ == "ExecutionAlreadyExists":
            requestId = str(uuid.uuid4())[:20] + '-' + sf_request.get('crid')
            logging.info(f"requestId for duplicate request: {requestId}")
            # sf_request['request_id'] = requestId
            payload = sf_request
            payload['duplicate_request'] = True
            response = client.start_execution(
                stateMachineArn=sf_arn,
                name=requestId,
                input=json.dumps(sf_request)
            )
            logging.info(f"response for duplicate request: {response}")
