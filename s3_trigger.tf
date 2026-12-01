# Phase 8 — Weekly pipeline: a new CSV in incoming/ wakes the importer

# Who may wake the importer: S3, from our bucket, in our account, and nobody else.
resource "aws_lambda_permission" "importer_from_s3" {
  statement_id   = "AllowS3InvokeImporter"
  action         = "lambda:InvokeFunction"
  function_name  = aws_lambda_function.importer.function_name
  principal      = "s3.amazonaws.com"
  source_arn     = aws_s3_bucket.sales_uploads.arn
  source_account = data.aws_caller_identity.current.account_id
}

# Who may wake the count importer: the same rule, for the other function.
resource "aws_lambda_permission" "count_importer_from_s3" {
  statement_id   = "AllowS3InvokeCountImporter"
  action         = "lambda:InvokeFunction"
  function_name  = aws_lambda_function.count_importer.function_name
  principal      = "s3.amazonaws.com"
  source_arn     = aws_s3_bucket.sales_uploads.arn
  source_account = data.aws_caller_identity.current.account_id
}

# The announcement itself. A bucket has only one of these, so any future
# trigger on this bucket must be added inside this same resource.
resource "aws_s3_bucket_notification" "sales_uploads" {
  bucket = aws_s3_bucket.sales_uploads.id

  lambda_function {
    lambda_function_arn = aws_lambda_function.importer.arn
    events              = ["s3:ObjectCreated:*"]
    filter_prefix       = "incoming/"
    filter_suffix       = ".csv"
  }

  lambda_function {
    lambda_function_arn = aws_lambda_function.count_importer.arn
    events              = ["s3:ObjectCreated:*"]
    filter_prefix       = "counts/"
    filter_suffix       = ".csv"
  }

  # S3 checks the permission exists when the notification is created.
  depends_on = [
    aws_lambda_permission.importer_from_s3,
    aws_lambda_permission.count_importer_from_s3,
  ]
}
