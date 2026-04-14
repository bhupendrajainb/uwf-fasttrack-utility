import logging
import os
from datetime import datetime
import boto3
import json
import time
import shared.utils.const as const
from shared.utils.s3util import read_from_s3
from dateutil import parser
from uwf_fsp_common_utility.aws.dynamodb.dynamodb_utils import get_records_by_primary_key, store_data_in_table, \
    update_data_in_table

logger = logging.getLogger()
logger.setLevel(logging.DEBUG)

segmentation_details_table = os.getenv('segmentationDetailsTable')
segmentation_status_table = os.getenv(const.SEGMENTATION_STATUS_TABLE)


# fallbackProviderDetails : {
# 	"s3Bucket" =
# 	"path" = (Optional)
# 	"prefix" =
# 	"type" = "Video"
# 	"selection" = dateAscending. == Select first file of that type/prefix. (Optional)
# 	"language" = (Optional), bcp47 language code. No default value.
# }


s3_client = boto3.client("s3")

allowed_format_for_type = {
    "video": ["video", "textedmaster"],
    "audio": ["audio", "wav"],
    "caption": ["closedcaptions", "timed text", "timedtext"],
    "subtitle": ["closedcaptions", "timed text", "timedtext"]
}


def handler(event, context):
    response = {}
    print('Event of S3 Check File: ', event)
    validate_request(event)
    fallback_provider_details = event['fallbackProviderDetails']
    s3_type = fallback_provider_details['type']
    prefix_type = fallback_provider_details.get('prefixType')
    bucket_name = fallback_provider_details['s3Bucket']
    prefix = fallback_provider_details.get('prefix')
    file, metadata_file, video_file, side_car_file = (lookup_file_in_s3_bucket(event['fallbackProviderDetails']))
    print("file>>>", file)
    print("metadata_file>>>", metadata_file)
    print("video_file>>>", video_file)
    print("side_car_file>>>", side_car_file)
    file_lookup_response = {}
    event['source'] = 's3'
    if prefix_type is not None and prefix_type == 'dsid':
        if not bool(file):
            flight_start_time = fallback_provider_details.get('flightStartTime')
            start_time = parser.parse(flight_start_time)
            time_zone_info = start_time.tzinfo
            current_date_time = datetime.now(tz=time_zone_info)
            if current_date_time < start_time:
                event[const.IS_FILE_PRESENT] = False
            else:
                raise Exception(f'No files found in Bucket {bucket_name} for {s3_type} with {prefix}')
        else:
            event['file'] = file
            step_info = []
            event['stepInfo'] = [
                {
                    "step": 'File Lookup in S3',
                    'requestSentOn': step_info[0].get('requestSentOn') if bool(step_info) else int(round(time.time() * 1000)),
                    'requestCompletedOn': int(round(time.time() * 1000))
                }
            ]

            s3_file_path = const.S_3_S.format(bucket_name, file)
            correlation_data = event.get(const.CORRELATION_DATA)
            external_reference_id = correlation_data.get('externalReferenceId')
            work_order_code = correlation_data.get('workorderCode')
            line_item_id = external_reference_id.split("_")[1]
            omf_order_id = external_reference_id.split("_")[0]
            req_info = get_records_by_primary_key(segmentation_details_table, {'fileName': file, 'dsid': prefix})
            print("req_info>>>", req_info)
            if bool(req_info):
                req_info = req_info[0]
                update_data_in_table(segmentation_details_table, {'fileName': file, 'dsid': prefix}, {'lineItemId': line_item_id, 'omfOrderId': omf_order_id})
            else:
                store_data_in_table(segmentation_details_table, {'fileName': file, 'dsid': prefix, 'workOrderCode': work_order_code, 'lineItemId': line_item_id, 'omfOrderId': omf_order_id})
            event['kind'] = ''
            # event['metadata_file'] = metadata_file
            event[const.LINE_ITEM_ID] = line_item_id
            if bool(s3_type) and s3_type.lower() in ('caption', 'audio', 'subtitle'):
                event['video_file'] = video_file
                event['status'] = "Succeeded"
                event['sst_id'] = ''
                # event['metadata'] = {}
                event['isMetadataExtractionRequired'] = True
                correlation_data = event.get(const.CORRELATION_DATA)
                correlation_data['assetType'] = event.get('assetType')
                correlation_data['request_asset_obj'] = json.dumps(event)
                event.update({const.CORRELATION_DATA: correlation_data})
                return event
            if bool(req_info):
                metadata_extraction_status = req_info.get('metadataExtractionStatus')
                caption_extraction_status = req_info.get('captionExtractionStatus')
                if not bool(metadata_extraction_status) or metadata_extraction_status.lower() == 'failed':
                    event['isMetadataExtractionRequired'] = True
                else:
                    ffprobe_metadata = json.loads(req_info.get('metadataExtractionResponse'))
                    ffprobe_metadata_values = dict(list(ffprobe_metadata.values())[0])
                    ffprobe_metadata.update({s3_file_path: ffprobe_metadata_values})
                    event['status'] = metadata_extraction_status
                    event['source'] = 's3'
                    event['sst_id'] = req_info.get('sst_id')
                    correlation_data = event.get(const.CORRELATION_DATA)
                    correlation_data['assetType'] = event.get('assetType')
                    correlation_data['request_asset_obj'] = json.dumps(event)
                    event.update({const.CORRELATION_DATA: correlation_data})
                    event['metadata'] = ffprobe_metadata
                    print("ffprobe_metadata ::",ffprobe_metadata)
                    print('video_file::',video_file)
                    print('s3_type::',s3_type)
                    if bool(s3_type) and s3_type.lower() == 'audio' and bool(video_file):
                        event['video_file'] = video_file
                        video_info = get_records_by_primary_key(segmentation_details_table,
                                                            {'fileName': video_file, 'dsid': prefix})
                        print('video_info: ', video_info)
                        if bool(video_info):
                            video_info = video_info[0]
                            video_ffprobe = json.loads(video_info.get('metadataExtractionResponse'))
                            video_metadata_values = dict(list(video_ffprobe.values())[0])
                            video_s3_file_path = const.S_3_S.format(bucket_name, video_file)
                            ffprobe_metadata.update({video_s3_file_path: video_metadata_values})
                if not bool(caption_extraction_status) or caption_extraction_status.lower() == 'failed':
                    event['isCaptionExtractionRequired'] = True
            else:
                event['isMetadataExtractionRequired'] = True
                event['isCaptionExtractionRequired'] = True

            if not event.get('isMetadataExtractionRequired') and not event.get('isCaptionExtractionRequired'):
                update_data_in_table(segmentation_details_table, {'fileName': file, 'dsid': prefix}, {'fasttrackStatus': 'succeeded'})

        return event
    if file is not None:
        file_lookup_response['file'] = file
        event['file'] = file
        if metadata_file is not None:
            metadata_response = read_from_s3(bucket_name, metadata_file)
            if bool(metadata_response) and s3_type.lower() != 'video':
                material_metadata = metadata_response.get('material_metadata')
                if bool(material_metadata):
                    metadata = {}
                    metadata.update({file: material_metadata})
                    response[const.METADATA] = metadata
                    correlation_data = event.get(const.CORRELATION_DATA)
                    correlation_data[const.REQUEST_ID] = event.get(const.REQUEST_ID)
                    correlation_data['crid'] = event.get('crid')
                    correlation_data['assetType'] = event.get('assetType')
                    correlation_data['request_asset_obj'] = json.dumps(event)
                    response[const.CORRELATION_DATA] = correlation_data
                    response['sst_id'] = ''
                    response['status'] = 'Succeeded'
                    return {const.PAYLOAD.capitalize(): response}
            file_lookup_response['metadata_file'] = metadata_file
            event['metadata_file'] = metadata_file
            print('file_lookup_response: ', file_lookup_response)
            print('video_file: ', video_file)
            print('s3_type: ', s3_type)
            if bool(s3_type) and s3_type.lower() == 'audio' and bool(video_file):
                print('video_file: ', video_file)
                video_info = get_records_by_primary_key(segmentation_details_table,{'fileName': video_file, 'dsid': prefix})
                print('video_info: ', video_info)
    return event


