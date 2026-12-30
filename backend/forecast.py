"""Deterministic, workload-aware scenario forecasts; no external service."""
from decimal import Decimal, ROUND_HALF_UP
from typing import Literal
from pydantic import BaseModel, Field, model_validator
from .engine import Resource, estimate, money

ZERO = Decimal(0)
ONE = Decimal(1)
HUNDRED = Decimal(100)

class Architecture(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    resources: list[Resource] = Field(min_length=1, max_length=100)
    upfront_cost: Decimal = Field(default=ZERO, ge=0, le=10**15)

class ForecastRequest(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    currency: Literal['INR', 'USD', 'EUR'] = 'INR'
    months: Literal[3, 6, 12, 24] = 12
    initial_workload: Decimal = Field(default=ONE, gt=0, le=100)
    monthly_growth_percent: Decimal = Field(default=ZERO, ge=-50, le=25)
    monthly_price_change_percent: Decimal = Field(default=ZERO, ge=-20, le=20)
    monthly_budget: Decimal = Field(gt=0, le=10**18)
    sensitivity_percent: Decimal = Field(default=Decimal(20), ge=0, le=50)
    architectures: list[Architecture] = Field(min_length=2, max_length=5)

    @model_validator(mode='after')
    def validate_names(self):
        if not self.name.strip():
            raise ValueError('Scenario name cannot be blank')
        names = [a.name.strip().casefold() for a in self.architectures]
        if not all(names) or len(set(names)) != len(names):
            raise ValueError('Architecture names must be nonblank and unique')
        if self.architectures[0].upfront_cost != 0:
            raise ValueError('Baseline upfront cost must be zero')
        return self

def project(a: Architecture, req: ForecastRequest, workload_factor=ONE, price_factor=ONE):
    cumulative = a.upfront_cost
    data = []
    workload_step = ONE + req.monthly_growth_percent / HUNDRED
    price_step = ONE + req.monthly_price_change_percent / HUNDRED
    for month in range(1, req.months + 1):
        growth = req.initial_workload * workload_step ** (month - 1) * workload_factor
        rate_factor = price_step ** (month - 1) * price_factor
        operating, _ = estimate(a.resources, growth)
        operating *= rate_factor
        cumulative += operating
        data.append((month, growth, operating, cumulative))
    return data

def risk(rows, budget):
    # Share of projected months over budget, not a statistical probability.
    over = sum(row[2] > budget for row in rows)
    score = int((Decimal(over * 100) / len(rows)).quantize(ONE, rounding=ROUND_HALF_UP))
    return {'score': score, 'months_over_budget': over,
            'level': 'low' if score == 0 else 'moderate' if score < 50 else 'high',
            'peak_monthly': money(max(row[2] for row in rows)),
            'peak_budget_gap': money(max(ZERO, max(row[2] for row in rows) - budget))}

def forecast(req: ForecastRequest):
    projections = [project(a, req) for a in req.architectures]
    base = projections[0]
    delta = req.sensitivity_percent / HUNDRED
    output = []
    for idx, (a, rows) in enumerate(zip(req.architectures, projections)):
        differences = [b[3] - r[3] for b, r in zip(base, rows)]
        # First month after which projected savings remain nonnegative through the horizon.
        sustained = next((i + 1 for i in range(len(rows))
                          if all(d >= ZERO for d in differences[i:])), None) if idx else None
        variants = {
            'workload_lower': project(a, req, workload_factor=ONE-delta),
            'workload_higher': project(a, req, workload_factor=ONE+delta),
            'price_lower': project(a, req, price_factor=ONE-delta),
            'price_higher': project(a, req, price_factor=ONE+delta),
        }
        output.append({
            'name': a.name, 'upfront_cost': money(a.upfront_cost),
            'total_operating_cost': money(sum(r[2] for r in rows)),
            'total_cost': money(rows[-1][3]),
            'savings_vs_baseline': money(differences[-1]),
            'break_even_month': sustained,
            'risk': risk(rows, req.monthly_budget),
            'sensitivity': {key: money(value[-1][3]) for key, value in variants.items()},
            'months': [{'month': m, 'workload': float(w), 'operating_cost': money(op),
                        'cumulative_cost': money(cum), 'over_budget': op > req.monthly_budget}
                       for m, w, op, cum in rows]
        })
    best_index = min(range(len(projections)), key=lambda i: projections[i][-1][3])
    return {'name': req.name, 'currency': req.currency, 'months': req.months,
            'monthly_budget': money(req.monthly_budget), 'sensitivity_percent': float(req.sensitivity_percent),
            'initial_workload': float(req.initial_workload),
            'monthly_growth_percent': float(req.monthly_growth_percent),
            'monthly_price_change_percent': float(req.monthly_price_change_percent),
            'lowest_cost_index': best_index, 'architectures': output,
            'model': 'deterministic-v1', 'limitations': 'Conditional estimates only; risk score is the share of modeled months exceeding the operating budget. No performance or capacity validation, taxes, discounts or probability model.'}
