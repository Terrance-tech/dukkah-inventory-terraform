resource "aws_security_group" "lambda" {
  name        = "dukkah-lambda-sg"
  description = "sg for lambda function"
  vpc_id      = aws_vpc.main.id

  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }
  tags = {
    Name = "dukkah-lambda-sg"
  }
}
# Firewall for the RDS Proxy.
resource "aws_security_group" "rds_proxy" {
  name        = "dukkah-rds-proxy-sg"
  description = "Security group for RDS Proxy"
  vpc_id      = aws_vpc.main.id

  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }

  tags = {
    Name = "dukkah-rds-proxy-sg"
  }
}

# Hop 1: only Lambda may connect to the proxy.
resource "aws_security_group_rule" "proxy_from_lambda" {
  type                     = "ingress"
  from_port                = 5432
  to_port                  = 5432
  protocol                 = "tcp"
  security_group_id        = aws_security_group.rds_proxy.id
  source_security_group_id = aws_security_group.lambda.id
}

# Hop 2: only the proxy may connect to RDS. Replaces rds_from_lambda.
resource "aws_security_group_rule" "rds_from_proxy" {
  type                     = "ingress"
  from_port                = 5432
  to_port                  = 5432
  protocol                 = "tcp"
  security_group_id        = aws_security_group.rds.id
  source_security_group_id = aws_security_group.rds_proxy.id
}