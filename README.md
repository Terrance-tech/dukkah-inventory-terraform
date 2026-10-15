# Dukkah Inventory on AWS

A Terraform build that moves a restaurant's inventory and stock-variance system from a local Flask app to AWS. It is single-tenant, private by default, and tested end to end.

> **Status:** Phases 1 to 6 are built and tested. Phase 7 (PDF reports on Fargate) is planned. No real restaurant data is in this repository.

## What it does today

A signed-in user calls an HTTPS API. The API checks the user's token, throttles requests, and runs a Lambda function inside a private network. The function reaches a Multi-AZ Postgres database through RDS Proxy using IAM, so the application never holds the database password.

## Architecture

```mermaid
flowchart TD
    user["User or terminal"]
    cognito["Cognito user pool<br/>sign-in and tokens"]
    api["API Gateway HTTP API<br/>JWT check, throttling"]

    subgraph vpc["VPC, private subnets only"]
        lambda["Lambda smoke test<br/>with psycopg2 layer"]
        proxy["RDS Proxy<br/>IAM login"]
        rds[("RDS Postgres<br/>Multi-AZ")]
    end

    secret["Secrets Manager<br/>KMS-encrypted"]
    logs["CloudWatch log group"]

    user -->|"sign in"| cognito
    user -->|"call with token"| api
    api -.->|"checks tokens"| cognito
    api --> lambda
    lambda --> proxy
    proxy --> rds
    proxy -.->|"reads"| secret
    lambda --> logs
```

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

## Documentation

- [DECISIONS.md](DECISIONS.md): each design decision, why, and when to revisit it.
- [TESTS.md](TESTS.md): how each part was proved to work, and what the tests do not prove.

## Stack

Terraform 1.10 or later, AWS provider 5.x, Python 3.12, region `af-south-1`.
