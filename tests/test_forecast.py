import os
import sqlite3
import tempfile
import unittest
from decimal import Decimal
from unittest.mock import patch
from fastapi.testclient import TestClient
from pydantic import ValidationError
from backend.forecast import ForecastRequest, forecast
from backend.main import app

def resource(rate='1', behavior='variable', quantity=1):
    return dict(name='compute',quantity=quantity,hours=100,rate=rate,behavior=behavior)

def payload(**changes):
    return dict(name='Expansion',currency='USD',months=3,initial_workload=1,
                monthly_growth_percent=10,monthly_price_change_percent=0,
                monthly_budget=110,sensitivity_percent=20,
                architectures=[dict(name='Baseline',resources=[resource()]),
                               dict(name='Proposed',resources=[resource('.5')],upfront_cost=100)],
                **{}) | changes

def model(**changes):
    return forecast(ForecastRequest(**payload(**changes)))

class ForecastTests(unittest.TestCase):
    def test_compounding_budget_and_break_even(self):
        r=model()
        a,b=r['architectures']
        self.assertEqual([m['operating_cost'] for m in a['months']],[100,110,121])
        self.assertEqual(a['total_cost'],331)
        self.assertEqual(b['total_cost'],265.5)
        self.assertEqual(b['savings_vs_baseline'],65.5)
        self.assertEqual(b['break_even_month'],2)
        self.assertEqual(a['risk']['months_over_budget'],1)
        self.assertEqual(a['risk']['score'],33)
        self.assertEqual(a['risk']['peak_budget_gap'],11)
        self.assertEqual(r['lowest_cost_index'],1)

    def test_sensitivity_separate_and_upfront_unchanged(self):
        b=model()['architectures'][1]
        self.assertEqual(b['sensitivity']['workload_lower'],232.4)
        self.assertEqual(b['sensitivity']['workload_higher'],298.6)
        self.assertEqual(b['sensitivity']['price_lower'],232.4)
        self.assertEqual(b['sensitivity']['price_higher'],298.6)

    def test_fixed_scaling_and_price_growth(self):
        a=model(monthly_growth_percent=10,monthly_price_change_percent=10,
                architectures=[dict(name='Baseline',resources=[resource(behavior='fixed'),resource(behavior='scaling')]),
                               dict(name='Alt',resources=[resource()])])['architectures'][0]
        self.assertEqual([m['operating_cost'] for m in a['months']],[200,330,363])
        self.assertEqual(a['sensitivity']['workload_lower'],a['total_cost']-121-110)

    def test_all_horizons_and_extra_architecture(self):
        for months in [3,6,12,24]:
            r=model(months=months,architectures=payload()['architectures']+[dict(name='Third',resources=[resource('.1')])])
            self.assertEqual(len(r['architectures']),3)
            self.assertEqual(len(r['architectures'][0]['months']),months)
            self.assertEqual(r['lowest_cost_index'],2)

    def test_no_break_even_and_declining_workload(self):
        a=model(monthly_growth_percent=-50,architectures=[dict(name='Baseline',resources=[resource()]),dict(name='Alt',resources=[resource('.5')],upfront_cost=1000)])
        self.assertEqual([x['operating_cost'] for x in a['architectures'][0]['months']],[100,50,25])
        self.assertIsNone(a['architectures'][1]['break_even_month'])
        self.assertEqual(a['lowest_cost_index'],0)

    def test_break_even_must_be_sustained(self):
        # Alt starts cheaper, then grows past a fixed baseline.
        a=model(monthly_growth_percent=25,architectures=[dict(name='Baseline',resources=[resource(behavior='fixed')]),dict(name='Alt',resources=[resource('.9')])])
        self.assertLess(a['architectures'][1]['savings_vs_baseline'],0)
        self.assertIsNone(a['architectures'][1]['break_even_month'])

    def test_zero_sensitivity_and_budget_equality(self):
        r=model(monthly_growth_percent=0,monthly_budget=100,sensitivity_percent=0)['architectures'][0]
        self.assertEqual(r['risk']['score'],0)
        self.assertTrue(all(v==r['total_cost'] for v in r['sensitivity'].values()))

    def test_validation(self):
        for bad in [dict(months=5),dict(monthly_growth_percent=26),dict(monthly_budget=0),
                    dict(sensitivity_percent=51),dict(name='  '),
                    dict(architectures=[dict(name='base',resources=[resource()],upfront_cost=1),dict(name='alt',resources=[resource()])]),
                    dict(architectures=[dict(name='same',resources=[resource()]),dict(name='Same ',resources=[resource()])])]:
            with self.subTest(bad=bad), self.assertRaises(ValidationError):
                ForecastRequest(**payload(**bad))

class ApiTests(unittest.TestCase):
    def test_forecast_persistence_and_existing_simulation_compatibility(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=os.path.join(tmp,'db.sqlite')
            # Start with the original Phase 1 table.
            with sqlite3.connect(path) as conn:
                conn.execute('CREATE TABLE simulations (id INTEGER PRIMARY KEY, created TEXT DEFAULT CURRENT_TIMESTAMP, input TEXT, result TEXT)')
                conn.execute("INSERT INTO simulations(input,result) VALUES ('{}','{}')")
            with patch.dict(os.environ,{'SKYLOOM_DB':path}), TestClient(app) as client:
                self.assertEqual(client.get('/health').status_code,200)
                self.assertEqual(len(client.get('/history').json()),1)
                first=client.post('/forecasts',json=payload())
                self.assertEqual(first.status_code,200,first.text)
                first=first.json()
                second=client.post('/forecasts',json=payload(name='Other')).json()
                self.assertEqual(len(client.get('/forecasts').json()),2)
                self.assertEqual(client.get('/forecasts').json()[0]['id'],second['id'])
                stored=client.get('/forecasts/'+str(first['id'])).json()
                self.assertEqual(stored['input']['name'],'Expansion')
                self.assertEqual(stored['architectures'],first['architectures'])
                self.assertEqual(client.get('/forecasts/999').status_code,404)
                self.assertEqual(client.post('/forecasts',json=payload(months=7)).status_code,422)
                original=client.post('/simulate',json=dict(currency='USD',growth=1,budget=100,baseline=[resource()],proposed=[resource('.5')]))
                self.assertEqual(original.status_code,200)
                self.assertEqual(original.json()['baseline_monthly'],100)
                self.assertEqual(len(client.get('/history').json()),2)
                self.assertEqual(len(client.get('/pricing/regions').json()),5)

if __name__=='__main__':
    unittest.main()
