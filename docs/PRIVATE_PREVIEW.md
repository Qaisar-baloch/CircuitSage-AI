# Studio 4.5 / private pilot

Local accounts use data/private/accounts.sqlite. Legacy recovery keys stay separate.
Use a unique username and a password of at least 12 characters. Password recovery is not available.

## Free hosting checklist

1. Use a new Supabase Free database. Keep the connection string private. Use a Session pooler URI with a URL-encoded password. Tables are created in circuitsage_private outside the public schema.
2. Connect Render to preview/studio using render.yaml. Confirm Free, CS_HOSTED=1 and set CS_DATABASE_URL as a secret. Do not add a card or enable paid plans.
3. Verify HTTPS and /api/catalog (hosted must be true). Verify registration, login, account isolation, sign-out, and case recovery after a restart. A catalog response alone does not verify database access.
4. Use synthetic data only. Require a security review, distributed rate limits, recovery, backups and upload hardening before real customer use.
5. The container omits local dense retrieval weights. Verify keyword search separately. Never submit identifying photos or credentials.

The repository does not contain cloud credentials. Local tests do not certify a hosted deployment.
