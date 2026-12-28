from decimal import Decimal, ROUND_HALF_UP
from math import ceil
from pydantic import BaseModel, Field
from typing import Literal

class Resource(BaseModel):
    name: str = Field(min_length=1,max_length=100)
    quantity: int = Field(ge=0,le=1000000)
    hours: Decimal = Field(ge=0,le=744)
    rate: Decimal = Field(ge=0,le=1000000)
    behavior: Literal['fixed','variable','scaling']

class Scenario(BaseModel):
    currency: Literal['INR','USD','EUR'] = 'INR'
    growth: Decimal = Field(gt=0,le=100)
    budget: Decimal = Field(gt=0)
    baseline: list[Resource] = Field(min_length=1,max_length=100)
    proposed: list[Resource] = Field(min_length=1,max_length=100)

def money(n):
    return float(n.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP))

def estimate(resources, growth):
    rows=[]
    total=Decimal(0)
    for r in resources:
        units=Decimal(r.quantity)
        if r.behavior=='variable': units*=growth
        elif r.behavior=='scaling': units=Decimal(ceil(units*growth))
        cost=units*r.hours*r.rate
        total+=cost
        rows.append({'name':r.name,'effective_quantity':float(units),'monthly':money(cost)})
    return total,rows

def simulate(s):
    a,ar=estimate(s.baseline,s.growth); b,br=estimate(s.proposed,s.growth)
    return {'currency':s.currency,'baseline_monthly':money(a),'proposed_monthly':money(b),'annual_difference':money((a-b)*12),'baseline_over_budget':a>s.budget,'proposed_over_budget':b>s.budget,'baseline_resources':ar,'proposed_resources':br}