def validate_request(event):
    # Throw exception if event and mandatory values are not present
    if 'fallbackProviderDetails' not in event:
        raise Exception('fallbackProviderDetails is missing')
    else:
        if 's3Bucket' not in event['fallbackProviderDetails']:
            raise Exception('s3Bucket is missing')
        if 'prefix' not in event['fallbackProviderDetails']:
            raise Exception('prefix is missing')
        if 'type' not in event['fallbackProviderDetails']:
            raise Exception('type is missing')
        elif event['fallbackProviderDetails']['type'].lower() not in allowed_format_for_type:
            raise Exception('type is not allowed')
        elif event['fallbackProviderDetails']['type'].lower() in ('caption', 'audio', 'subtitle') and 'language' not in \
                event['fallbackProviderDetails']:
            raise Exception('language is missing for caption type')

        # Set default value for optional fields if not present.
        if 'selection' not in event['fallbackProviderDetails']:
            # dateDescending is to get the latest file.
            # dateAscending is to get the oldest file.
            event['fallbackProviderDetails']['selection'] = 'dateDescending'
        if 'path' not in event['fallbackProviderDetails']:
            event['fallbackProviderDetails']['path'] = ''


def lookup_file_in_s3_bucket(fallbackProviderDetails):
    print('Fallback Provider Details: ', fallbackProviderDetails)

    bucket_name = fallbackProviderDetails['s3Bucket']
    s3_path = fallbackProviderDetails['path']
    s3_prefix = fallbackProviderDetails['prefix']
    s3_type = fallbackProviderDetails['type']
    s3_selection = fallbackProviderDetails['selection']
    prefix_type = fallbackProviderDetails.get('prefixType')
    allowed_format_for_type = json.loads(fallbackProviderDetails.get('jobType'))
    embedded_audio_language = get_embedded_audio_language(fallbackProviderDetails)

    metadata_files = []
    files = get_files(bucket_name, s3_path, s3_prefix, s3_selection)
    print('lookup_file_in_s3_bucket-files: ', files)
    media_files = list(filter(lambda x: "json" not in x['Key'] and 'xml' not in x['Key'], files))
    metadata_files = list(filter(lambda y: "json" in y['Key'] or 'xml' in y['Key'], metadata_files if prefix_type == 'dsid' else files))
    file_found = False

    latest_rendition = ''

    filtered_rendition_media_files = []

    if bool(media_files) and prefix_type != 'dsid':
        latest_rendition = media_files[0].get('Key').split(".")[0].split("_")[-2]
        filtered_rendition_media_files = list(filter(lambda x: latest_rendition in x['Key'], media_files))
        filtered_rendition_media_files.sort(key=lambda x: int(x.get('Key').split(".")[0].split("_")[-1].replace("R", "").replace("r", "")), reverse=True)

    if prefix_type == 'dsid':
        filtered_rendition_media_files = list(filter(lambda x: x['Key'].split(".")[0] == s3_prefix, media_files))
        audio_formats = allowed_format_for_type.get('audio')
        if audio_formats:
            audio_media_files = (list(filter(lambda x: x['Key'].split(".")[-1].lower() in audio_formats,
                                                              media_files)))
            print('audio_media_files: ', audio_media_files)

    for file in filtered_rendition_media_files:
        file_name = file['Key']
        formats = allowed_format_for_type[s3_type.lower()]
        print(f"file_name: {file['Key']}, size: {file['Size']}, date: {file['LastModified']}")
        if s3_type.lower() == 'video':
            for format in formats:
                if format in file['Key'].lower():

                    sideCar_audio_file = None
                    # if video, and check if sideCar audio is required for embedded audio languages
                    print("embedded_audio_language::", embedded_audio_language)
                    if bool(embedded_audio_language) and len(embedded_audio_language) > 0:
                        sideCar_audio_file_not_found = []
                        sideCar_audio_file = []
                        for side_car_language in embedded_audio_language:
                            sidecar_file_name = s3_prefix + "_" + side_car_language
                            print('sidecar_file_name: ', sidecar_file_name)
                            # check if sideCar audio file is present in S3 media files list
                            if audio_media_files and len(audio_media_files) > 0:
                                audio_file_found = True
                                filtered_audio_media_files = list(filter(lambda x: x['Key'].split(".")[0] == sidecar_file_name,
                                           audio_media_files))
                                print('filtered_audio_media_files::',filtered_audio_media_files)           
                                if bool(filtered_audio_media_files) and len(filtered_audio_media_files) > 0:
                                    for audio_file in filtered_audio_media_files:
                                        file_name = audio_file['Key']
                                        sideCar_audio_file.append(file_name)
                                        audio_file_found = True
                                if audio_file_found != False:
                                    sideCar_audio_file_not_found.append(side_car_language)
                        
                        if sideCar_audio_file_not_found is not None and len(sideCar_audio_file_not_found) > 0:
                            print('SideCar audio file not found for languages: ', sideCar_audio_file_not_found)
                        else:
                           return file_name, None, None, sideCar_audio_file

                    if prefix_type == 'dsid':
                        return file_name, None, None, sideCar_audio_file

                    jsonFile = get_respective_metadata_file(bucket_name, '', file['Key'], metadata_files, s3_type)
                    if jsonFile != '':
                        print('Found file: ', file)
                        file_found = True
                        return file_name, jsonFile, None, sideCar_audio_file
                    else:
                        raise Exception('Video Metadata file is not available in the bucket')

        elif s3_type.lower() == 'audio':
            # Look for sideCar audio file for the sideCar Lineitem.
            side_car_language = fallbackProviderDetails['language']
            video_file_name = ''
            if prefix_type == 'dsid':
                video_formats = allowed_format_for_type[const.VIDEO.lower()]
                video_files = list(filter(lambda x: x['Key'].split(".")[-1].lower() in video_formats,
                                              filtered_rendition_media_files))
                video_file_name = video_files[0]['Key']
            sidecar_file_name = s3_prefix + "_" + side_car_language
            # check if sideCar audio file is present in S3 media files list
            if audio_media_files and len(audio_media_files) > 0:
                filtered_audio_media_files = list(filter(lambda x: x['Key'].split(".")[0] == sidecar_file_name,
                                                         audio_media_files))
                if bool(filtered_audio_media_files) and len(filtered_audio_media_files) > 0:
                    for audio_file in filtered_audio_media_files:
                        file_name = audio_file['Key']
                        return file_name, None, video_file_name, None
        elif s3_type.lower() == 'caption' or s3_type.lower() == 'subtitle':
            language = fallbackProviderDetails['language']
            video_file_name = ''
            if prefix_type == 'dsid':
                is_fasttrack_caption_conversion = fallbackProviderDetails.get(const.IS_FASTTRACK_CAPTION_CONVERSION, False)
                if not bool(is_fasttrack_caption_conversion):
                    video_formats = allowed_format_for_type[const.VIDEO.lower()]
                    video_files = list(filter(lambda x: x['Key'].split(".")[-1].lower() in video_formats, filtered_rendition_media_files))
                    video_file_name = video_files[0]['Key']
            for format in formats:
                if format in file['Key'].lower():
                    if prefix_type == 'dsid':
                        return file_name, None, video_file_name, None
                    jsonFile = get_respective_metadata_file(bucket_name, language, file['Key'], metadata_files, s3_type)
                    if jsonFile != '':
                        print('Found file: ', file, ', required Language', language)
                        file_found = True
                        return file['Key'], jsonFile, None, None
    print('Prefix type before file not found: ', prefix_type)
    if not file_found and prefix_type != 'dsid':
        raise Exception('No files found in S3 for ' + s3_type + ' with prefix ' + s3_path + s3_prefix)

    return None, None, None, None


