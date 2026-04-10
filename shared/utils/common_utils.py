import csv
from io import StringIO
import logging
import os
import time
import re
import boto3
import traceback
import shared.utils.const as const
from s3transfer.manager import TransferManager, TransferConfig
from uwf_fsp_common_utility.aws.s3.s3_utils import store_request_to_s3, get_all_files_in_s3

logger = logging.getLogger()
logger.setLevel(logging.DEBUG)
stage = os.getenv('stage')
region = os.getenv('region')
s3_client = boto3.client('s3')
sqs = boto3.client('sqs')

fasttrack_bucket = os.getenv(const.FASTTACK_BUCKET_NAME, f"fasttrack-submission-master-storage-{stage}-{region}")
S3_STATIC_BUCKET = os.getenv('S3_STATIC_BUCKET', f'uwf-fsp-static-{stage}-{region}')
FILE_RENAME_LOOKUP_CSV = os.getenv('FILE_RENAME_LOOKUP_CSV', const.DEFAULT_CSV_FILE_PATH)

FILE_RENAME_LOOKUP_CACHE_SECONDS = 24 * 60 * 60  # Time To Live (24 hrs)
FILE_RENAME_LOOKUP_CACHE = {"rows": None, "etag": None, "last_modified": None, "loaded_at": 0.0}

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
        files = get_all_files_in_s3(fasttrack_bucket, fileNameWithoutExt)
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


def get_file_rename_lookup(filename):

    try:
        new_filename = ""
        file_rename_require = False

        pattern = re.compile(
            r"^(?P<league>[^_]+)"                         # league always first
            r"(?:_Match_Replay)?"                         # optional Match_Replay
            r"(?:_(?P<team1>[^_]+))?"                     # optional team1 (single token)
            r"(?:_(?P<team2>[^_]+))?"                     # optional team2 (single token)
            r"(?:_(?P<dur>\d+s\d+m))?"                    # optional duration (e.g., 6s5m)
            r"(?:_(?P<locale>[A-Za-z]{2}-[A-Za-z]{2}))?"  # optional locale (e.g., en-US)
            r"(?:_(?P<extra>[^.]+))?"                     # optional extra
            r"\.(?P<ext>[A-Za-z0-9]+)$"
        )
        match = pattern.match(filename)
        if match:
            league = match.group("league") or ""
            team1 = match.group("team1") or ""
            team2 = match.group("team2") or ""
            ext = match.group("ext") or ""
            logger.info(f"League Name: {league} Team1: {team1} Team2: {team2} Extension: {ext}")
            if league:
                if (team1 and team2 and ext):
                    file_team_set = {normalize_team(team1), normalize_team(team2)}
                    csv_records = get_file_rename_lookup_csv_cached()
                    if csv_records:
                        required_cols = {"League Name", "Asset Episode Name", "DSID"}
                        cols_in_csv = set(csv_records[0].keys()) if csv_records and csv_records[0] else set()
                        missing = required_cols - cols_in_csv
                        if not missing:
                            league_records = [csv_rec for csv_rec in csv_records if csv_rec.get("League Name") == league]
                            if league_records:
                                for league_rec in league_records:
                                    episode = league_rec.get("Asset Episode Name", "")
                                    teams = extract_teams_from_episode(episode)
                                    if not teams:
                                        continue
                                    csv_team_set = {teams[0], teams[1]}
                                    # Match irrespective of order
                                    if csv_team_set == file_team_set:
                                        dsid = (league_rec.get("DSID") or "").strip()
                                        if dsid:
                                            return True, f"{dsid}.{ext}"
                            else:
                                logger.info(f"League records not found")
                        else:
                            logger.info(f"File rename lookup csv is missing required columns: {missing}")
                    else:
                        logger.info("No records found in file rename lookup csv")
                else:
                    logger.info(f"Team1 name, Team2 name and file extension not found in filename: {filename}")
            else:
                logger.info(f"League name not found in filename: {filename}")
        else:
            logger.info(f"No pattern matched for filename: {filename}")
    except Exception as e:
        logger.info(f"Failed in get file lookup': {str(e)}")
        return False, ""
    return file_rename_require, new_filename


def normalize_team(token):
    token = (token or "").strip().lower()
    return re.sub(r"[^a-z0-9]", "", token)


