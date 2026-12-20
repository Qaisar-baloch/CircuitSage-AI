# Hosting the CircuitSage pilot

The [Dockerfile](../Dockerfile) packages the FastAPI service and the prebuilt React client. The [Render blueprint](../render.yaml) targets `preview/studio` and disables automatic deployment. Check the service settings before releasing a build. Updating GitHub documentation alone does not require a service restart.

## Configuration

Set values in the server environment before startup. Never commit credentials or include them in the client bundle.

| Variable | Purpose |
| --- | --- |
| `CS_HOSTED=1` | Enables hosted behavior and requires a persistent database. |
| `CS_DATABASE_URL` | PostgreSQL connection URI. Use the Supabase session pooler and URL-encode the password. |
| `GROQ_API_KEY` | Optional server credential for approved AI requests. |
| `GROQ_FREE_CONFIRMED=1` | Enables use of the configured server key after the operator verifies plan limits. |
| `GOOGLE_CLIENT_ID` | Optional Google sign-in client ID. Configure the application origin in Google Cloud. |
| `PORT` | HTTP port supplied by the host. The container defaults to 7860. |

Without hosted configuration, local accounts use SQLite. Keep local databases and recovery codes private. Google accounts use Google's recovery process.

## Release verification

- Confirm HTTPS and check [the live catalog](https://circuitsage-ai.onrender.com/api/catalog). A response verifies API availability only.
- Use synthetic cases to test registration, login, owner isolation, logout and persistence after a restart.
- Check photo consent, a rejected unsafe reply and behavior when the hosted quota is exhausted. A retry can consume another request.
- Verify model-specific PDF search with and without local semantic assets. Keep credentials, personal photos and serial numbers out of test fixtures.
- Before a wider rollout, review access policies, backups, rate limits, file handling and incident response.
