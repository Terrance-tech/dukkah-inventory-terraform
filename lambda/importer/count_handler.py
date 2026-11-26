import json
import os
from datetime import date, timedelta
from urllib.parse import unquote_plus

import boto3
import psycopg2

from count_parser import CountFileError, count_date_from_filename, hide_values, parse_count
from count_store import load_ingredient_ids, save_count

BUCKET = os.environ["UPLOAD_BUCKET"]
MAX_BYTES = 1_000_000  # a weekly count is a few kilobytes
s3 = boto3.client("s3")


def connect():
    host = os.environ["PROXY_ENDPOINT"]
    user = os.environ["DB_USER"]
    token = boto3.client("rds").generate_db_auth_token(
        DBHostname=host, Port=5432, DBUsername=user, Region=os.environ["AWS_REGION"]
    )
    return psycopg2.connect(
        host=host,
        port=5432,
        dbname=os.environ["DB_NAME"],
        user=user,
        password=token,
        sslmode="require",
        connect_timeout=5,
    )


def log(entry):
    # Counts and dates only. Item names and quantities never go in the logs.
    print(json.dumps(entry, default=str))
    return entry


def refused(key, problems):
    return log({"outcome": "refused_count_file", "key": key, "problems": hide_values(problems)})


def process(bucket, key):
    if bucket != BUCKET or not key.startswith("counts/") or not key.lower().endswith(".csv"):
        return log({"outcome": "ignored", "key": key})

    obj = s3.get_object(Bucket=bucket, Key=key)
    if obj["ContentLength"] > MAX_BYTES:
        return log({"outcome": "refused_too_large", "key": key, "bytes": obj["ContentLength"]})
    raw = obj["Body"].read()

    # Check the name and the text before touching the database. A bad file is
    # logged and dropped: retrying it would only fail the same way.
    try:
        # One day of slack, because Lambda keeps its clock in UTC.
        when = count_date_from_filename(key, today=date.today() + timedelta(days=1))
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        return refused(key, ["The file is not plain text (UTF-8)"])
    except CountFileError as err:
        return refused(key, err.problems)

    conn = connect()
    try:
        counts = parse_count(text, set(load_ingredient_ids(conn)))
        result = save_count(conn, when, counts)
    except CountFileError as err:
        return refused(key, err.problems)
    finally:
        conn.close()
    return log({**result, "key": key})


def handler(event, context):
    results = []
    for record in event.get("Records", []):
        bucket = record["s3"]["bucket"]["name"]
        key = unquote_plus(record["s3"]["object"]["key"])
        results.append(process(bucket, key))
    return results
