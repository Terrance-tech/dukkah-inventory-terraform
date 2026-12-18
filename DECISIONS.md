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

## Added before Phase 7

| # | Decision | Why | Revisit when |
|---|---|---|---|
| 13 | Re-architect as a serverless API instead of lifting and shifting the Flask app | Options considered: EC2, Elastic Beanstalk, ECS Fargate with a load balancer, ECS Express Mode, Lambda with API Gateway, the whole app in one Lambda, and EKS. App Runner is closed to new customers. I chose the serverless API to show IAM, private networking, and token-based access. Containers come in Phase 8 | If running cost or hosting the UI makes containers simpler |
| 14 | Build the real route and tables (Phase 7) before the PDF task (Phase 8) | The PDF job needs real tables to report on | - |

## Added in Phase 7

| # | Decision | Why | Revisit when |
|---|---|---|---|
| 15 | The real route starts with one table: ingredients. Costs use exact NUMERIC(12,4), and the table is created with plain SQL | Exact decimals for money, small and clear SQL, and a thin slice that works end to end | A table needs changing (move to versioned migrations), or when recipe lines are added |
| 16 | The migration runs through the RDS Proxy, from a function inside the VPC. Options considered: direct to the database with a password from Secrets Manager, direct with IAM login, and a bastion host with Session Manager | Simplest path: no new firewall rule, no secret permission, no extra VPC endpoint. It is also the same path the API uses. | Migrations get heavier or session-based, or when human access is built (H2: Session Manager) |
| 17 | The migration and ingredients functions reuse the existing Lambda role | They need the same permissions today: logs, VPC access, and proxy login | A limited database user is added. Split the roles then, so migration and API differ. |
| 18 | Functions called through the API must finish within 30 seconds. Longer work goes async or to Fargate | An HTTP API cannot wait longer than 30 seconds, and AWS lists that limit as not increasable. Lambda itself can run up to 15 minutes. | The weekly POS upload, variance, and report pipeline is built in Phase 8 |
| 19 | The migration function has no API route. It is run directly with the AWS CLI, and later from the pipeline | Creating tables is an admin action, so it should not be reachable by every signed-in API user. It also runs once per deploy, not once per request. | The pipeline is built (November) and runs it as a step after apply |

## Added in Phase 8

