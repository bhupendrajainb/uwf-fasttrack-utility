import boto3
import json
s3_client = boto3.client('s3')
s3_resource = boto3.resource('s3')


def write_to_s3(s3_bucket_name, body, key_put):
    s3_client.put_object(Bucket=s3_bucket_name, Body=body, Key=key_put)


def read_from_s3(s3_bucket_name, key_put):
    obj = s3_resource.Object(s3_bucket_name, key_put)
    data = json.load(obj.get()['Body'])
    return data


def delete_from_s3(s3_bucket_name, key_delete):
    s3_client.delete_object(Bucket=s3_bucket_name, Key=key_delete)
