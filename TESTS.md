# Tests

What each test proves and what it does not. Steps marked (cost) need the stack applied, which bills by the hour. Destroy afterwards. The database starts empty after every apply, so the migration runs every time.

## Phase 4: smoke test, invoked directly

1. (cost) Proxy target is healthy. Expected: `State: AVAILABLE`.

   ```bash
   aws rds describe-db-proxy-targets \
       --db-proxy-name dukkah-db-proxy \
       --region af-south-1 \
       --query "Targets[].TargetHealth"
   ```

2. (cost) Invoke the function, then read the result. Expected: `{"statusCode": 200, "body": "{\"select_1\": 1}"}`.

   ```bash
   aws lambda invoke \
       --function-name dukkah-smoke-test \
       --region af-south-1 \
       /tmp/smoke.json
   cat /tmp/smoke.json
   ```

Proves: the network path, the firewall chain, the IAM login to the proxy, the proxy reading its secret with no NAT, the psycopg2 layer, and TLS.
Does not prove: behaviour under load, failover, real tables, or a least-privilege database user.

## Phase 5: through the front door

1. (cost) No token. Expected: `401` and `{"message":"Unauthorized"}`.

   ```bash
   curl -i "$(terraform output -raw api_url)/smoke"
   ```

2. (cost) With a token. Create a test user, sign in, then call the route. Expected: `200` and `{"select_1": 1}`. The steps are in Phase 7 below.

Proves: the authorizer turns strangers away before Lambda runs, and Cognito, API Gateway, Lambda, the proxy, and the database work together.
Does not prove: roles or groups, MFA, throttling behaviour, CORS, or any real route.

## Phase 7: real route and tables

1. (cost) Proxy target is healthy: the same check as Phase 4. Expected: `State: AVAILABLE`.

2. (cost) Create the tables. Expected: `StatusCode: 200`, no `FunctionError`, and `{"table": "ingredients", "rows": 0, "tables": ["ingredients", "pos_imports", "pos_sales"]}`. (The `tables` list was added in Phase 8. Before that, the answer had only the first two keys.)

   ```bash
   aws lambda invoke \
       --function-name dukkah-migrate \
       --region af-south-1 \
       /tmp/migrate.json
   cat /tmp/migrate.json
   ```

3. (cost) Insert three made-up sample rows. Expected: `"rows": 3` in the same answer. Running it again still gives 3.

   ```bash
   aws lambda invoke \
       --function-name dukkah-migrate \
       --region af-south-1 \
       --cli-binary-format raw-in-base64-out \
       --payload '{"seed": true}' \
       /tmp/seed.json
   cat /tmp/seed.json
   ```

4. (cost) Call the new route with no token. Expected: `401` and `{"message":"Unauthorized"}`.

   ```bash
   curl -i "$(terraform output -raw api_url)/ingredients"
   ```

5. (cost) Create a test user and sign in. Type the password with `read -rs` and never paste it. Expected: a token length of about 1000.

   ```bash
   POOL=$(terraform output -raw user_pool_id)
   CLIENT=$(terraform output -raw app_client_id)
   EMAIL="test-user@example.com"
   read -rs "PW?Test password: "

   # Create the user. The pool allows admin-created users only.
   U=$(aws cognito-idp admin-create-user \
       --user-pool-id "$POOL" \
       --username "$EMAIL" \
       --user-attributes Name=email,Value="$EMAIL" Name=email_verified,Value=true \
       --message-action SUPPRESS \
       --region af-south-1 \
       --query "User.Username" \
       --output text)

   # Set a permanent password
   aws cognito-idp admin-set-user-password \
       --user-pool-id "$POOL" \
       --username "$U" \
       --password "$PW" \
       --permanent \
       --region af-south-1

   # Sign in and keep only the ID token
   TOKEN=$(aws cognito-idp admin-initiate-auth \
       --user-pool-id "$POOL" \
       --client-id "$CLIENT" \
       --auth-flow ADMIN_USER_PASSWORD_AUTH \
       --auth-parameters USERNAME="$U",PASSWORD="$PW" \
       --region af-south-1 \
       --query "AuthenticationResult.IdToken" \
       --output text)

   # Print the length, never the token itself
   echo ${#TOKEN}
   ```

