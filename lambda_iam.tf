data "aws_caller_identity" "current" {}

locals {
  proxy_resource_id = reverse(split(":", aws_db_proxy.main.arn))[0]
}

resource "aws_iam_role" "lambda_exec" {
  name = "dukkah-lambda-role"

  # Terraform's "jsonencode" function converts a
  # Terraform expression result to valid JSON syntax.
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Action = "sts:AssumeRole"
        Effect = "Allow"
        Sid    = ""
        Principal = {
          Service = "lambda.amazonaws.com"
        }
      },
    ]
  })

  tags = {
    Name = "dukkah-lambda-role"
  }
}

# Permission 1: write logs to CloudWatch.
resource "aws_iam_role_policy_attachment" "lambda_basic" {
  role       = aws_iam_role.lambda_exec.name
  policy_arn = "arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole"
}

# Permission 2: manage the network connections Lambda needs inside the VPC.
resource "aws_iam_role_policy_attachment" "lambda_vpc_access" {
  role       = aws_iam_role.lambda_exec.name
  policy_arn = "arn:aws:iam::aws:policy/service-role/AWSLambdaVPCAccessExecutionRole"
}

# Permission 3: log in to the RDS Proxy with an IAM token, as ONE database user.
resource "aws_iam_role_policy" "lambda_proxy_connect" {
  name = "dukkah-lambda-proxy-connect"
  role = aws_iam_role.lambda_exec.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect   = "Allow"
      Action   = "rds-db:connect"
      Resource = "arn:aws:rds-db:${var.aws_region}:${data.aws_caller_identity.current.account_id}:dbuser:${local.proxy_resource_id}/${var.db_username}"
    }]
  })
}

