import json
import os

import boto3
import psycopg2
from psycopg2.extras import RealDictCursor

LIST_SQL = """
SELECT id, name, category, super_category, gaap_unit, display_unit, sale_type,
       cost_per_unit, reorder_threshold, barcode, notes
FROM ingredients
ORDER BY name
LIMIT 1000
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


def respond(status, payload):
    return {
        "statusCode": status,
        "headers": {"Content-Type": "application/json"},
        "body": json.dumps(payload, default=str),
    }


def handler(event, context):
    conn = connect()
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(LIST_SQL)
            rows = cur.fetchall()
    except psycopg2.errors.UndefinedTable:
        return respond(
            500, {"error": "The ingredients table does not exist. Run the migration first."}
        )
    finally:
        conn.close()
    return respond(200, rows)
