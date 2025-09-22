import os
import uuid
from shared.utils import const


def handler(event, context):
    request_map = dict()
    activity_static_data = event.get(const.STATIC_DATA)
    metadata = event.get(const.METADATA)
    encoding_package_id = metadata.get(const.ENCODING_PACKING_ID)
    work_order_code = metadata.get(const.WORK_ORDER_CODE)
    line_item_id = metadata.get(const.LINEITEM_ID, '')
    flight_start_time = event.get(const.FLIGHT_START_TIME)
    fallback_provider_details = dict()
    material_type = event.get(const.MATERIAL_TYPE)
    tags = event.get(const.TAGS)

    is_fasttrack_caption_conversion = check_fasttrack_caption_conversion(tags)
    if is_fasttrack_caption_conversion:
        fallback_provider_details[const.IS_FASTTRACK_CAPTION_CONVERSION] = is_fasttrack_caption_conversion
        fallback_provider_details[const.PREFIX] = event.get(const.VERSION_CODE_DSID)
        fallback_provider_details[const.LANGUAGE] = event.get("ccLanguage")
        fallback_provider_details["materialURL"] = event.get("materialURL")
        request_map["dsid"] = event.get(const.VERSION_CODE_DSID)

        request_map["isAssetSelectionResponseRequired"] = True

    utc_flight_start_time = flight_start_time[0:19] + "Z"

    fallback_provider_details[const.ENCODING_PACKING_ID] = encoding_package_id
    fallback_provider_details[const.PREFIX_TYPE] = 'dsid'
    fallback_provider_details[const.TYPE] = material_type
    fallback_provider_details[const.FLIGHT_START_TIME] = utc_flight_start_time
    fallback_provider_details[const.S3_BUCKET] = activity_static_data.get(const.S3_BUCKET)
    fallback_provider_details[const.JOB_TYPE] = activity_static_data.get(const.ALLOWED_FORMAT_TYPE_FOR_DSID)

    request_id = f"{str(uuid.uuid4())}-{work_order_code}-{line_item_id}-{material_type}"
    request_map[const.REQUESTID] = request_id
    request_map[const.MATERIAL_TYPE] = material_type

    request_map[const.FALLBACK_PROVIDER_DETAILS] = fallback_provider_details
    request_map[const.S3_BUCKET] = activity_static_data.get(const.S3_BUCKET)
    request_map["assetType"] = material_type

    output_params = dict()
    output_params[const.IS_FASTTRACK_CAPTION_CONVERSION] = True
    output_params[const.IS_FASTTRACK] = True
    output_params["isS3Source"] = True
    output_params["state"] = "In Progress"
    output_params["status"] = "In Progress"
    request_map[const.OUTPUT_PARAMS] = output_params
    return request_map


def check_fasttrack_caption_conversion(tags):
    if bool(tags) and const.UWF_FASTTRACK_CAPTION_CONVERSION in tags:
        return True
    return False