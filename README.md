# Dukkah Inventory on AWS

I'm moving a restaurant inventory and stock-variance system, which I first built as a local Flask app, onto AWS. I built the cloud side with Terraform. It is single-tenant, private by default, and I tested it end to end.

> **Status:** I have built and tested Phases 1 to 7, and two parts of Phase 8: the weekly sales report import and the weekly stock count import. The variance analysis and PDF reports on Fargate are planned. No real restaurant data is in this repository, and I test with fake files only.

## What I built

A signed-in user calls an HTTPS API. The API checks the user's token and limits the request rate, then runs a Lambda function inside a private network. The function reaches a Multi-AZ Postgres database through RDS Proxy using IAM, so my application code never holds the database password.

The API has three routes: a smoke test, `GET /ingredients`, which lists ingredients from a real table, and `POST /uploads`. That last one gives a signed-in user a five-minute link for uploading a weekly sales report straight to a private S3 bucket, encrypted with its own KMS key. A new file wakes an importer function inside the private network. It reads the report, which arrives in an awkward fixed-width layout, and refuses it unless every department adds up to its own totals line. Then it stores the rows in one transaction, and the database itself guarantees that no day is counted twice.

A separate migration function creates the tables, because the database is private and my laptop cannot reach it.

## Architecture

![Architecture diagram](docs/architecture.svg)

The diagram shows Phases 1 to 7. Phase 8 adds the S3 bucket and its key, the upload function, the importer, and a private path from the app subnets to S3. I'm still adding that to the picture.

## What I tested

I proved the chain with two calls. A request with no token was rejected with a 401. A request with a valid token returned a 200 and three made-up ingredient rows from the database.

For Phase 8, I uploaded a **fake** POS report through a signed link. An S3 event woke the importer by itself, and it stored 16 items. Uploading the same file again was recognised and skipped. A report with a wrong total and a report overlapping an imported week were both refused. The report parser also has 12 unit tests that run on my laptop. [TESTS.md](TESTS.md) lists each check, and what it does and does not prove.

For the weekly stock count, I uploaded fake count files with three SAMPLE items. A valid file was imported. The same date a second time was refused. A file with an item the database does not know and a file with a wrong header were both refused, and nothing was saved. The first run found a real bug: the private path to S3 allowed only the sales folder, so the count importer was denied until I widened the endpoint policy. Tests on my laptop could not have caught that. The count importer also has 24 unit tests on my laptop.

## Decisions I made

I keep a log of each design decision (34 so far), why I made it, and when I will revisit it: [DECISIONS.md](DECISIONS.md).

## Build status

| Phase | What | Status |
| --- | --- | --- |
| 1 | Remote state in S3 with locking | Built |
| 2 | VPC, four private subnets, security groups | Built |
| 3 | RDS Multi-AZ, RDS Proxy, secret, KMS key | Built and tested |
| 4 | Lambda smoke test with a psycopg2 layer | Built and tested |
| 5 | Cognito and an API Gateway HTTP API with a JWT authorizer | Built and tested |
| 6 | Outputs | Built |
| 7 | Migration function, ingredients table, and GET /ingredients | Built and tested |
| 8a | Weekly report upload and import: signed link, private encrypted bucket, importer | Built and tested |
| 8b | Stock count import, variance analysis and PDF reports on Fargate | In progress: count import built and tested |

## How I built it

I built this to learn Terraform and AWS properly. I used Claude to explain concepts and to draft and review code, and Kiro to cross-check designs. I ran, tested, and documented every change myself.

The original stock-variance app comes from my own stock-control experience: I designed what it does and directed Claude Code to build it, so I did not hand-write its Python. I plan to rebuild it by hand later, to learn the language.

## Deploy

To run it yourself, you need an AWS account on the **Paid plan** (RDS Proxy is not available on the Free Plan), the AWS CLI signed in, Terraform 1.10 or later, and Python 3 with pip.

1. Create an S3 bucket for Terraform state, and set its name and region in the `backend` block of `provider.tf`. This repository does not create it.
2. Build the Lambda layer. The folder is git-ignored, so it must be built locally:

   ```bash
   mkdir -p lambda/layer
   pip3 install \
       --platform manylinux2014_x86_64 \
       --target lambda/layer/python \
       --implementation cp \
       --python-version 3.12 \
       --only-binary=:all: \
       --no-compile \
       psycopg2-binary
   ```

3. Review the plan, then apply. If Terraform asks for a variable, see `variables.tf`.

   ```bash
   terraform init
   terraform plan
   terraform apply
   ```

4. The database starts empty after every apply. Run the migration function to create the tables, then follow the checks in [TESTS.md](TESTS.md).
5. Destroy when you are done, because the database and the proxy bill by the hour. Deleting the database takes about ten minutes:

   ```bash
   terraform destroy
   ```

## Cost

I kept costs low by applying, testing, and destroying each time. Four test sessions used about **$7.33** of AWS credits in total. The longest, the Phase 8 session, ran about 47 hours and used about **$3.77**, which is roughly 8 cents an hour with the stack running. I measured this by the drop in my credit balance, which can lag behind real usage and includes small background charges. At that rate, leaving it running for a month would cost about $60. That is my estimate, not an AWS quote.

## What I haven't done yet

- I haven't added a script to create the Terraform state bucket, so you create your own (see Deploy).
- I have three tables: `ingredients`, plus `pos_imports` and `pos_sales` for the weekly reports. The other eleven tables from my app are not migrated yet.
- I haven't built the variance analysis or the PDF report yet. That is Phase 8b.
- The importer is proven on a fake report only. I haven't run a real report through the AWS stack, and I haven't tested two uploads racing each other inside AWS. The database rule that stops that is tested locally.
- There is no way yet to replace a week on purpose, and no list of past imports. A refused or failed file shows up only in the importer's log.
- The migration function only creates tables. It cannot change them, so I will move to versioned migrations the first time a table needs changing.
- The functions log in to the database as the master user. I plan to add a limited application user.
- These are practice settings I will change before real data: MFA is optional, the final snapshot is skipped, the secret deletes immediately, the upload bucket deletes together with its files, and the app client allows an admin password sign-in flow.
- I deferred WAF, because it cannot attach to an API Gateway HTTP API. I haven't built CORS or a UI.
- I haven't added alarms, so a slow or failing function would only show up in the logs.

## Stack

Terraform 1.10 or later, AWS provider 5.x, Python 3.12, region `af-south-1`.
