from shared.utils import const


def handler(event, context):
    print('Event of preparing asset selection response: ', event)
    request = event[0]
    asset_selection_response = dict()
    materials = dict()

    fallback_provider_details = request.get(const.FALLBACK_PROVIDER_DETAILS)
    dsid = fallback_provider_details.get(const.PREFIX)
    materials[dict] = request.get(const.METADATA)

    dsids = [{
        "requestType": "Program Segment",
        "dsid": dsid,
    }]

    asset_selection_response[const.MATERIALS] = materials
    asset_selection_response["Dsids"] = dsids
    output_params = event.get(const.OUTPUT_PARAMS, {})
    output_params["assetSelectionResponse"] = asset_selection_response
    output_params["state"] = "Completed"
    output_params["status"] = "Completed"
    event[const.OUTPUT_PARAMS] = output_params
    return list(event)
