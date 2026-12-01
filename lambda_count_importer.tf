# Phase 8 — The count importer function. It uses the same code package as
# the sales importer, but starts at its own file inside it: count_handler.

resource "aws_lambda_function" "count_importer" {
  function_name    = local.count_importer_function_name
  role             = aws_iam_role.count_importer.arn
  runtime          = "python3.12"
  architectures    = ["x86_64"]
  handler          = "count_handler.handler"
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
    aws_iam_role_policy.count_importer,
    aws_cloudwatch_log_group.count_importer,
  ]
}

resource "aws_cloudwatch_log_group" "count_importer" {
  name              = "/aws/lambda/${local.count_importer_function_name}"
  retention_in_days = 14
}
