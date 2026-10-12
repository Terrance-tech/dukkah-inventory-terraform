resource "aws_db_proxy" "main" {
  name                   = "dukkah-db-proxy"
  debug_logging          = false
  engine_family          = "POSTGRESQL"
  idle_client_timeout    = 1800
  require_tls            = true
  role_arn               = aws_iam_role.rds_proxy.arn
  vpc_security_group_ids = [aws_security_group.rds_proxy.id]
  vpc_subnet_ids         = [aws_subnet.db_a.id, aws_subnet.db_b.id]

  auth {
    auth_scheme = "SECRETS"
    description = "MASTER credential from secrets Manager"
    iam_auth    = "REQUIRED"
    secret_arn  = aws_secretsmanager_secret.db_credential.arn
  }

  tags = {
    Name = "dukkah-db-proxy"
  }
}

resource "aws_db_proxy_default_target_group" "main" {
  db_proxy_name = aws_db_proxy.main.name

  connection_pool_config {
    connection_borrow_timeout    = 120
    max_connections_percent      = 100
    max_idle_connections_percent = 50
  }

  lifecycle {
    replace_triggered_by = [aws_db_proxy.main.id]
  }
}

resource "aws_db_proxy_target" "main" {
  db_instance_identifier = aws_db_instance.main.identifier
  db_proxy_name          = aws_db_proxy.main.name
  target_group_name      = aws_db_proxy_default_target_group.main.name

  lifecycle {
    replace_triggered_by = [aws_db_proxy.main.id]
  }
}