# Theta MVP Install

## Supported deployment

1. Install Docker Desktop or a compatible Docker Engine with Compose support.
2. From the repo root, start the stack: `docker compose up --build -d`
3. Open `http://localhost:8080`
4. Sign in with the bootstrap operator configured through Compose:
   - Email: `operator@theta.local`
   - Password: `theta-operator`
5. Submit an analysis from the browser UI, review the executive brief, and export HTML as needed.

## Operational notes

- The API runs behind the web container and is exposed through `/api`.
- PostgreSQL is the only supported runtime database.
- Database migrations run automatically when the API starts.
- Override benchmark assets by mounting a directory and setting `THETA_CONFIG_DIR` on the API service.

## Verification

- Quick smoke test: `pwsh ./scripts/smoke-compose.ps1`
- Backend smoke test: `python -m theta_mvp.smoke_test`

## Development-only entrypoints

- API only: `uvicorn theta_mvp.api.server:app --reload`
- CLI smoke: `python -m theta_mvp.smoke_test`
- Frontend dev server: `cd theta_ui && npm install && npm run dev`
