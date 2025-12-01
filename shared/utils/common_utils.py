import csv
from io import StringIO
import logging
from uwf_fsp_common_utility.aws.s3.s3_utils import store_request_to_s3

logger = logging.getLogger()
logger.setLevel(logging.DEBUG)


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
