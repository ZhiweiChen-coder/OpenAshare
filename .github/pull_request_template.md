## Summary

<!-- Describe what this PR changes and why. -->

## Type of change

- [ ] Bug fix
- [ ] New feature
- [ ] Documentation / DX
- [ ] Refactor / chore

## Checklist

- [ ] Kept changes small and focused
- [ ] Kept `api/schemas.py` and `lib/types.ts` aligned (if API contracts changed)
- [ ] Verified no secrets, `.env` values, or API keys are included
- [ ] Ran backend checks (`python -m pytest tests/test_api_app.py -q` and `python -m pytest -q`)
- [ ] Ran frontend checks (`npm run lint`, `npm run build`, `node --test tests/*.test.mjs`)