6. (cost) Call the route with the token. Expected: `200`, `content-type: application/json`, and three `SAMPLE` rows sorted by name, with costs as text such as `"0.0800"`.

   ```bash
   curl -i \
       -H "Authorization: Bearer $TOKEN" \
       "$(terraform output -raw api_url)/ingredients"
   ```

Proves: a signed-in caller gets real rows from a real table through the whole chain (token check, invoke permission, Lambda, proxy IAM login, database). The migration is safe to run twice. A missing token is rejected before any code runs.
Does not prove: behaviour with a full-size table, pagination beyond 1000 rows, a least-privilege database user, throttling under load, or any write route.

## Phase 8: weekly upload and import

Use fake data only. Never put a real POS report through a test stack.

Before the session (no AWS needed):

1. Make the fake report. Expected: `Wrote /tmp/fake_pos_report.csv (8413 bytes)`. macOS clears `/tmp` now and then, so check it exists before you start.

   ```bash
   PYTHONDONTWRITEBYTECODE=1 python3 tests/sample_report.py /tmp/fake_pos_report.csv
   ```

2. Run the 12 unit tests. Expected: `Ran 12 tests` and `OK`.

   ```bash
   PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -v
   ```

During the session:

1. (cost) Proxy target is healthy: the same check as Phase 4. Expected: `State: AVAILABLE`.

2. (cost) Create the tables: run the migration as in Phase 7, step 2. Expected: the `tables` list holds `ingredients`, `pos_imports`, and `pos_sales`.

3. (cost) Create a test user and sign in: the same commands as Phase 7, step 5. Expected: a token length of about 1000. The token lasts about an hour.

4. (cost) Ask for an upload link. Expected: `HTTP status: 200`, then a `key:` line starting with `incoming/` and ending in `.csv`, `method: PUT`, and `lifetime (s): 300`. The link itself is a secret for five minutes, so these commands never print it.

   ```bash
   # Ask for a link. The answer goes into a file, and only the status shows.
   curl -s -X POST \
       -H "Authorization: Bearer $TOKEN" \
       "$(terraform output -raw api_url)/uploads" \
       -o /tmp/upload_reply.json \
       -w "HTTP status: %{http_code}\n"

   # Keep the link in a variable, so it is never printed or pasted
   URL=$(python3 -c 'import json; print(json.load(open("/tmp/upload_reply.json"))["upload_url"])')

   # Print only safe facts about the answer
   python3 -c 'import json; r=json.load(open("/tmp/upload_reply.json")); print("key:", r["key"], "| method:", r["method"], "| lifetime (s):", r["expires_in_seconds"])'
   ```

5. (cost) Upload the fake report with a fresh link, right away, because the link lasts five minutes. Expected: `Upload HTTP status: 200`. An empty answer body is how S3 says "stored".

   ```bash
   # Get a fresh link, and keep the link and the file name in variables
   curl -s -X POST \
       -H "Authorization: Bearer $TOKEN" \
       "$(terraform output -raw api_url)/uploads" \
       -o /tmp/upload_reply.json
   URL=$(python3 -c 'import json; print(json.load(open("/tmp/upload_reply.json"))["upload_url"])')
   KEY=$(python3 -c 'import json; print(json.load(open("/tmp/upload_reply.json"))["key"])')

   # Upload the fake report to the link at once
   curl -s -T /tmp/fake_pos_report.csv "$URL" \
       -o /tmp/upload_result.txt \
       -w "Upload HTTP status: %{http_code}\n"
   echo "stored as: $KEY"
   ```

6. (cost) Confirm the file landed, encrypted with the sales key. Expected: one file of 8413 bytes in `incoming/`, and `aws:kms`.

   ```bash
   # The bucket name has random characters, so look it up
   BUCKET=$(aws s3api list-buckets \
       --query "Buckets[?starts_with(Name, 'dukkah-sales-uploads-')].Name | [0]" \
       --output text)

   aws s3 ls "s3://$BUCKET/incoming/"

   aws s3api head-object \
       --bucket "$BUCKET" \
       --key "$KEY" \
       --query "ServerSideEncryption" \
       --output text
   ```

