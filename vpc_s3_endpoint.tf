# Phase 8 — Weekly pipeline: a private path from the app subnets to S3

# A route table just for the two app subnets. On its own it has only the
# automatic local route, so nothing in it can reach the internet.
resource "aws_route_table" "app" {
  vpc_id = aws_vpc.main.id

  tags = {
    Name = "dukkah-app-rt"
  }
}

# Move the two app subnets onto that route table. The database subnets stay
# on the default one, which will have no route to S3.
resource "aws_route_table_association" "app_a" {
  subnet_id      = aws_subnet.app_a.id
  route_table_id = aws_route_table.app.id
}

resource "aws_route_table_association" "app_b" {
  subnet_id      = aws_subnet.app_b.id
  route_table_id = aws_route_table.app.id
}

# The gateway endpoint. AWS adds a route to S3 in the app route table, so
# traffic to S3 stays inside AWS's network and never needs an internet path.
resource "aws_vpc_endpoint" "s3" {
  vpc_id            = aws_vpc.main.id
  service_name      = "com.amazonaws.${var.aws_region}.s3"
  vpc_endpoint_type = "Gateway"
  route_table_ids   = [aws_route_table.app.id]

  # The endpoint's own policy: through this door, the VPC may only read the
  # files in incoming/ and counts/ of our one bucket. Nothing else in S3 is reachable.
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Sid       = "ReadUploadFoldersFromOurBucketOnly"
        Effect    = "Allow"
        Principal = "*"
        Action    = "s3:GetObject"
        Resource = [
          "${aws_s3_bucket.sales_uploads.arn}/incoming/*",
          "${aws_s3_bucket.sales_uploads.arn}/counts/*",
        ]
      }
    ]
  })

  tags = {
    Name = "dukkah-s3-endpoint"
  }
}
