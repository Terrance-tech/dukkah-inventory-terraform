# Phase 8 — Weekly pipeline: the route that hands out upload links

# Connect API Gateway to the upload function.
resource "aws_apigatewayv2_integration" "uploads" {
  api_id                 = aws_apigatewayv2_api.main.id
  integration_type       = "AWS_PROXY"
  integration_uri        = aws_lambda_function.uploads.invoke_arn
  payload_format_version = "2.0"
}

# POST /uploads, protected by the same Cognito token check as every other route.
resource "aws_apigatewayv2_route" "uploads" {
  api_id             = aws_apigatewayv2_api.main.id
  route_key          = "POST /uploads"
  authorization_type = "JWT"
  authorizer_id      = aws_apigatewayv2_authorizer.cognito.id
  target             = "integrations/${aws_apigatewayv2_integration.uploads.id}"
}

# Let API Gateway invoke this function, but only calls coming from this API.
resource "aws_lambda_permission" "uploads_api" {
  statement_id  = "AllowAPIGatewayInvokeUploads"
  action        = "lambda:InvokeFunction"
  function_name = aws_lambda_function.uploads.function_name
  principal     = "apigateway.amazonaws.com"
  source_arn    = "${aws_apigatewayv2_api.main.execution_arn}/*/*"
}