7. (cost) Read the importer's log. The upload should have woken it by itself. Expected: a line with `"outcome": "imported"`, `"items": 16`, and `"period": "2026-01-05 to 2026-01-11"`. The log holds only file names, counts, and dates.

   ```bash
   aws logs tail /aws/lambda/dukkah-importer \
       --region af-south-1 \
       --since 15m
   ```

8. (cost) Upload the same file again, as in step 5. Expected: `"outcome": "already_imported"` with the same `import_id`, and nothing stored twice.

9. (cost) Break lab: two bad files. Expected in the log: `"outcome": "refused_report"` with the reason `The items do not add up to the grand total`, and `"outcome": "refused_overlap"` naming the week already imported. Both uploads themselves return 200, because S3 stores anything it is given. The importer is the judge.

```bash
# Make the two bad copies
PYTHONDONTWRITEBYTECODE=1 python3 - << 'PY'
import sys
sys.path.insert(0, "tests")
from sample_report import as_file_bytes, build_report

# Copy 1: the grand total is printed one too high
open("/tmp/fake_bad_total.csv", "wb").write(as_file_bytes(build_report(grand_qty_extra=1)))

# Copy 2: a good report moved to 8-14 Jan, which overlaps the week already imported
good = as_file_bytes()
moved = good.replace(b"05/01/202", b"08/01/202").replace(b"6 -> 11/01/2026", b"6 -> 14/01/2026")
open("/tmp/fake_overlap.csv", "wb").write(moved)
PY

# A helper that asks for a fresh link and uploads one file at once
upload() {
    curl -s -X POST \
        -H "Authorization: Bearer $TOKEN" \
        "$(terraform output -raw api_url)/uploads" \
        -o /tmp/upload_reply.json
    local url
    url=$(python3 -c 'import json; print(json.load(open("/tmp/upload_reply.json"))["upload_url"])')
    curl -s -T "$1" "$url" -o /dev/null -w "$1 -> upload HTTP status: %{http_code}\n"
}
upload /tmp/fake_bad_total.csv
upload /tmp/fake_overlap.csv

# Read only the importer's decision lines
sleep 15
aws logs tail /aws/lambda/dukkah-importer \
    --region af-south-1 \
    --since 5m \
    --filter-pattern outcome
```

Last full run, 1 Nov 2026: every step passed on the first attempt. The importer took about 1 second to run plus about half a second of cold start, and used 113 MB of its 256 MB. Deleting the database took about 10 and a half minutes.

Proves: the whole path from sign-in to stored rows works in AWS for a fake report: the signed link, the encrypted private bucket, the S3 trigger, the importer in the private subnets reading through the gateway endpoint, and the database login through the proxy. The minimal upload role is enough (no `kms:Decrypt`). The importer recognises a repeated file, and refuses an overlapping week and a report whose totals do not add up.
Does not prove: a real full-size report inside AWS, two uploads racing each other (tested only locally), retries when the database is down, alarms or a visible import history, replacing a week on purpose, a least-privilege database user, or any variance or PDF step.


## Phase 8b: weekly stock count import

A second function, `dukkah-count-importer`, wakes when a file named `counts/YYYY-MM-DD_inhouse_count.csv` lands in the upload bucket. The file has the header `item_name,qty_on_hand`. The importer refuses the whole file if anything is wrong, and it saves nothing in that case.

Before the session (free): the count parser, filename and log-hiding checks run on the laptop, 24 tests in all. The 7 database tests skip unless `TEST_DATABASE_URL` points at a local Postgres.

During the session:

1. (cost) Create the tables and plant the sample items: run the migration with `{"seed": true}`. Expected: `"rows": 3`, and the `tables` list holds `stock_movements` and `void_entries`.

2. (cost) Sign in as the test user: the same commands as Phase 7, step 5. Expected: a token length of about 1000.

3. (cost) Ask for a count link with a date: `POST /uploads?count_date=2026-12-02`. Expected: `HTTP status: 200`, `key: counts/2026-12-02_inhouse_count.csv`, `method: PUT`, `lifetime (s): 300`.

4. (cost) Upload a fake count with three SAMPLE items, then read the count importer's log. Expected: upload status `200`, then `"outcome": "imported"` with `"rows": 3`.

