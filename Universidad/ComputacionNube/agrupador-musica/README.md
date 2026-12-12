# Ánimo: agrupador de Me gusta de Spotify con Amazon Nova

Lee las canciones de "Me gusta" de Spotify, Amazon Nova clasifica cada una por **género** y **mood**, y la página crea playlists privadas por grupo. Después, en segundo plano, una cola SQS va buscando la letra de cada canción en [LRCLIB](https://lrclib.net) y Nova corrige el mood con ella.

![Arquitectura](arquitectura-agrupador.png)

| Pieza | Qué hace |
|---|---|
| `web/index.html` | Página servida desde S3 por HTTPS. Login con Spotify (PKCE), lee `/me/tracks`, manda lotes a la API, agrupa y crea las playlists |
| `lambda/clasificar.py` | Recibe ≤100 canciones, llama a Bedrock `converse` con Nova Micro (respaldo Nova Lite) y devuelve `{id: {genero, mood}}` + tokens |
| `lambda/refinar.py` | Worker de la cola SQS FIFO: busca la letra en LRCLIB (una petición a la vez, caché en DynamoDB) y Nova corrige el mood con ella |
| `infra/` | Terraform: bucket, 2 Lambdas, roles IAM, API Gateway HTTP (3 rutas), cola FIFO + DLQ, 2 tablas DynamoDB, logs. Estado en `jyj-reto-tfstate-497502378363` |

## Despliegue

1. **Spotify** (el dueño de la app necesita Premium): en developer.spotify.com, crear una app de tipo *Web API* con la redirect URI
   `https://jyj-musica-web.s3.us-east-1.amazonaws.com/index.html`. En *User Management*, agregar las cuentas que la van a usar (máximo 5).
2. **Bedrock:** comprobar que el usuario IAM puede invocar Nova:
   ```bash
   aws bedrock-runtime converse --region us-east-1 --model-id us.amazon.nova-micro-v1:0 \
     --messages '[{"role":"user","content":[{"text":"hola"}]}]'
   ```
3. **Terraform:**
   ```bash
   cd infra
   echo 'spotify_client_id = "PEGA_AQUI_EL_CLIENT_ID"' > terraform.tfvars   # Settings de la app en Spotify
   terraform init
   terraform apply
   ```
   Abrir `web_url`. La salida `redirect_uri` tiene que coincidir exactamente con la registrada en Spotify.
4. **Al terminar:** `terraform destroy`.

## Pruebas

```bash
cd lambda
python -m venv .venv && .venv/bin/pip install boto3 pytest 'moto[dynamodb,sqs]'
.venv/bin/pytest -q
```

Para probar la página en local: agregar `http://127.0.0.1:8000/index.html` como redirect URI extra en Spotify, crear `web/config.js`:

```js
window.CONFIG = { apiUrl: "<api_url>", spotifyClientId: "PEGA_AQUI_EL_CLIENT_ID", redirectUri: "http://127.0.0.1:8000/index.html" };
```

y aplicar con `-var 'cors_extra=["http://127.0.0.1:8000"]'` para que la API acepte ese origen. Luego, `python -m http.server 8000 --bind 127.0.0.1` dentro de `web/`.
