
# Phase 8 — Weekly pipeline: the private bucket for POS uploads

# The bucket. AWS adds random characters to the prefix, so the name is unique
# worldwide without putting an account number in it.
resource "aws_s3_bucket" "sales_uploads" {
  bucket_prefix = "dukkah-sales-uploads-"

  # PRACTICE SETTING: lets terraform destroy empty the bucket first.
  # Turn this off before any real data is stored here.
  force_destroy = true
}

# Block every form of public access, whatever any policy or ACL says later.
resource "aws_s3_bucket_public_access_block" "sales_uploads" {
  bucket                  = aws_s3_bucket.sales_uploads.id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

# Encrypt every new object with the dedicated sales key.
resource "aws_s3_bucket_server_side_encryption_configuration" "sales_uploads" {
  bucket = aws_s3_bucket.sales_uploads.id

  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm     = "aws:kms"
      kms_master_key_id = aws_kms_key.sales_data.arn
    }

    # Off on purpose: with a bucket key, the audit log shows the bucket and
    # not each file. The volume is tiny, so the cost saving would be negligible.
    bucket_key_enabled = false
  }
}

# Refuse any request that does not use an encrypted (HTTPS) connection.
resource "aws_s3_bucket_policy" "sales_uploads" {
  bucket = aws_s3_bucket.sales_uploads.id

  # Applying the policy at the same moment as the access block can collide.
  depends_on = [aws_s3_bucket_public_access_block.sales_uploads]

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Sid       = "DenyInsecureTransport"
        Effect    = "Deny"
        Principal = "*"
        Action    = "s3:*"
        Resource = [
          aws_s3_bucket.sales_uploads.arn,
          "${aws_s3_bucket.sales_uploads.arn}/*"
        ]
        Condition = {
          Bool = { "aws:SecureTransport" = "false" }
        }
      }
    ]
  })
}