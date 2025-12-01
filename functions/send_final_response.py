import logging
import os
import json

import shared.utils.sqs_invocation as sqs
from shared.utils import const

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

    output_params = result.get(const.OUTPUT_PARAMS, {})
    output_params['state'] = "Completed"
    output_params['status'] = "Completed"
    fallback_provider_details = result.get(const.FALLBACK_PROVIDER_DETAILS, {})
    is_fasttrack_caption_conversion = fallback_provider_details.get("isFastTrackCaptionConversion")
    if is_fasttrack_caption_conversion:
        asset_selection_response = prepare_asset_selection_response(result)
        selected_material_url = asset_selection_response.get("selectedMaterialUrl")
        output_params['assetSelectionResponse'] = asset_selection_response
        output_params["selectedMaterialUrl"] = selected_material_url
    result[const.OUTPUT_PARAMS] = output_params

    response = sqs.send_to_sqs(
                response_queue,
                json.dumps(result)
            )
    return response


def prepare_asset_selection_response(request):
    asset_selection_response = dict()
    materials = dict()

    fallback_provider_details = request.get(const.FALLBACK_PROVIDER_DETAILS)
    dsid = fallback_provider_details.get(const.PREFIX)
    materials[dsid] = request.get(const.METADATA)

    material_urls = fallback_provider_details.get("materialURL")
    if bool(material_urls):
        selected_material_url = material_urls[0]
        asset_selection_response["selectedMaterialUrl"] = selected_material_url

    dsids = [{
        "requestType": "Program Segment",
        "dsid": dsid,
    }]

    asset_selection_response[const.MATERIALS] = materials
    asset_selection_response["Dsids"] = dsids
    return asset_selection_response
