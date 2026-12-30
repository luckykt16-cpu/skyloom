# SKYLOOM V1.0.2 — GitHub upload guide

Repository: https://github.com/luckykt16-cpu/skyloom
Branch: main

1. Download and extract the release. The ZIP directly contains backend/, frontend/, tests/, and root documentation; do not upload the ZIP or its enclosing folder.
2. Safest workflow: open the repository root, click Add file → Upload files, and drag the extracted files/folders listed below (preserve existing paths). Upload together if convenient. Alternatively upload by each destination folder.
3. Verify that the proposed upload paths match this table before committing.

| Destination (relative to repository root) | Action |
|---|---|
| backend/forecast.py | New |
| backend/main.py | Replace |
| frontend/app/forecast.tsx | New |
| frontend/app/page.tsx | Replace |
| frontend/app/style.css | Replace |
| frontend/package.json | Replace |
| frontend/package-lock.json | New |
| frontend/tsconfig.json | New |
| tests/test_forecast.py | New |
| README.md | Replace |
| CHANGELOG.md | Replace |
| UPLOAD_GUIDE.md | New |
| .gitignore | Update; retain existing entries and add frontend/next-env.d.ts and *.tsbuildinfo |

All other files in this cumulative release are unchanged. Do not delete the old project or create another repository. Do not upload .next, node_modules, databases, .price-cache, .venv, or environment/secret files. If using the cumulative ZIP, .gitignore contains the previous entries plus new additions.

Commit message: feat: implement SKYLOOM V1.0.2 advanced economic simulation

To test locally:
- In root: python -m venv .venv
- Windows: .\.venv\Scripts\python.exe -m pip install -r requirements.txt
- Windows: .\.venv\Scripts\python.exe -m pytest -q
- Windows: .\.venv\Scripts\python.exe -m uvicorn backend.main:app --reload
- In a second terminal, from root: cd frontend; npm ci; npm run dev
- Visit http://localhost:3000 and enter your own verified resource amounts/prices. Run the existing simulation and then a named Forecast Studio scenario. Select a forecast in Saved scenarios to check persistence.

Run npm run build in frontend to validate a production build.
