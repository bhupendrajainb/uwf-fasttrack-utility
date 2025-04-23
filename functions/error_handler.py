import logging

import shared.utils.sqs_invocation as sqs
import json
import os

logger = logging.getLogger()
logger.setLevel(logging.DEBUG)


sr_parent_sf_response_queue = os.getenv("smartRetrievalParentStepFunctionResponseQueue")


def handler(event, context):
    print('Event of Error Handler: ', event)

    if "responseQueue" in event:
        response_queue = event.get('responseQueue')
    else:
        response_queue = sr_parent_sf_response_queue

    response = sqs.send_request_to_sqs_name(
        response_queue,
        json.dumps(event),
        "s3-check-file-response",
    )
    return event
