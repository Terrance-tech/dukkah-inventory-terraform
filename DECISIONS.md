# Decisions

One line per decision. Newest at the bottom.

| # | Decision | Why | Revisit when |
|---|---|---|---|
| 1 | Single-tenant first | Keeps the build understandable; multi-tenancy is its own later phase | If the system is commercialized |
| 2 | Lambda for the API; Fargate only for PDF reports | Headless Chrome does not fit Lambda's limits | Phase 7 |
| 3 | Four private subnets, no public subnets, no NAT | Nothing needs the internet; cheaper and more secure | If something must reach the internet |
| 4 | RDS Proxy; the proxy reads the secret, Lambda logs in with IAM | Lambda never handles the database password | Hardening: add a limited database user |
| 5 | Own KMS key for the secret | A lookup of the default key failed in a region with no secrets yet | - |
| 6 | Practice settings: skip_final_snapshot = true, recovery_window_in_days = 0 | Lets us destroy and rebuild freely | Before real data lives here |
| 7 | depends_on only for a hidden dependency with a documented failure | Used on the function (VPC permission), not on the proxy | - |
| 8 | Account upgraded from Free Plan to Paid | RDS Proxy is blocked on the Free Plan | - |

## Open questions

- How are the database tables created? A migration function is the leading option.

## Added in Phase 5

| # | Decision | Why | Revisit when |
|---|---|---|---|
| 9 | Cognito: admin-created users, email sign-in, MFA optional while building | Only invited staff can log in | Before real data: MFA required |
| 10 | WAF on the API deferred | WAF cannot attach to an API Gateway HTTP API; JWT authorizer plus stage throttling instead | When CloudFront fronts the UI and API |
| 11 | CORS deferred | Not needed until a browser UI exists | When the UI is built |
| 12 | Practice setting: ALLOW_ADMIN_USER_PASSWORD_AUTH on the app client | Lets an admin fetch tokens from the terminal for testing | Before real use |
