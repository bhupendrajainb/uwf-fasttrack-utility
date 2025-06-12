import logging

import shared.utils.sqs_invocation as sqs
import json
import os

logger = logging.getLogger()
logger.setLevel(logging.DEBUG)


sr_parent_sf_response_queue = os.getenv("smartRetrievalParentStepFunctionResponseQueue")


def handler(event, context):
    print('Event of Error Handler: ', event)

    if "response_queue" in event:
        response_queue = event.get('response_queue')
    else:
        response_queue = sr_parent_sf_response_queue

    response = sqs.send_to_sqs(
        response_queue,
        json.dumps(event)
    )
    return event
