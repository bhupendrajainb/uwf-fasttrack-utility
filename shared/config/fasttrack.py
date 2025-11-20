config = {
    "errors": {
        "VALIDATION_REQUEST_ERROR": {
            "code": "SR400",
            "msg": "Error during request validation : %s"
        },
        "VALIDATION_DSID_CRID_ERROR": {
            "code": "SR400",
            "msg": "Crid or Dsid must be present"
        },
        "EMPTY_ASSETS_ERROR": {
            "code": "SR400",
            "msg": "Required Assets are not found in VMS for DSID: {}"
        },
        "ASSETS_NOT_FOUND": {
            "code": "SR400",
            "msg": "Assets not present for dsid: %s"
        },
        "ERROR_IN_DB_SAVE_OPERATION": {
            "code": "SR400",
            "msg": "Exception occured while saving asset info in databse"
        },
        "ERROR_IN_DB_OPERATION": {
            "code": "SR400",
            "msg": "Exception occured while fetching data from database with materialId: %s"
        },
        "ERROR_IN_DB_UPDATE_OPERATION": {
            "code": "SR400",
            "msg": "Exception occured while updating data UUID : %s"
        },
        "ERROR_IN_DB_UPDATE_OPERATION_FOR_REQUEST": {
            "code": "SR400",
            "msg": "Exception occured while updating data in db"
        },
        "ERROR_IN_MAYOR_MCCHEESE": {
            "code": "SR400",
            "msg": "Exception occurred while call mayormccheese"
        },
        "MATERIAL_NOT_FOUND_IN_DB": {
            "code": "SR400",
            "msg": "Asset info not found in db with UUID : %s"
        },
        "EXCEPTION_AT_MAYOR_MCCHEESE": {
            "code": "SR500",
            "msg": "%s"
        },
        "API_CALL_ERROR": {
            "code": "CW999",
            "msg": "Exception occured while fetching response from API"
        },
        "XML_TO_DIC_ERROR": {
            "code": "CW999",
            "msg": "Exception occured while parsing xml to json"
        },
        "DIC_TO_XML_ERROR": {
            "code": "CW999",
            "msg": "Exception occured while parsing json to xml"
        },
        "EMPTY_USER_RESPONSE": {
            "code": "CW999",
            "msg": "Empty response received for GetUserByName"
        },
        "EMPTY_CLIPS_BY_DSID_RESPONSE": {
            "code": "CW999",
            "msg": "Empty response received for GetClipsByDsid"
        },
        "DSID_NOT_FOUND": {
            "code": "CW999",
            "msg": "No asset exists with DSID's (%s) in Alias and will be retried again."
        },
        "EMPTY_LOGGER_CLIPS_RESPONSE": {
            "code": "CW999",
            "msg": "Empty response received for GetLoggerClips"
        },
        "EMPTY_MATERIAL_BY_DSID_RESPONSE": {
            "code": "FM1009",
            "msg": "Empty response received for GetMaterialIdFromDsid: %s"
        },
        "MATERIAL_ID_NOT_FOUND_IN_RESPONSE": {
            "code": "FM1001",
            "msg": "Material ID not found for this DSID : %s"
        },
        "INVALID_MATERIAL_ID_FOR_DSID": {
            "code": "FM1008",
            "msg": "Got invalid material ID for DSID %s from VMS. Material ID %s"
        },
        "GRAPHIC_FRAME_DURATION_ERROR": {
            "code": "FM1005",
            "msg": "FrameDuration Not available from the VMS response for DSID : %s, MaterialID : %s"
        },
        "GRAPHIC_SET_FRAME_ERROR": {
            "code": "CW999",
            "msg": "Unable to calcualte primaryDuration and endFrame due to null or empty frameDuration for Graphic DSID = [%s]"
        },
        "NO_SELECTED_ASSETS_ERROR": {
            "code": "UWFVLD164",
            "msg": "No matched Destination Format Assets found for {} material with language : {}"
        },
        "NO_CURRENT_MATERIAL_FOUND": {
            "code": "CW999",
            "msg": "No current material found in request"
        },
        "NO_CLIPS_INFO_FOUND": {
            "code": "CW999",
            "msg": "Empty response received for GetClipsByDsid"
        },
        "MATCHED_TEMPLATE_NOT_FOUND": {
            "code": "ASL401",
            "msg": "Template Not matched with language %s"
        },
        "ITEM_NOT_FOUND_IN_VIDISPINE": {
            "code": "ASL402",
            "msg": "Dsid is not present in vidispine"
        },
        "MATERIAL_URL_NOT_MATCHED": {
            "code": "ASL403",
            "msg": "EPD Configured Videos did not match with the source"
        },
        "MATERIAL_URL_IS_EMPTY": {
            "code": "ASL403",
            "msg": "Material URLs is not present"
        },
        "AUDIO_TEMPLATE_NOT_MATCHED": {
            "code": "ASL404",
            "msg": "Audio template not matched"
        },
        "AUDIO_TEMPLATE_NOT_PRESENT": {
            "code": "ASL405",
            "msg": "Audio template is not present for the selected material"
        },
        "SUBTITLE_TEMPLATE_NOT_MATCHED": {
            "code": "ASL406",
            "msg": "Subtitle template not matched for the selected material"
        },
        "CAPTION_TEMPLATE_NOT_MATCHED": {
            "code": "ASL407",
            "msg": "Caption template not matched for the selected material"
        },
        "AUDIO_MATERIALS_FOUND_FOR_DSID":
            {
                "code": "ASL408",
                "msg": "Audio materials is not present for the DSIDs"
            },
        "EMBEDDED_CAPTION_TEMPLATE_NOT_MATCHED": {
            "code": "ASL409",
            "msg": "Embedded Caption template not matched for the selected material"
        },
        "EMBEDDED_CAPTION_TEMPLATE_NOT_CONFIGURED": {
            "code": "ASL410",
            "msg": "Embedded Caption template not configured in target"
        },
        "MATERIAL_VALIDATION_FAILED": {
            "code": "ASL411",
            "msg": "Material validation failed"
        },
        "SUCCESS": {
            "code": "ASL200",
            "msg": "Asset already fetched"
        },
        "UNEXPECTED_ERROR": {
            "code": "SR500",
            "msg": "Unexpected Error Occured in Smart Retrieval"
        },
        "ITEM_NOT_FOUND_IN_VIDISPINE_FOR_CRID": {
            "code": "SR100",
            "msg": "CRID: {} is not present in vidispine"
        },
        "ASSET_NOT_FOUND_WITH_SUBTYPE": {
            "code": "SR404",
            "msg": "Required Assets are not found in Vidispine for DSID: {} for subt type {}"
        },
        "COLLECTION_ID_NOT_PRESENT": {
            "code": "SR100",
            "msg": "Collection Id for CRID: {} is not present in vidispine"
        },
        "ERROR_READING_S3_FILE": {
            "code": "SR412",
            "msg": "Unable to read S3 file"
        },
        "REQUEST_S3_PATH_NOT_PRESENT": {
            "code": "SR500",
            "msg": "request_s3_path key not present in Asset Retrieval response"
        },
        "COLLECTION_NOT_FOUND_IN_VIDISPINE_FOR_COLLECTIONID": {
            "code": "SR404",
            "msg": "No ancestor collection found in vidispine for collection id {}"
        },
        "ERROR_WHILE_FETCHING_DV_XML_CHECKSUM": {
            "code": "SR413",
            "msg": "Error occured while fetching checksum for DV XML file"
        },
        "SQS_ERROR": {
            "code": "SR414",
            "message": "Error while sending status to response SQS"
        },
        "MATERIAL_NOT_FOUND_IN_VIDISPINE_FOR_COLLECTIONID": {
            "code": "SR404",
            "msg": "No Items found in vidispine for collection id {}"
        },
        "EMPTY_RETRIEVLAL_FILES_OBJECT": {
            "code": "SR500",
            "msg": "No Materials are there for Retrieval"
        },
        "METADATA_EXTRACTION_FAILED": {
            "code": "SR500",
            "msg": "Fail Response recieved from Metadata Extraction"
        },
        "ASSET_CHECKSUM_EMPTY": {
            "code": "SR400",
            "msg": "Asset checksum is empty for mediaId: {}"
        },
        "SEGMENT_CLIP_DATA_NOT_FOUND": {
            "code": "SR400",
            "msg": "crmam_segments_clips property not found for mediaId: {}"
        },
        "SEGMENT_DSIDS_NOT_FOUND": {
            "code": "SR400",
            "msg": "Requested Segment DSIDs not found in Vidispine for {}"
        },
        "ASSET_RETRIEVAL_FAILED": {
            "code": "SR500",
            "msg": "Assets retrieval failed"
        },
        "EPD_ERROR": {
            "code": "SR500",
            "msg": "Unable to get material technical details from EPD. Please contact UWF Team."
        },
        "NO_SEGMENT_DETAILS": {
            "code": "SR404",
            "msg": "No segment details found for DSID: {}"
        },
        "ASSETS_NOT_FOUND_IN_VIDISPINE_VMS": {
            "code": "SR400",
            "msg": "Required Assets are not found in VIDISPINE and VMS for DSID: {}"
        },
        "DATA_ISSUE": {
            "code": "SR400",
            "msg": "{} empty for VMS material_id: {}"
        },
        "GENERIC_DESCRIPTIVE_ERROR_MESSAGE": {
            "code": "SR500",
            "msg": "Technical error occurred while processing request in FastTrack Utility. Please contact UWF Team."
        },
    }
}
