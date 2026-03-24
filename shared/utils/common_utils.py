import csv
from io import StringIO
import logging
import os
import traceback
import shared.utils.const as const
from uwf_fsp_common_utility.aws.s3.s3_utils import store_request_to_s3, get_all_files_in_s3

logger = logging.getLogger()
logger.setLevel(logging.DEBUG)
stage = os.getenv('stage')
region = os.getenv('region')
fasttrack_bucket = os.getenv(const.FASTTACK_BUCKET_NAME, f"fasttrack-submission-master-storage-{stage}-{region}")

def convert_csv_to_json(file_data, bucket_name, key):
    try:
        segment_list = []
        csv_file = csv.DictReader(StringIO(file_data))
        for row in csv_file:
            segment_info = {
                "category": row.get('category'),
                "name": row.get('category'),
                "segmentDSID": row.get('segmentDSID'),
                "location": {
                    "start": row.get("timeIn"),
                    "end": row.get("timeOut")
                }
            }
            segment_list.append(segment_info)
        converted_json_data = {
            "validatedSegments": {
                "occurrences": segment_list
            }
        }
        store_request_to_s3(bucket_name, key.replace('.csv', '.json'), converted_json_data)
        return
    except Exception as e:
        logger.error("Exception in csv to json conversion:", e)


def get_respective_video_file(fileName):
    try:
        if get_material_type(fileName) == const.AUDIO:
            # for audio files: filename is "dsid_langcode.ext"
            fileNameWithoutExt = fileName.split(".")[0]
            fileNameWithoutExt = fileNameWithoutExt.split("_")[0]
        else:
            fileNameWithoutExt = fileName.split(".")[0]
        print("fileNameWithoutExt>>>", fileNameWithoutExt)
        files = get_all_files_in_s3(fasttrack_bucket, "", fileNameWithoutExt, "")
        print("files>>>", files)
        media_files = list(filter(lambda x: "json" not in x['Key'] and 'xml' not in x['Key'], files))
        video_files = list(filter(lambda x: x['Key'].split(".")[-1].lower() in const.VIDEO_FORMATS, media_files))
        print("video_files>>>", video_files)
        video_file_in_bucket = video_files[0]['Key']
        return video_file_in_bucket
    except Exception as e:
        print(f"Error in get_respective_video_file for fileName: {fileName}, error: {str(e)}")
        print(traceback.print_exc())
        return ""


def get_material_type(file_name):
    extension = file_name.split(".")[-1]
    if extension.lower() in const.VIDEO_FORMATS:
        return const.VIDEO
    elif extension.lower() in const.CAPTION_FORMATS:
        return const.CAPTION
    elif extension.lower() in const.AUDIO_FORMATS:
        return const.AUDIO
    else:
        return ""