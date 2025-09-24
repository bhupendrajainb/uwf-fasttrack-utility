import logging

import shared.utils.sqs_invocation as sqs
import json
import os
from shared.utils import const

logger = logging.getLogger()
logger.setLevel(logging.DEBUG)


sr_parent_sf_response_queue = os.getenv("smartRetrievalParentStepFunctionResponseQueue")


def handler(event, context):
    print('Event of Error Handler: ', event)
    fallback_provider_details = event.get("fallbackProviderDetails")
    if bool(fallback_provider_details):
        is_fasttrack_caption_conversion = fallback_provider_details.get("isFastTrackCaptionConversion", False)
        if is_fasttrack_caption_conversion:
            output_params = event.get(const.OUTPUT_PARAMS, {})
            output_params['state'] = "Failed"
            output_params['status'] = "Failed"
            error = event.get("error")
            error_cause = json.loads(error.get("Cause"))
            error_message = error_cause.get("errorMessage")
            output_params["errorMessage"] = error_message
            event["errorMessage"] = error_message


    if "response_queue" in event:
        response_queue = event.get('response_queue')
    else:
        response_queue = sr_parent_sf_response_queue

    response = sqs.send_to_sqs(
        response_queue,
        json.dumps(event)
    )
    return event
