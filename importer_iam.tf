# Phase 8 — Weekly pipeline: the identity of the importer function

# The function's name is needed in two places (the function and the log
# permission below), so it is written once, here.
locals {
  importer_function_name = "dukkah-importer"
}

# The role this function assumes. Trust policy: only the Lambda service may wear it.
resource "aws_iam_role" "importer" {
  name = "dukkah-importer-role"

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Action = "sts:AssumeRole"
      Effect = "Allow"
      Principal = {
        Service = "lambda.amazonaws.com"
      }
    }]
  })
}

# Everything this function may do, and nothing else. It cannot write to S3.
resource "aws_iam_role_policy" "importer" {
  name = "dukkah-importer-permissions"
  role = aws_iam_role.importer.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        # Write to its own log group only, not to every log group in the account.
        Sid      = "WriteOwnLogs"
        Effect   = "Allow"
        Action   = ["logs:CreateLogStream", "logs:PutLogEvents"]
        Resource = "arn:aws:logs:${var.aws_region}:${data.aws_caller_identity.current.account_id}:log-group:/aws/lambda/${local.importer_function_name}:*"
      },
      {
        # Lambda needs these to place the function inside the VPC. AWS's own
        # managed policy grants them on "*", because they cannot be narrowed.
        Sid    = "ManageItsNetworkConnections"
        Effect = "Allow"
        Action = [
          "ec2:CreateNetworkInterface",
          "ec2:DescribeNetworkInterfaces",
          "ec2:DescribeSubnets",
          "ec2:DeleteNetworkInterface",
          "ec2:AssignPrivateIpAddresses",
          "ec2:UnassignPrivateIpAddresses"
        ]
        Resource = "*"
      },
      {
        # Read files from the incoming/ folder of the upload bucket, and nowhere else.
        Sid      = "ReadIncomingFiles"
        Effect   = "Allow"
        Action   = "s3:GetObject"
        Resource = "${aws_s3_bucket.sales_uploads.arn}/incoming/*"
      },
      {
        # Decrypt what it reads, with the sales key only, and only when the
        # request comes through S3.
        Sid      = "DecryptThroughS3"
        Effect   = "Allow"
        Action   = "kms:Decrypt"
        Resource = aws_kms_key.sales_data.arn
        Condition = {
          StringEquals = {
            "kms:ViaService" = "s3.${var.aws_region}.amazonaws.com"
          }
        }
      },
      {
        # Log in to the database through the proxy, the same way the other functions do.
        Sid      = "LogInToTheDatabase"
        Effect   = "Allow"
        Action   = "rds-db:connect"
        Resource = "arn:aws:rds-db:${var.aws_region}:${data.aws_caller_identity.current.account_id}:dbuser:${local.proxy_resource_id}/${var.db_username}"
      }
    ]
  })
}
