# SKYLOOM V1.0.2 — Advanced economic simulation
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
npm ci
npm run dev
```
Open http://localhost:3000. API docs: http://localhost:8000/docs. Run tests from root with `.\.venv\Scripts\python.exe -m pytest`.

## Product scope
Target users: cloud architects and FinOps teams comparing proposed architectures. Hypothesis: workload-aware scenario comparison adds value beyond static estimates. Validate against existing tools such as Infracost, provider pricing calculators and FinOps platforms before claiming differentiation.

## Model
Each resource cost = effective quantity × monthly billable units × unit price. Fixed quantity stays constant; variable quantity multiplies by workload growth; scaling quantity rounds up to an integer. Monthly billable units are limited to 744 in this first compute-oriented model. Use consistent currency and units across both architectures. Annual difference = 12 × (baseline minus proposed). This is not a performance model, provider quote or AI forecast. No taxes, tiered pricing, discounts, exchange rates or dependency costs are automatically included. Enter all prices yourself. No sample financial data is preloaded.

## Architecture
Next.js UI → FastAPI validation → Decimal-based calculation engine → SQLite simulation history. GET /history returns the latest 50 runs. Database created on first simulation. Local single-user prototype: no authentication; do not expose publicly. Prices and scenarios are stored locally in plaintext. Phase 2 retrieves public AWS catalogs; scenario data remains local.

## Roadmap
Next: Terraform import, richer resource units and direct integration of storage and tiered data transfer pricing, then infrastructure dependency mapping and performance-aware workload modeling. Validate predictions against actual bills before production use.

## GitHub
Upload the extracted source folder contents, not the ZIP itself, when ready. Do not upload local databases, secrets, virtual environments or node_modules. This package is intended for manual upload; no repository changes are made automatically.

## Phase 2 — AWS pricing (V1.0.1)
Use the pricing panel or POST /pricing/quote. Public regional AWS bulk catalogs are downloaded on demand and cached for 24 hours in .price-cache (override SKYLOOM_PRICE_CACHE). Catalogs may be large; first lookup needs internet and can take minutes. No AWS account required. Quotes are USD only. EC2 Linux shared on-demand hourly rates can populate the first baseline resource after selecting USD; verify all other rates and enter quantity/hours yourself. EBS capacity and outbound transfer estimates are standalone; tiered transfer prices are not imported into the original linear simulator. Excludes free allowances, taxes, discounts, EBS IOPS/throughput and other charges. Missing or ambiguous catalog matches fail explicitly. Live catalog compatibility still requires validation; pricing tests use synthetic fixtures, not actual prices.



## Phase 3 — Forecast studio (V1.0.2)

1. In the economic simulation studio, select a single currency, enter the initial workload multiplier, monthly operating budget, baseline resources and proposed resources.
2. Verify unit rates and currency. AWS catalog rates are USD; no automatic exchange-rate conversion occurs. Only EC2 hourly rates can be imported into the compute-oriented resource model.
3. In **Forecast studio**, enter a unique descriptive scenario name (names may repeat across saved runs), select 3, 6, 12 or 24 months and enter monthly workload and unit-price changes. Enter proposed upfront migration cost; the baseline has zero upfront cost.
4. Add up to three more alternatives and edit their resources/upfront cost. Adding an alternative copies the proposed architecture as a starting point; review every value.
5. Click **Run & save forecast**. Review each architecture's operating cost, cumulative cost, net savings versus baseline, break-even, budget risk and sensitivity.
6. Switch the chart metric or select a month for precise values. Use Saved scenarios to open past runs and compare totals for matching currency and horizon. The displayed assumptions can differ between saved runs; opening a saved result does not overwrite the current editor.

### Calculation model
- Month 1 uses the entered initial workload multiplier W and unit rates. Month m uses W × (1 + monthly workload change/100)^(m-1).
- Fixed quantities do not scale; variable quantities scale proportionately; scaling quantities round upward. Hourly charges use each resource's quantity, billable hours and unit rate. Unit prices compound separately by the chosen monthly price change.
- Total cost = upfront cost + sum of projected operating costs. Savings = baseline total minus alternative total. The economic winner minimizes that modeled total; no capacity, latency, security or SLA constraint is modeled.
- Break-even is the first month at which cumulative net savings are nonnegative and stay nonnegative through the selected horizon. It can be absent. Break-even excludes any claim beyond that horizon.
- Budget risk score = rounded percentage of forecast months where operating cost strictly exceeds the entered budget. Low = zero estimated over-budget months; moderate = below 50% score; high = at least 50%. It is a deterministic exposure indicator, NOT a probability. Upfront cost is excluded from this operating-budget check.
- Sensitivity varies initial workload or unit price independently by the selected percentage, holding other assumptions fixed. Results are horizon totals including upfront costs. A fixed resource does not respond to workload sensitivity.
- Assumptions are user-provided and forecasts are conditional, not learned predictions or quotes. No taxes, exchange rates, discounts, tiered storage/transfer integrations, inflation beyond the entered rate change, or performance constraints are modeled.

### Forecast APIs and storage
- POST /forecasts: validate, calculate, and save a forecast (2–5 architectures).
- GET /forecasts: list 50 latest saved scenarios.
- GET /forecasts/{id}: return saved inputs/results; 404 for a missing ID.
- Existing /simulate, /history and /pricing endpoints remain unchanged.
- Forecasts are stored in a new SQLite forecasts table in the same database. Existing simulation rows are retained; data is local plaintext. Local single-user app only; do not expose publicly.

### Tests
From the root: `python -m pytest -q` (13 tests including Phase 1/2 and new forecast tests).
Frontend: `cd frontend`, `npm ci`, `npm run build`.
See UPLOAD_GUIDE.md for exact upload destinations. No AWS services are provisioned by this app.

### V1.0.2 release verification
- 13 automated backend tests passed (including original pricing and simulation tests).
- Next.js production build and TypeScript validation passed.
- Chromium local smoke test passed for legacy simulation, forecast submission, adding an alternative, chart interaction, saved-run comparison, retrieval after page reload, and mobile viewport overflow check.
- AWS pricing tests still use synthetic fixtures; live AWS catalog fetching was not exercised. Forecasts have not been calibrated against actual cloud invoices.
