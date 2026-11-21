# Contributing to OpenAshare

Thank you for helping improve OpenAshare!

## Local Setup

Requirements: **Python 3.12+**, **Node.js 22**, and **npm**.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
npm install
```

Create an ignored `.env` file in the project root if you want to test model-backed agent flows locally:

```env
LLM_API_KEY=your_api_key
LLM_BASE_URL=https://api.deepseek.com
LLM_MODEL=deepseek-flash
```

Never commit `.env`, `.env.local`, API keys, tokens, or personal contact strings (such as `SEC_USER_AGENT` emails).

## Validation Commands

Run these checks before opening a pull request:

```bash
# Backend
python -m pytest tests/test_api_app.py -q
python -m pytest -q

# Frontend
npm run lint
npm run build
node --test tests/*.test.mjs
```

## Pull Request Guidelines

- **Keep PRs small and focused.** Separate unrelated cleanups or refactors from feature or bug-fix PRs.
- **Keep API contracts aligned.** When changing backend request/response shapes, update both `api/schemas.py` and `lib/types.ts` together.
- **Keep business logic in the backend.** Prefer existing `api/` and `ashare/` service boundaries over duplicating domain logic in the Next.js frontend.
- **Preserve product scope.** Stock analysis, news, hotspots, portfolio/watchlists, and agent research are the core flows.
- **Update tests and docs** when behavior or configuration changes.
