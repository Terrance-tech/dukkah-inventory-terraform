# Phase 8 — Weekly pipeline: the identity of the upload-link function

# The function's name is needed in three places (the function, its log group,
# and the log permission below), so it is written once, here.
locals {
  uploads_function_name = "dukkah-uploads"
}

# The role this function assumes. Trust policy: only the Lambda service may wear it.
resource "aws_iam_role" "uploads" {
  name = "dukkah-uploads-role"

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

# Everything this function may do, and nothing else.
resource "aws_iam_role_policy" "uploads" {
  name = "dukkah-uploads-permissions"
  role = aws_iam_role.uploads.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        # Write to its own log group only, not to every log group in the account.
        Sid      = "WriteOwnLogs"
        Effect   = "Allow"
        Action   = ["logs:CreateLogStream", "logs:PutLogEvents"]
        Resource = "arn:aws:logs:${var.aws_region}:${data.aws_caller_identity.current.account_id}:log-group:/aws/lambda/${local.uploads_function_name}:*"
      },
      {
        # Put files into the incoming/ folder of the upload bucket, and nowhere else.
        Sid    = "PutFilesIntoUploadFolders"
        Effect = "Allow"
        Action = "s3:PutObject"
        Resource = [
          "${aws_s3_bucket.sales_uploads.arn}/incoming/*",
          "${aws_s3_bucket.sales_uploads.arn}/counts/*",
        ]
      },
      {
        # Create the data keys that encrypt each file, with the sales key only,
        # and only when the request comes through S3.
        Sid      = "UseSalesKeyThroughS3"
        Effect   = "Allow"
        Action   = "kms:GenerateDataKey"
        Resource = aws_kms_key.sales_data.arn
        Condition = {
          StringEquals = {
            "kms:ViaService" = "s3.${var.aws_region}.amazonaws.com"
          }
        }
      }
    ]
  })
}
