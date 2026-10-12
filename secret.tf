# Phase 3 — Data Layer

# Generates the database password once, at first apply. Nobody types it.
resource "random_password" "db" {
  length  = 20
  special = true

  # The default special characters minus "@", which RDS rejects.
  override_special = "!#$%&*()-_=+[]{}<>:?"
}

# The named container in Secrets Manager, encrypted with our own key.
resource "aws_secretsmanager_secret" "db_credential" {
  name        = "dukkah/db-credentials"
  description = "RDS master credentials for the Dukkah inventory database"
  kms_key_id  = aws_kms_key.secrets.arn

  # Practice setting: delete immediately on destroy so the name can be reused.
  # Production keeps the default recovery window (7-30 days).
  recovery_window_in_days = 0
}

# The value inside the secret: username and password, stored as JSON.
resource "aws_secretsmanager_secret_version" "db_credential" {
  secret_id = aws_secretsmanager_secret.db_credential.id
  secret_string = jsonencode({
    username = var.db_username
    password = random_password.db.result
  })
}