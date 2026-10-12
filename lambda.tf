# Phase 4 — Compute

# Zips the function's code folder on every run, so the zip can't go stale.
data "archive_file" "smoke_test" {
  type        = "zip"
  source_dir  = "${path.module}/lambda/smoke_test"
  output_path = "${path.module}/build/smoke_test.zip"
}

resource "aws_lambda_function" "smoke_test" {
  function_name    = "dukkah-smoke-test"
  role             = aws_iam_role.lambda_exec.arn
  runtime          = "python3.12"
  architectures    = ["x86_64"]
  handler          = "handler.handler"
  filename         = data.archive_file.smoke_test.output_path
  source_code_hash = data.archive_file.smoke_test.output_base64sha256
  layers           = [aws_lambda_layer_version.psycopg2.arn]
  timeout          = 15
  memory_size      = 128

  vpc_config {
    subnet_ids         = [aws_subnet.app_a.id, aws_subnet.app_b.id]
    security_group_ids = [aws_security_group.lambda.id]
  }

  environment {
    variables = {
      PROXY_ENDPOINT = aws_db_proxy.main.endpoint
      DB_NAME        = aws_db_instance.main.db_name
      DB_USER        = var.db_username
    }
  }

  # A hidden dependency: see "Why depends_on is justified here" below.
  depends_on = [aws_iam_role_policy_attachment.lambda_vpc_access]
}