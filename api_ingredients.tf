
# Phase 7 — Real route and tables

resource "aws_apigatewayv2_integration" "ingredients" {
  api_id                 = aws_apigatewayv2_api.main.id
  integration_type       = "AWS_PROXY"
  integration_uri        = aws_lambda_function.ingredients.invoke_arn
  payload_format_version = "2.0"
}

resource "aws_apigatewayv2_route" "ingredients" {
  api_id             = aws_apigatewayv2_api.main.id
  route_key          = "GET /ingredients"
  authorization_type = "JWT"
  authorizer_id      = aws_apigatewayv2_authorizer.cognito.id
  target             = "integrations/${aws_apigatewayv2_integration.ingredients.id}"
}

resource "aws_lambda_permission" "ingredients_api" {
  statement_id  = "AllowAPIGatewayInvokeIngredients"
  action        = "lambda:InvokeFunction"
  function_name = aws_lambda_function.ingredients.function_name
  principal     = "apigateway.amazonaws.com"
  source_arn    = "${aws_apigatewayv2_api.main.execution_arn}/*/*"
}