5. (cost) Upload the same date again. Expected: `"outcome": "refused_duplicate_date"`.

6. (cost) Upload a file with an item the database does not know. Expected: `"outcome": "refused_count_file"` and a problem line like `Line 3: item not found: '...'`. The item name is hidden on purpose.

7. (cost) Upload a file with the wrong header. Expected: `"outcome": "refused_count_file"` and the problem `The first line must be exactly: item_name,qty_on_hand`.

What the first run found: the first upload was accepted by S3, but the importer failed with AccessDenied. The IAM role already allowed `counts/*`, but the S3 gateway endpoint policy still allowed only `incoming/*`. The unit tests could not have caught this, because the block happens on the network path inside AWS. I widened the endpoint policy to both folders (commit 935bc1c), uploaded again, and the file was imported.

What this proves: the whole count path works end to end with fake data, and the logs hold an outcome, a date, a row count and a file name, but never an item name or a quantity.

What it does not prove: a real count file, a file near the 1 MB limit, or two uploads racing each other, all in AWS.

## When something goes wrong

| Symptom | Likely layer |
|---|---|
| Task timed out, or `timeout expired` | Network path, firewall chain, or the proxy not answering |
| An authentication error from the proxy | The IAM permission, the token, or a username mismatch |
| `No module named 'psycopg2'` | The layer, or its folder layout |
| `HandlerNotFound` | The `handler` setting does not match the file and function name |
| `401` with `invalid number of segments` | The token variable is empty, often a new terminal window |
| `500` with "Run the migration first" | The table does not exist yet |
| Upload status `000`, or `curl: Can't open ...` | The fake report is not on disk. macOS clears `/tmp`, so make it again. |
| Upload `SignatureDoesNotMatch` | A problem with how the link was signed or its address |
| Upload `Request has expired` | More than five minutes passed between getting the link and using it |
| `AccessDenied` on a file you are sure exists | The importer's role, the endpoint policy, or the sales key. **A file that does not exist also shows as AccessDenied**, because the roles cannot list the bucket. |
| No new line in the importer's log after an upload | The S3 trigger did not fire: check the notification, the invoke permission, and that the name starts with `incoming/` and ends in `.csv` |
| `"outcome": "refused_report"` | The parser refused the file. The reason is in the same line. |
| `"outcome": "refused_overlap"` | A week covering those days is already imported. Delete that import first to replace it. |
| `"outcome": "already_imported"` | This exact file was imported before |

To read a function's own log:

```bash
aws logs tail /aws/lambda/dukkah-ingredients \
    --region af-south-1 \
    --since 10m
```

## Cleanup

Run `terraform destroy`, then confirm all five print `[]`:

```bash
aws rds describe-db-instances \
    --region af-south-1 \
    --query "DBInstances[].DBInstanceIdentifier"

aws rds describe-db-proxies \
    --region af-south-1 \
    --query "DBProxies[].DBProxyName"

aws lambda list-functions \
    --region af-south-1 \
    --query "Functions[?starts_with(FunctionName, 'dukkah')].FunctionName"

aws s3api list-buckets \
    --query "Buckets[?starts_with(Name, 'dukkah-sales-uploads-')].Name"

aws cognito-idp list-user-pools \
    --max-results 10 \
    --region af-south-1 \
    --query "UserPools[].Name"
```

Two things are normal afterwards: the KMS keys wait seven days before they are really deleted, and the Terraform state bucket stays on purpose.

## Habits

- Read passwords with `read -rs`, and never paste a token or password anywhere.
- Print a variable's length with `echo ${#VAR}` to check it without showing it.
- Redact account numbers from plan output.
- Check the account plan before applying: `aws freetier get-account-plan-state`.
- A multi-line command needs a backslash as the very last character of each line.
- If pasted `#` comments cause `command not found: #`, run `setopt interactive_comments`.
- Test with fake files only, and never paste an upload link. It is a working secret for five minutes.
- Run Python checks with `PYTHONDONTWRITEBYTECODE=1`, so no `__pycache__` folder ends up inside a Lambda zip.
- Check the zip contents with `unzip -l build/<name>.zip` after a plan.
