***python-service-template***

> 🐍 A Felix Pago–standardized template for building **secure Python services** (FastAPI) with **Poetry**, containerized with **Docker**, and shipped to **GCP Artifact Registry** via **GitHub Actions** and **OIDC**.

<p align="right">
  <img src="https://img.shields.io/badge/python-3.12+-3776AB?logo=python&logoColor=white" />
  <img src="https://img.shields.io/badge/framework-FastAPI-009688?logo=fastapi&logoColor=white" />
  <img src="https://img.shields.io/badge/packaging-poetry-60A5FA?logo=poetry" />
  <img src="https://img.shields.io/badge/container-Docker-2496ED?logo=docker&logoColor=white" />
  <img src="https://img.shields.io/badge/ci%2Fcd-GitHub%20Actions-000?logo=githubactions" />
  <img src="https://img.shields.io/badge/OIDC-Workload%20Identity-orange?logo=openid" />
  <img src="https://img.shields.io/badge/-Secured--by--Default-blueviolet?label=%F0%9F%94%90" />
  <img src="https://img.shields.io/badge/license-MIT-yellow" />
</p>

---

# python-service-template

## 🌎 Overview
`python-service-template` is the **bootstrap repository** for Felix Pago services.
It bakes in **FastAPI**, **Poetry**, **Docker**, and **reusable CI/CD** so services are:

- 🧱 **Standardized** (layout, endpoints, testing)
- 🔐 **Secure** (OIDC, scans via reusable workflows, non-root containers)
- 🚀 **Automated** (build → test → image → push to **Artifact Registry**)
- 🏷️ **Versioned** (SemVer tags for releases; env tags for dev/stg)

> No snowflakes. Every service ships the same secure way.

---

## 🗂️ Repository Structure

```css
python-service-template/
├─ .github/
│  ├─ CODEOWNERS
│  └─ workflows/
/* │     └─ Write actual workflows */
├─ .pre-commit-config.yaml
├─ Dockerfile
├─ pyproject.toml
├─ poetry.lock
├─ README.md
├─ src/
│  ├─ __init__.py
│  └─ app.py # FastAPI app with /health, /ready
├─ tests/
│  ├─ unit/
│  │  └─ test_app.py
│  └─ integration/
│     └─ test_healthcheck.py
└─ docs/
│  ├─ architecture.md
│  └─ THREATMODEL.md
├─ main.py # uvicorn entrypoint
```

## 🔧 Local Development

### Prerequisites

- Python 3.12+
- [Poetry](https://python-poetry.org/docs/) 2.x
- Docker (optional — only if you run Valkey locally for KV development)

### 1. Install dependencies

```bash
poetry sync
```

### 2. Configure environment

```bash
cp .env.sample .env
```

Review `.env` and adjust values if needed. Defaults work out of the box for local development.

### 3. Run the service

```bash
poetry run python main.py
```

### 4. Verify

```bash
curl http://localhost:8000/health/live   # {"status":"ok"}
curl http://localhost:8000/health/ready  # {"status":"ready"}
```
---

## 🧪 Quality & Security
- **Pre-commit**: See `.pre-commit-config.yaml`
- **Tests**: `pytest` unit + `httpx` integration; coverage via `--cov`
- **Containers**: non-root user, minimal base, read-only FS–friendly (`/tmp` tmpfs)
- **Optional scanners via reusable workflows**: Gitleaks (secrets), Bearer (SAST), Trivy (SCA/containers), Checkov (IaC)
- **Reproducibility**: committed `poetry.lock`; deterministic builds

---

## 🚀 CI/CD (Service)

**Required Environment Secrets (per env):**
- `GCP_WORKLOAD_IDENTITY_PROVIDER` · `GCP_SERVICE_ACCOUNT` · `GCP_PROJECT_ID`

**Recommended Environment Vars:**
- `GCP_ARTIFACT_LOCATION` (e.g., `us`)
- `GCP_ARTIFACT_REPO` (e.g., `containers`)
- `SERVICE_NAME` (e.g., `payments-api`)

---

## 🏷️ Versioning
- **Release builds**: create a tag `vX.Y.Z` → image `:vX.Y.Z`
- **Non-release builds**: env tags (`dev-<sha>`, `stg-<sha>`, `prd-<sha>`)
- Keep SemVer; releases are cut from tags (no manual version bumps in code)

---

## 🛡️ Security-by-Design
- **OIDC** to GCP (no long-lived secrets)
- **Least privilege** job permissions (`id-token: write`, `contents: read`)
- **Non-root** runtime; drop capabilities at deploy; prefer `--read-only` + `--tmpfs /tmp`
- **Supply chain**: pre-commit + optional scanners; SBOM/provenance can be added
- **Fail fast** on scanner criticals (configurable) and on missing AR repo

---

## 🧠 Contribution

**TL;DR:** small PRs, good tests, no secrets, keep it standard.

### 1) Before you start
- Sync main: `git fetch origin && git checkout -b feature/<slug> origin/main`
- Install tooling: `poetry install` and `pre-commit install`
- Run the suite locally: `pre-commit run -a && poetry run pytest -q`

### 2) Branch & commits
- Branch names: `feature/<slug>`, `fix/<slug>`, `chore/<slug>`
- Commit style: Prefer **Conventional Commits** (`feat:`, `fix:`, `chore:`, `docs:`, `test:`, `refactor:`)

### 3) What to include in your PR
- **Scope:** keep PRs **small and testable**
- **Tests:** add/maintain unit tests under `tests/unit/` and, if applicable, HTTP tests under `tests/integration/`
- **Docs:** update `docs/architecture.md` for architectural changes; update `README.md` usage if behavior changes
- **Security:** no secrets in code or history; use 1Password / Secret Manager. Non-root containers only
- **API:** if you add endpoints, document them (FastAPI docstrings / OpenAPI) and add tests
- **Perf/behavioral changes:** note any breaking changes and provide migration notes

### 4) CI requirements (must pass)
- `pre-commit` (ruff, black, isort, bandit)
- `pytest` (unit + integration where relevant)
- Container build (dev/stg/prd workflows)
- Optional SecOps scanners (Gitleaks, Bearer, Trivy, Checkov) when enabled

### 5) SemVer & releases (PEP 440)
- Use **SemVer** for releases. Tag **from `main`**: `vX.Y.Z`
- Do **not** bump versions in code; tags drive release/versioning
- Non-release builds use env tags (`dev-<sha>`, `stg-<sha>`, `prd-<sha>`)

### 6) Reviews & merge
- Add relevant **CODEOWNERS** as reviewers (SecOps for CI/security/Dockerfile changes)
- Resolve comments; keep commit history clean (squash on merge)
- Merges to protected branches (`main` / env branches) follow repo environment rules

### 7) Changes to CI/Docker/security
- CI workflow edits and Dockerfile hardening require **SecOps** approval
- Preserve: non-root user, minimal base, read-only friendly (`/tmp` tmpfs), OIDC (no static keys)

### 8) Nice-to-haves (when applicable)
- Add an ADR or note to `docs/architecture.md` for non-trivial design decisions
- Add observability hooks (structured logs, metrics), and extend `THREATMODEL.md` for new data flows

> When in doubt, open a Draft PR early and tag **@engops-team** for guidance.

## 🏷️ Badges

<p align="right">
  <img src="https://img.shields.io/badge/WFs-verified%20by%20sorcery%20🧙‍♂️-pink?logo=githubactions&logoColor=white" />
  <img src="https://img.shields.io/badge/SecOps-NeedsAnalysis-F7DF1E?logo=probot&logoColor=black" />
</p>
