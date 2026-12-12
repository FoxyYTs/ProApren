variable "spotify_client_id" {
  description = "Client ID de la app en developer.spotify.com (con PKCE no es secreto)"
  type        = string
}

variable "cors_extra" {
  description = "Orígenes extra permitidos en la API, ej. [\"http://127.0.0.1:8000\"] para probar en local"
  type        = list(string)
  default     = []
}
