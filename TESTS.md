# Tests

What each test proves and what it does not. Steps marked (cost) need the stack applied, which bills by the hour. Destroy afterwards. The database starts empty after every apply, so the Phase 7 migration runs every time.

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

2. (cost) Create the table. Expected: `StatusCode: 200`, no `FunctionError`, and `{"table": "ingredients", "rows": 0}`.

```bash
   aws lambda invoke \
       --function-name dukkah-migrate \
       --region af-south-1 \
       /tmp/migrate.json
   cat /tmp/migrate.json
```

3. (cost) Insert three made-up sample rows. Expected: `{"table": "ingredients", "rows": 3}`. Running it again still gives 3.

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

## When something goes wrong

| Symptom | Likely layer |
|---|---|
| Task timed out, or `timeout expired` | Network path, firewall chain, or the proxy not answering |
| An authentication error from the proxy | The IAM permission, the token, or a username mismatch |
| `No module named 'psycopg2'` | The layer, or its folder layout |
| `HandlerNotFound` | The `handler` setting does not match the file and function name |
| `401` with `invalid number of segments` | The token variable is empty, often a new terminal window |
| `500` with "Run the migration first" | The table does not exist yet |

To read a function's own log:

```bash
aws logs tail /aws/lambda/dukkah-ingredients \
    --region af-south-1 \
    --since 10m
```

## Cleanup

Run `terraform destroy`, then confirm all three print `[]`:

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
```

## Habits

- Read passwords with `read -rs`, and never paste a token or password anywhere.
- Print a variable's length with `echo ${#VAR}` to check it without showing it.
- Redact account numbers from plan output.
- Check the account plan before applying: `aws freetier get-account-plan-state`.
- A multi-line command needs a backslash as the very last character of each line.
- If pasted `#` comments cause `command not found: #`, run `setopt interactive_comments`.
