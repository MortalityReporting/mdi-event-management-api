# Environment Variables
Create a `.env` file for local development. It is ignored by Git and loaded through Pydantic Settings.

```
RAVEN_FHIR_SERVER=https://{server}/fhir
RAVEN_FHIR_SERVER_BASIC_AUTH={username}:{password}
DOMAIN={auth-domain}
API_AUDIENCE={api-audience}
ISSUER=https://{auth-domain}/
ALGORITHMS=["RS256"]
MINIO_ENDPOINT={minio-host}:{port}
MINIO_USER={minio-user}
MINIO_SECRET={minio-secret}
MINIO_BUCKET=ravenevents
```
