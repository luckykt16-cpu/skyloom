# SKYLOOM V1.0.0 — Product foundation
Local-first cloud economic decision intelligence prototype. No cloud account or paid service required.

## Run locally (Windows PowerShell)
Prerequisites: Python 3.11+, Node.js 22+, npm. Extract the ZIP and open the skyloom folder in VS Code.

Terminal 1, from project root:
```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --reload
```
Terminal 2, from project root:
```powershell
cd frontend
npm install
npm run dev
```
Open http://localhost:3000. API docs: http://localhost:8000/docs. Run tests from root with `.\.venv\Scripts\python.exe -m pytest`.

## Product scope
Target users: cloud architects and FinOps teams comparing proposed architectures. Hypothesis: workload-aware scenario comparison adds value beyond static estimates. Validate against existing tools such as Infracost, provider pricing calculators and FinOps platforms before claiming differentiation.

## Model
Each resource cost = effective quantity × monthly billable units × unit price. Fixed quantity stays constant; variable quantity multiplies by workload growth; scaling quantity rounds up to an integer. Monthly billable units are limited to 744 in this first compute-oriented model. Use consistent currency and units across both architectures. Annual difference = 12 × (baseline minus proposed). This is not a performance model, provider quote or AI forecast. No taxes, tiered pricing, discounts, exchange rates or dependency costs are automatically included. Enter all prices yourself. No sample financial data is preloaded.

## Architecture
Next.js UI → FastAPI validation → Decimal-based calculation engine → SQLite simulation history. GET /history returns the latest 50 runs. Database created on first simulation. Local single-user prototype: no authentication; do not expose publicly. Prices and scenarios are stored locally in plaintext. No external data transmission by the application.

## Roadmap
Next: official pricing ingestion and provenance, Terraform import, richer resource units and pricing models, then dependency and workload simulation. Validate predictions against actual bills before production use.

## GitHub
Upload the extracted source folder contents, not the ZIP itself, when ready. Do not upload local databases, secrets, virtual environments or node_modules. No repository has been modified.
