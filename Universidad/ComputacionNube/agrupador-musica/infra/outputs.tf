output "web_url" {
  value = local.web_url
}

output "redirect_uri" {
  description = "Registrarla tal cual en el dashboard de Spotify"
  value       = local.web_url
}

output "api_url" {
  value = "${aws_apigatewayv2_api.api.api_endpoint}/clasificar"
}
