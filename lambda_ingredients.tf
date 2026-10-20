
# Phase 7 — Real route and tables

data "archive_file" "ingredients" {
  type        = "zip"
  source_dir  = "${path.module}/lambda/ingredients"
  output_path = "${path.module}/build/ingredients.zip"
}

resource "aws_lambda_function" "ingredients" {
  function_name    = "dukkah-ingredients"
  role             = aws_iam_role.lambda_exec.arn
  runtime          = "python3.12"
  architectures    = ["x86_64"]
  handler          = "handler.handler"
  filename         = data.archive_file.ingredients.output_path
  source_code_hash = data.archive_file.ingredients.output_base64sha256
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

  depends_on = [aws_iam_role_policy_attachment.lambda_vpc_access]
}

resource "aws_cloudwatch_log_group" "ingredients" {
  name              = "/aws/lambda/${aws_lambda_function.ingredients.function_name}"
  retention_in_days = 14
}
