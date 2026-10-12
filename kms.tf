# Phase 3 — Data Layer

# A key we own and define, so nothing has to pre-exist in the region.
resource "aws_kms_key" "secrets" {
  description             = "Encrypts the Dukkah database secret"
  enable_key_rotation     = true # AWS rotates the key material yearly
  deletion_window_in_days = 7    # waiting period before a destroyed key is deleted
}

# A friendly name for the key.
resource "aws_kms_alias" "secrets" {
  name          = "alias/dukkah-secrets"
  target_key_id = aws_kms_key.secrets.key_id
}