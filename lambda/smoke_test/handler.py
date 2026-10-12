import json
import os

import boto3
import psycopg2


def handler(event, context):
    host = os.environ["PROXY_ENDPOINT"]
    user = os.environ["DB_USER"]
    region = os.environ["AWS_REGION"]  # set automatically by Lambda

    # Sign a short-lived login token for the PROXY's address.
    # This is a local step: no network call, no password.
    token = boto3.client("rds").generate_db_auth_token(
        DBHostname=host, Port=5432, DBUsername=user, Region=region
    )

    conn = psycopg2.connect(
        host=host,
        port=5432,
        dbname=os.environ["DB_NAME"],
        user=user,
        password=token,       # the token takes the password's place
        sslmode="require",    # the proxy demands TLS
        connect_timeout=5,    # fail fast, so a blocked path shows as a clear timeout
    )
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT 1")
            result = cur.fetchone()[0]
    finally:
        conn.close()

    return {"statusCode": 200, "body": json.dumps({"select_1": result})}
