# Phase 8 — Weekly pipeline: the upload-link function

# Zip the code in lambda/uploads. Terraform builds the zip when you run plan.
data "archive_file" "uploads" {
  type        = "zip"
  source_dir  = "${path.module}/lambda/uploads"
  output_path = "${path.module}/build/uploads.zip"
}

resource "aws_lambda_function" "uploads" {
  function_name    = local.uploads_function_name
  role             = aws_iam_role.uploads.arn
  runtime          = "python3.12"
  architectures    = ["x86_64"]
  handler          = "handler.handler"
  filename         = data.archive_file.uploads.output_path
  source_code_hash = data.archive_file.uploads.output_base64sha256
  timeout          = 10
  memory_size      = 128

  # No vpc_config block: this function never touches the database, and
  # signing a link needs no network call, so it runs outside the VPC.

  environment {
    variables = {
      UPLOAD_BUCKET = aws_s3_bucket.sales_uploads.bucket
    }
  }

  # Build the permission list and the log group before the function exists.
  depends_on = [
    aws_iam_role_policy.uploads,
    aws_cloudwatch_log_group.uploads,
  ]
}

# The log group is created here, with the name Lambda expects, so it can be
# given a retention period. The name comes from the shared local, not from the
# function, which is why the function can wait for it.
resource "aws_cloudwatch_log_group" "uploads" {
  name              = "/aws/lambda/${local.uploads_function_name}"
  retention_in_days = 14
}
