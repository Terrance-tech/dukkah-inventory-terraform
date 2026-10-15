# Dukkah Inventory on AWS

I'm moving a restaurant inventory and stock-variance system, which I first built as a local Flask app, onto AWS. I built the cloud side with Terraform. It is single-tenant, private by default, and I tested it end to end.

> **Status:** I've built and tested Phases 1 to 6. Phase 7 (PDF reports on Fargate) is planned. No real restaurant data is in this repository.

## What I built

A signed-in user calls an HTTPS API. The API checks the user's token and limits the request rate, then runs a Lambda function inside a private network. The function reaches a Multi-AZ Postgres database through RDS Proxy using IAM, so my application code never holds the database password.

## Architecture

![Architecture diagram](docs/architecture.svg)

## What I tested

I proved the chain with two calls. A request with no token was rejected with a 401. A request with a valid token returned a 200 and a result from the database. [TESTS.md](TESTS.md) lists each check, and what it does and does not prove.

## Decisions I made

I keep a log of each design decision, why I made it, and when I will revisit it: [DECISIONS.md](DECISIONS.md).

## Build status

| Phase | What | Status |
| --- | --- | --- |
| 1 | Remote state in S3 with locking | Built |
| 2 | VPC, four private subnets, security groups | Built |
| 3 | RDS Multi-AZ, RDS Proxy, secret, KMS key | Built and tested |
| 4 | Lambda smoke test with a psycopg2 layer | Built and tested |
| 5 | Cognito and an API Gateway HTTP API with a JWT authorizer | Built and tested |
| 6 | Outputs | Built |
| 7 | PDF reports on an ephemeral Fargate task | Planned |

## How I built it

I built this to learn Terraform and AWS properly. I used Claude to explain concepts and review my code, and Kiro to cross-check designs. I ran and tested every change myself.

## Deploy

To run it yourself, you need an AWS account on the **Paid plan** (RDS Proxy is not available on the Free Plan), the AWS CLI signed in, Terraform 1.10 or later, and Python 3 with pip.

1. Create an S3 bucket for Terraform state, and set its name and region in the `backend` block of `provider.tf`. This repository does not create it.
2. Build the Lambda layer. The folder is git-ignored, so it must be built locally:

```bash
   mkdir -p lambda/layer
   pip3 install --platform manylinux2014_x86_64 --target lambda/layer/python \
     --implementation cp --python-version 3.12 --only-binary=:all: --no-compile psycopg2-binary
```

3. Review the plan, then apply. If Terraform asks for a variable, see `variables.tf`.

```bash
   terraform init
   terraform plan
   terraform apply
```

4. Run the checks in [TESTS.md](TESTS.md).
5. Destroy when you are done, because the database and the proxy bill by the hour:

```bash
   terraform destroy
```

## Cost

I kept costs low by applying, testing, and destroying each time. Two full test sessions used about **$0.58** of AWS credits in total, measured by the drop in my credit balance. That figure can lag behind real usage. Left running, the stack would cost much more, mostly the database and the proxy.

## What I haven't done yet

- I haven't added a script to create the Terraform state bucket, so you create your own (see Deploy).
- I only have a smoke-test route. I haven't built real routes or the database tables yet.
- The function logs in to the database as the master user. I plan to add a limited application user.
- These are practice settings I will change before real data: MFA is optional, the final snapshot is skipped, the secret deletes immediately, and the app client allows an admin password sign-in flow.
- I deferred WAF, because it cannot attach to an API Gateway HTTP API. I haven't built CORS or a UI.

## Stack

Terraform 1.10 or later, AWS provider 5.x, Python 3.12, region `af-south-1`.
