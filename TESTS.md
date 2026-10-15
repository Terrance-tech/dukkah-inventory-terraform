# Tests

What each test proves and what it does not. Steps marked (cost) need the stack applied, which bills by the hour. Destroy afterwards.

## Phase 4: smoke test, invoked directly

1. (cost) Proxy target is healthy:
   `aws rds describe-db-proxy-targets --db-proxy-name dukkah-db-proxy --region af-south-1 --query "Targets[].TargetHealth"`
   Expected: `State: AVAILABLE`.
2. (cost) Invoke the function, then read the result:
   `aws lambda invoke --function-name dukkah-smoke-test --region af-south-1 /tmp/smoke.json`
   Expected: `{"statusCode": 200, "body": "{\"select_1\": 1}"}`.

Proves: the network path, the firewall chain, the IAM login to the proxy, the proxy reading its secret with no NAT, the psycopg2 layer, and TLS.
Does not prove: behaviour under load, failover, real tables, or a least-privilege database user.

## Phase 5: through the front door

1. (cost) No token: `curl -i "$(terraform output -raw api_url)/smoke"`
   Expected: `401` and `{"message":"Unauthorized"}`.
   Proves: the authorizer turns strangers away before Lambda runs.
2. (cost) With a token. Create a test user with `admin-create-user` and `admin-set-user-password --permanent`, sign in with `admin-initiate-auth`, then call the route with `-H "Authorization: Bearer $TOKEN"`.
   Expected: `200` and `{"select_1": 1}`.
   Proves: Cognito, API Gateway, Lambda, the proxy, and the database work together.

Does not prove: roles or groups, MFA, throttling behaviour, CORS, or any real route.

## Cleanup

`terraform destroy`, then confirm both of these print `[]`:
`aws rds describe-db-instances --region af-south-1 --query "DBInstances[].DBInstanceIdentifier"`
`aws rds describe-db-proxies --region af-south-1 --query "DBProxies[].DBProxyName"`

## Habits

- Read passwords with `read -rs`, and never paste a token or password anywhere.
- Redact account numbers from plan output.
- Check the account plan before applying: `aws freetier get-account-plan-state`.
