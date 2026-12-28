from backend.engine import Scenario, simulate
from pydantic import ValidationError
import pytest

def test_cost():
    s=Scenario(currency='INR',growth=2,budget=100,baseline=[dict(name='fixed',quantity=1,hours=10,rate=3,behavior='fixed'),dict(name='scale',quantity=2,hours=10,rate=3,behavior='scaling')],proposed=[dict(name='variable',quantity=1,hours=10,rate=3,behavior='variable')])
    r=simulate(s)
    assert r['baseline_monthly']==150
    assert r['proposed_monthly']==60
    assert r['annual_difference']==1080
    assert r['baseline_over_budget'] and not r['proposed_over_budget']

def test_invalid():
    with pytest.raises(ValidationError): Scenario(growth=-1,budget=100,baseline=[],proposed=[])