| # | Decision | Why | Revisit when |
|---|---|---|---|
| 20 | The weekly POS files get their own KMS key, and its key policy hands control to IAM (option A). Options considered: S3's default encryption, and reusing the secrets key | Granular access, because each role gets a scoped grant on this key only. A full audit trail in CloudTrail. A contained blast radius, because a leak or mistake on this key cannot reach the database secret, and disabling the key locks every sales file at once. | A tighter key policy is wanted (name each role in it), or files need to outlive test sessions |
| 21 | The upload bucket is private, HTTPS-only, and encrypted with the sales key. S3 Bucket Keys are off, and force_destroy is on for practice | Public access is blocked and plain-HTTP requests are denied. Per AWS documentation, Bucket Keys make the audit log show the bucket and not each file, and at one file a week the cost saving is negligible. force_destroy lets test sessions destroy cleanly. | Real data is stored (turn force_destroy off, and consider versioning and lifecycle rules), or upload volume grows (turn Bucket Keys on) |
| 22 | The upload function has its own IAM role. Option considered: adding S3 and KMS permissions to the shared dukkah-lambda-role | The shared role holds the database login permission, which this function does not need, and the database functions do not need the bucket or the key. Each permission is scoped: its own log group only, PutObject on incoming/* only, and GenerateDataKey on the sales key through S3 only. This follows decision 20. | A limited database user is added (split the other roles too), or the upload test shows KMS needs kms:Decrypt as well |
| 23 | The upload function runs outside the VPC | It never touches the database, and signing a link is a local calculation with no network call, so no subnets, security group, or VPC endpoint are needed. Its role is minimal, and its only setting is the bucket name. | It needs to reach the database or another private resource, or a rule requires every function to run inside the VPC |
| 24 | The importer refuses a report that does not add up: item numbers must be unique, every department must match its own totals line, and all items must match the grand total. Nothing is stored otherwise. Options considered: store it with a warning, or store it and flag the difference | Wrong numbers are worse than no numbers. A layout change or a damaged file shows up as totals that do not add up, so it is caught before it reaches the variance. | The POS changes its report format, or a real rounding difference appears. Add a tolerance deliberately then. |
| 25 | No two imports may cover the same day. The database enforces it with an exclusion constraint, and the importer checks first for clear messages. Options considered: refuse only the same file, or refuse only the same exact period | The same week twice, or a shifted range such as 16 to 22 Oct, would count days twice and make the variance wrong without any warning. Replacing a week is a deliberate act: delete the old import first. | An admin step to replace a week is built, or partial-week uploads become normal |
| 26 | The importer runs in the app subnets and reaches S3 through a free gateway endpoint on an app-only route table. The endpoint policy allows reading incoming/ of our bucket only. Options considered: the endpoint on the default route table (the database subnets would get the route too), an S3 interface endpoint, a NAT gateway (both bill by the hour) | The database subnets stay sealed, and even a compromised function in the VPC can reach one folder of one bucket | The Fargate task in 8.6 needs S3 for image layers (widen the policy deliberately), or another bucket is needed |
| 27 | The importer has its own IAM role: read incoming/, decrypt through S3 only, log in to the database, write its own logs, and manage its network connections. It cannot write to S3. The permissions are written out, with logs scoped to its own group, and not taken from AWS managed policies | The role matches the job. The managed VPC policy would also grant log writing across every log group in the account. | A limited database user is added, or the two IP-assignment network actions are confirmed unnecessary and removed |
| 28 | An upload starts the import through an S3 event (a chain of triggers). A bad file is logged and dropped, a transient failure is raised so Lambda retries, and files over 5 MB are refused. Logs hold counts and dates only. Options considered: Step Functions, or one Fargate job | Simplest and cheapest at this file size, and it keeps Lambda for logic and Fargate for the PDF only. The upload link cannot cap file size, so the importer does. Retries are safe because an import is all-or-nothing. | Retries and a visible run history are wanted (Step Functions), or files grow past 5 MB |

## Added in Phase 8b

| # | Decision | Why | Revisit when |
|---|---|---|---|
| 29 | The weekly stock count is a CSV named counts/YYYY-MM-DD_inhouse_count.csv with the header exactly item_name,qty_on_hand. The date comes from the file name and must be a real date, not in the future. Any problem rejects the whole file and nothing is saved. Options considered: save the good rows and skip the bad ones | A half-saved count gives a wrong variance with no warning, and one clear refusal is easier to fix than a partial import. Counts are done early Wednesday, so a re-upload costs little. | Counts become more than weekly, or partial counts (one bar only) are needed |
| 30 | The count importer is its own function with its own role, which can read counts/ only. Options considered: teach the sales importer to read both folders | Each function has one job and one folder. The sales importer cannot read counts, and the count importer cannot read sales. This follows decision 27. | A limited database user is added (split the database permissions too) |
| 31 | One count per date. A second upload for the same date is refused as refused_duplicate_date. Replacing a count is a deliberate act: delete the old one first | Silently replacing a count would change past variance results without anyone noticing. This follows the same thinking as decision 25. | An admin step to replace a count is built |
| 32 | Count logs hold only the outcome, the date, the row count and the file name. Item names and quantities are hidden, so a problem shows as Line 3: item not found with the name masked. Files over 1 MB are refused | Logs are kept and readable by more people than the data. The count file has 3 columns of data and nothing needs more than 1 MB. | A real count file legitimately grows past 1 MB, or debugging needs more detail (add it deliberately, not by default) |
| 33 | The S3 endpoint policy allows reading incoming/ and counts/ of our one bucket. This replaces the folder list in decision 26. Found only by the AWS test: the IAM role allowed counts/ but the endpoint policy did not, so S3 answered AccessDenied | There are two locks on the S3 path, the function role and the endpoint policy, and both must allow the action and the folder. Unit tests on a laptop cannot see the endpoint lock. | Another folder or bucket is needed, or the Fargate task needs S3 (see decision 26) |
| 34 | Stock is a ledger of events (opening count, purchase, manual adjustment) and usage is calculated from it. A week runs from one count date up to, but not including, the next. All quantities use exact decimals, not floats | Nothing is overwritten, so any week can be checked again later. The boundary rule means no day is counted twice or missed. Exact decimals avoid rounding errors in stock and money. | Counts move to a different day, or a unit needs more precision than 4 decimal places |
