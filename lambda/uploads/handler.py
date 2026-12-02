import json
import os
import uuid
from datetime import datetime, timezone

import boto3
from botocore.config import Config

BUCKET = os.environ["UPLOAD_BUCKET"]
REGION = os.environ.get("AWS_REGION", "af-south-1")
LINK_LIFETIME_SECONDS = 300

# Name the region, sign with version 4, and ask for "virtual" addressing.
# Without that last setting the link points at the global address
# (bucket.s3.amazonaws.com) and not at the bucket's own regional address.
s3 = boto3.client(
    "s3",
    region_name=REGION,
    config=Config(signature_version="s3v4", s3={"addressing_style": "virtual"}),
)


def respond(status, payload):
    return {
        "statusCode": status,
        "headers": {"Content-Type": "application/json"},
        "body": json.dumps(payload),
    }


def handler(event, context):
    # We choose the file name. The caller cannot pick a path. A count link takes
    # only a date, and the name is built from the checked date, never from the
    # text that was sent.
    count_date = (event.get("queryStringParameters") or {}).get("count_date")
    if count_date:
        try:
            when = datetime.strptime(count_date, "%Y-%m-%d").date()
        except ValueError:
            return respond(400, {"error": "count_date must look like 2026-12-02"})
        # One day of slack, because Lambda keeps its clock in UTC.
        if when.toordinal() > datetime.now(timezone.utc).date().toordinal() + 1:
            return respond(400, {"error": "count_date is in the future"})
        key = f"counts/{when.isoformat()}_inhouse_count.csv"
    else:
        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        key = f"incoming/{stamp}-{uuid.uuid4().hex[:8]}.csv"

    # Signing is a local calculation, so no network call is made here.
    url = s3.generate_presigned_url(
        ClientMethod="put_object",
        Params={"Bucket": BUCKET, "Key": key},
        ExpiresIn=LINK_LIFETIME_SECONDS,
    )

    # Audit trail: who asked, and for which file. The link itself is never logged.
    claims = (
        event.get("requestContext", {})
        .get("authorizer", {})
        .get("jwt", {})
        .get("claims", {})
    )
    print(json.dumps({"event": "upload_link_issued", "key": key, "user": claims.get("sub", "unknown")}))

    return respond(
        200,
        {
            "upload_url": url,
            "method": "PUT",
            "key": key,
            "expires_in_seconds": LINK_LIFETIME_SECONDS,
        },
    )
