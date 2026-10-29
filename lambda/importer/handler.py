import hashlib
import json
import os
from urllib.parse import unquote_plus

import boto3
import psycopg2
from psycopg2.errors import ExclusionViolation, UniqueViolation
from psycopg2.extras import execute_values

from report_parser import ReportError, parse_report

BUCKET = os.environ["UPLOAD_BUCKET"]
MAX_BYTES = 5 * 1024 * 1024

s3 = boto3.client("s3", region_name=os.environ.get("AWS_REGION", "af-south-1"))

SAME_FILE_SQL = "SELECT id FROM pos_imports WHERE file_sha256 = %s"

OVERLAP_SQL = """
SELECT id, period_start, period_end FROM pos_imports
WHERE daterange(period_start, period_end, '[]') && daterange(%s, %s, '[]')
LIMIT 1
"""

INSERT_IMPORT_SQL = """
INSERT INTO pos_imports
    (s3_key, file_sha256, period_start, period_end, drn_first, drn_last,
     item_count, grand_qty, grand_sales)
VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
RETURNING id
"""

INSERT_ITEMS_SQL = """
INSERT INTO pos_sales
    (import_id, item_no, item_name, department_no, department, qty, total_sales)
VALUES %s
"""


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
    # Counts and dates only. Item names and sales figures never go in the logs.
    print(json.dumps(entry, default=str))
    return entry


def store(conn, key, raw, report):
    sha = hashlib.sha256(raw).hexdigest()
    with conn.cursor() as cur:
        cur.execute(SAME_FILE_SQL, (sha,))
        same = cur.fetchone()
        if same:
            return {"outcome": "already_imported", "import_id": same[0]}

        cur.execute(OVERLAP_SQL, (report["period_start"], report["period_end"]))
        clash = cur.fetchone()
        if clash:
            return {"outcome": "refused_overlap", "import_id": clash[0],
                    "existing_period": f"{clash[1]} to {clash[2]}"}

        try:
            cur.execute(INSERT_IMPORT_SQL, (
                key, sha, report["period_start"], report["period_end"],
                report["drn_first"], report["drn_last"], len(report["items"]),
                report["grand_qty"], report["grand_sales"],
            ))
            import_id = cur.fetchone()[0]
            execute_values(cur, INSERT_ITEMS_SQL, [
                (import_id, i["item_no"], i["name"], i["department_no"],
                 i["department"], i["qty"], i["total_sales"])
                for i in report["items"]
            ])
        except (UniqueViolation, ExclusionViolation):
            conn.rollback()
            return {"outcome": "refused_conflict"}
    conn.commit()
    return {"outcome": "imported", "import_id": import_id, "items": len(report["items"]),
            "period": f"{report['period_start']} to {report['period_end']}"}


def process(bucket, key):
    if bucket != BUCKET or not key.startswith("incoming/") or not key.lower().endswith(".csv"):
        return log({"outcome": "ignored", "key": key})

    obj = s3.get_object(Bucket=bucket, Key=key)
    if obj["ContentLength"] > MAX_BYTES:
        return log({"outcome": "refused_too_large", "key": key, "bytes": obj["ContentLength"]})
    raw = obj["Body"].read()

    # Check the file before touching the database. A bad file is logged and
    # dropped: retrying it would only fail the same way.
    try:
        report = parse_report(raw)
    except ReportError as err:
        return log({"outcome": "refused_report", "key": key, "reason": str(err)})

    conn = connect()
    try:
        result = store(conn, key, raw, report)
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
