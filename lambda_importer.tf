# Phase 8 — Weekly pipeline: the importer function

# Zip the code in lambda/importer (the handler and the report parser).
data "archive_file" "importer" {
  type        = "zip"
  source_dir  = "${path.module}/lambda/importer"
  output_path = "${path.module}/build/importer.zip"
}

resource "aws_lambda_function" "importer" {
  function_name    = local.importer_function_name
  role             = aws_iam_role.importer.arn
  runtime          = "python3.12"
  architectures    = ["x86_64"]
  handler          = "handler.handler"
  filename         = data.archive_file.importer.output_path
  source_code_hash = data.archive_file.importer.output_base64sha256
  layers           = [aws_lambda_layer_version.psycopg2.arn]
  timeout          = 60
  memory_size      = 256

  vpc_config {
    subnet_ids         = [aws_subnet.app_a.id, aws_subnet.app_b.id]
    security_group_ids = [aws_security_group.lambda.id]
  }

  environment {
    variables = {
      UPLOAD_BUCKET  = aws_s3_bucket.sales_uploads.bucket
      PROXY_ENDPOINT = aws_db_proxy.main.endpoint
      DB_NAME        = aws_db_instance.main.db_name
      DB_USER        = var.db_username
    }
  }

  # AWS refuses to place a function in a VPC until its role holds the network
  # permissions, so the policy comes first. The log group comes first so
  # that Lambda does not create its own, without a retention period.
  depends_on = [
    aws_iam_role_policy.importer,
    aws_cloudwatch_log_group.importer,
  ]
}

resource "aws_cloudwatch_log_group" "importer" {
  name              = "/aws/lambda/${local.importer_function_name}"
  retention_in_days = 14
}
