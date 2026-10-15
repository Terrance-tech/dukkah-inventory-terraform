# Phase 6 — Outputs

output "api_url" {
  description = "Base address of the API"
  value       = aws_apigatewayv2_api.main.api_endpoint
}

output "user_pool_id" {
  description = "Cognito user pool ID"
  value       = aws_cognito_user_pool.main.id
}

output "app_client_id" {
  description = "Cognito app client ID"
  value       = aws_cognito_user_pool_client.main.id
}