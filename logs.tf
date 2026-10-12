# Phase 4 — Compute

# Lambda writes to /aws/lambda/<function name>. Owning the group lets us set retention.
resource "aws_cloudwatch_log_group" "smoke_test" {
  name              = "/aws/lambda/${aws_lambda_function.smoke_test.function_name}"
  retention_in_days = 14
}