# audio_mapping = [{"language":"en-US","layout":"5.1","channelNumber":"5"},{"language":"en-US","layout":"stereo","channelNumber":"1"}]}
def get_audio_mapping(audio_mapping):
    language_list = []
    if audio_mapping is not None and audio_mapping != '':
        for audio_map in audio_mapping:
            if 'language' in audio_map:
                language_list.append(audio_map.get('language'))
    return language_list


def get_embedded_audio_language(fallbackProviderDetails):
    try:
        embedded_audio_language = fallbackProviderDetails.get('audioMapping')
        embedded_language_list = []
        if embedded_audio_language:
            audio_mapping = json.loads(embedded_audio_language)
            source_language_list = []
            target_language_list = []
            if 'sourceAudioMapping' in audio_mapping:
                source_language_list = get_audio_mapping(audio_mapping.get('sourceAudioMapping'))
                print('Source Language List: ', source_language_list)
            if 'targetAudioMapping' in audio_mapping:
                target_language_list = get_audio_mapping(audio_mapping.get('targetAudioMapping'))
                print('Target Language List: ', target_language_list)
            if source_language_list and len(source_language_list) > 0 \
                and target_language_list and len(target_language_list) > 0:
                for target_language in target_language_list:
                    if target_language not in source_language_list:
                        # If the target_language not  in sourceAudioMapping, then we need to check the sidecar file
                        embedded_language_list.append(target_language)
    except Exception as e:
        print("Exception in getting embedded audio language: ", str(e))
        embedded_language_list = []
    return embedded_language_list

