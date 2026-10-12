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
