# Phase 4 — Compute

# Zips the folder pip filled. The zip must have a top-level python/ folder.
data "archive_file" "psycopg2_layer" {
  type        = "zip"
  source_dir  = "${path.module}/lambda/layer"
  output_path = "${path.module}/build/psycopg2-layer.zip"
}

# The layer: shared dependencies any function can attach.
resource "aws_lambda_layer_version" "psycopg2" {
  layer_name               = "dukkah-psycopg2"
  filename                 = data.archive_file.psycopg2_layer.output_path
  source_code_hash         = data.archive_file.psycopg2_layer.output_base64sha256
  compatible_runtimes      = ["python3.12"]
  compatible_architectures = ["x86_64"]
}