def get_files(bucket_name, s3_path, s3_prefix, s3_selection):
    response = s3_client.list_objects_v2(Bucket=bucket_name, Prefix=s3_path + s3_prefix)
    if 'Contents' not in response:
        return []
    files = response.get("Contents")
    reverse = True
    if s3_selection == "dateAscending":
        reverse = False
    files.sort(key=lambda x: x['LastModified'], reverse=reverse)
    return files


def get_respective_metadata_file(source_bucket, material_language, file_name, metadata_file_list, material_type):
    file_name_list = file_name.split("_")
    print("source_bucket>>>", source_bucket)
    print("material_language>>>", material_language)
    print("file_name>>>", file_name)
    print("metadata_file_list>>>", metadata_file_list)
    print("material_type>>>", material_type)
    file_type = file_name_list[1]
    version_extension = file_name_list[-1]
    version = version_extension.split(".")[0].lower().replace("r", "")
    for metadata_file in metadata_file_list:
        metadata_file_name = metadata_file['Key']
        metadata_file_name_list = metadata_file_name.split("_")
        metadata_file_type = metadata_file_name_list[1]
        metadata_version_extension = metadata_file_name_list[-1]
        metadata_version = metadata_version_extension.split(".")[0].lower().replace("r", "")
        if version == metadata_version:
            if material_type.lower() == 'video':
                if file_type.lower() == metadata_file_type.lower():
                    return metadata_file_name
            metadata_response = read_from_s3(source_bucket, metadata_file_name)
            if bool(metadata_response):
                material_metadata = metadata_response.get('material_metadata')
                if bool(material_metadata):
                    language = material_metadata[0].get('language')
                    if language == material_language and file_type.lower() == metadata_file_type.lower():
                        return metadata_file_name
    return ''
