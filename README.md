# Raven Event Management API

This API provides authenticated event management and attachment services for the Raven medicolegal death investigation FHIR implementation.

## Setting Up A Development Environment
Create a virtual environment, install the pinned dependencies, and configure the required environment variables in `.env`.

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/hypercorn api.main:app --reload
```

See `env.md` for the required environment variables.

## Endpoints

See `documentation/admin-panel.md` for the admin event report endpoint.
