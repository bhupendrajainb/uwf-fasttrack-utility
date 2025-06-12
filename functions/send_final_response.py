import logging
import os
import json

import shared.utils.sqs_invocation as sqs

logger = logging.getLogger()
logger.setLevel(logging.DEBUG)

sr_parent_sf_response_queue = os.getenv("smartRetrievalParentStepFunctionResponseQueue")


def handler(event, context):
    print('Event of Sending Final Response: ', event)
    request = event
    result = dict()
    req = request[0]
    if 'Payload' in req:
        result = req.get('Payload')
    else:
        result = req
    status = result.get('status')
    result['source'] = 's3'
    if bool(status) and status.lower() in ['failed']:
        raise Exception(result.get('errorMessage'))

    print('Sending response to parent SF: ', result)

    if "response_queue" in result:
        response_queue = result.get("response_queue")
    else:
        response_queue = sr_parent_sf_response_queue

    response = sqs.send_to_sqs(
                response_queue,
                json.dumps(result)
            )
    return response
