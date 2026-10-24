
# Phase 8 — Weekly pipeline: the encryption key for sales data

# One key used only for the weekly POS files and the reports made from them.
# A key per kind of data keeps a mistake or a leak contained (blast radius).
resource "aws_kms_key" "sales_data" {
  description             = "Encrypts the weekly POS sales files and reports"
  enable_key_rotation     = true
  deletion_window_in_days = 7

  # Key policy: the outer gate. It hands day-to-day control to IAM policies
  # in this account. The account ID comes from the lookup in lambda_iam.tf.
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Sid       = "AccountControlsKeyThroughIAM"
        Effect    = "Allow"
        Principal = { AWS = "arn:aws:iam::${data.aws_caller_identity.current.account_id}:root" }
        Action    = "kms:*"
        Resource  = "*"
      }
    ]
  })
}

# A readable name for the key, so the console shows "dukkah-sales-data".
resource "aws_kms_alias" "sales_data" {
  name          = "alias/dukkah-sales-data"
  target_key_id = aws_kms_key.sales_data.key_id
}