def get_file_rename_lookup_csv_cached(force_refresh=False):

    try:
        now = time.time()

        if FILE_RENAME_LOOKUP_CACHE["rows"] is not None and not force_refresh:
            cache_age = now - FILE_RENAME_LOOKUP_CACHE["loaded_at"]

            if cache_age < FILE_RENAME_LOOKUP_CACHE_SECONDS:
                metadata = s3_client.head_object(Bucket=S3_STATIC_BUCKET, Key=FILE_RENAME_LOOKUP_CSV)

                if (metadata.get("ETag") == FILE_RENAME_LOOKUP_CACHE["etag"] and metadata.get("LastModified") == FILE_RENAME_LOOKUP_CACHE["last_modified"]):
                    return FILE_RENAME_LOOKUP_CACHE["rows"]

        response = s3_client.get_object(Bucket=S3_STATIC_BUCKET, Key=FILE_RENAME_LOOKUP_CSV)

        resp_body = response["Body"].read().decode("utf-8-sig", errors="replace")
        csv_content = StringIO(resp_body)
        reader = csv.DictReader(csv_content)
        rows = list(reader)

        etag = response.get("ETag")
        last_modified = response.get("LastModified")

        if etag is None or last_modified is None:
            metadata = s3_client.head_object(Bucket=S3_STATIC_BUCKET, Key=FILE_RENAME_LOOKUP_CSV)
            etag = metadata.get("ETag")
            last_modified = metadata.get("LastModified")

        FILE_RENAME_LOOKUP_CACHE.update({
            "rows": rows,
            "etag": etag,
            "last_modified": last_modified,
            "loaded_at": now
        })

        logger.info("File Rename Lookup CSV loaded into cache | rows=%s | etag=%s", len(rows), FILE_RENAME_LOOKUP_CACHE["etag"])

        return rows

    except Exception as e:
        logger.error("Failed to load File Rename Lookup CSV: %s | Error: %s", FILE_RENAME_LOOKUP_CSV, str(e))
        return None


def extract_teams_from_episode(episode):
    if not episode:
        return None
    text = str(episode).strip()
    # standardize separators to 'v' so we can split consistently
    text = re.sub(r"\bvs\.\b", "vs", text, flags=re.IGNORECASE)
    text = re.sub(r"\bvs\b", "v", text, flags=re.IGNORECASE)
    # Split on ' v ' (with optional surrounding spaces)
    parts = re.split(r"\s+v\s+", text, maxsplit=1, flags=re.IGNORECASE)
    if len(parts) != 2:
        return None
    left = normalize_team(parts[0])
    right = normalize_team(parts[1])
    if not left or not right:
        return None
    return (left, right)


def copy_and_rename_s3_object(bucket_name, old_filename, new_filename):
    try:
        # 1. Get object size
        head_resp = s3_client.head_object(Bucket=bucket_name, Key=old_filename)
        object_size = head_resp["ContentLength"]
        # 2. Copy logic based on size
        MAX_FILE_SIZE = 4 * 1024 * 1024 * 1024  # 4 GB in bytes
        if object_size >= MAX_FILE_SIZE:
            copy_source = {"Bucket": bucket_name, "Key": old_filename}
            # Multipart copy via TransferManager
            config = TransferConfig(
                max_request_concurrency=20,
                multipart_threshold=5 * 1024 * 1024 * 1024,  # 5 GB in bytes,
                multipart_chunksize=1024 * 1024 * 512  # 512 MB chunks
            )
            manager = TransferManager(s3_client, config)
            future = manager.copy(
                copy_source=copy_source,
                bucket=bucket_name,
                key=new_filename
            )
            # Wait until copy completes
            future.result()
            manager.shutdown()
            logger.info(f"Multipart copied - Old File: {old_filename} to New File: {new_filename} successfully.")
        else:
            copy_source = {"Bucket": bucket_name, "Key": old_filename}
            s3_client.copy_object(Bucket=bucket_name, CopySource=copy_source, Key=new_filename)
            logger.info(f"Copy Object copied - Old File: {old_filename} to New File: {new_filename} successfully.")
        s3_client.delete_object(Bucket=bucket_name, Key=old_filename)
        logger.info(f"File: {old_filename} deleted successfully.")
        return True
    except Exception as e:
        logger.info(f"File: {old_filename} not renamed:{str(e)}")
        return False
