# Render public demo deployment

This is a deployment-ready source snapshot; the real service has not been created yet. Retain your existing local environment and Git history. The included multi-stage Dockerfile builds one same-origin React + FastAPI web service. No local Docker installation is needed to deploy using Render.

1. Review the source, synthetic data and sharing permissions. Do not upload private .env, runtime records or credential history. This archive contains no populated .env.
2. Copy these files over the corresponding existing Git repository, commit reviewed changes and push them to its real default branch.
3. In Render Dashboard, choose New > Web Service, connect the correct GitHub repo, choose Docker runtime and Free instance type.
4. Root Directory blank, Dockerfile Path ./Dockerfile, Health Check Path /api/health. Set PUBLIC_DEMO=1 and PUBLIC_DEMO_COOKIE_SECURE=1 (already image defaults). Leave Docker Command at its default.
5. Deploy, then open the actual HTTPS service URL and /api/health. Share/link only when both work. Do not add cloud API keys, disks, or paid services.
6. See the portfolio Phase 5 RENDER_SETUP.md for complete Windows commands and verification.

The hosted demo keeps anonymous browser workspaces temporary, with synthetic/fictional inputs only. Render restarts and spin-down may discard data. The public mode blocks cloud LLM use to protect quotas and credentials; the original local setup remains available with PUBLIC_DEMO unset. The hosted service is not a production portal or suitable for confidential records.

## Verification locally

Install dependencies in a fresh Python environment, build the frontend with npm ci and npm run build, then run the included hosted integration test using Python from the same environment:

```powershell
python scripts\verify_hosted.py
```

This test uses FastAPI TestClient with secure HTTPS cookies and real backend operations. It does not deploy to Render. If you run the public mode locally via Uvicorn, set PUBLIC_DEMO_COOKIE_SECURE=0 only for plain localhost HTTP; do not use that setting on Render. Normal local development is unchanged.

Render docs: https://render.com/docs/free and https://render.com/docs/web-services

FaultLens uses the supplied 1.3.2 source. The hosted version has 60 synthetic incidents, 675 evidence records, 40 knowledge procedures, and seven reasoning methods. Public benchmarks are limited to 120 executions per batch and use the local rule engine. Each browser has its own bounded history and episodic memory until the workspace expires. Cloud provider execution and full benchmark settings remain in the local edition.
