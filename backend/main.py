import json, sqlite3, os
from contextlib import closing
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from .engine import Scenario, simulate
app=FastAPI(title='SKYLOOM',version='1.0.2')
app.add_middleware(CORSMiddleware,allow_origins=['http://localhost:3000','http://127.0.0.1:3000'],allow_methods=['GET','POST'],allow_headers=['Content-Type'])
def db():
    conn=sqlite3.connect(os.getenv('SKYLOOM_DB','skyloom.db'))
    conn.execute('CREATE TABLE IF NOT EXISTS simulations (id INTEGER PRIMARY KEY, created TEXT DEFAULT CURRENT_TIMESTAMP, input TEXT, result TEXT)')
    conn.execute('CREATE TABLE IF NOT EXISTS forecasts (id INTEGER PRIMARY KEY, created TEXT DEFAULT CURRENT_TIMESTAMP, input TEXT NOT NULL, result TEXT NOT NULL)')
    return conn
@app.get('/health')
def health(): return {'status':'ok'}
@app.post('/simulate')
def run(s:Scenario):
    result=simulate(s)
    with closing(db()) as conn, conn:
        cur=conn.execute('INSERT INTO simulations(input,result) VALUES (?,?)',(s.model_dump_json(),json.dumps(result)))
        return {'id':cur.lastrowid,**result}
@app.get('/history')
def history():
    with closing(db()) as conn:
        return [{'id':i,'created':t,'input':json.loads(s),'result':json.loads(r)} for i,t,s,r in conn.execute('SELECT id,created,input,result FROM simulations ORDER BY id DESC LIMIT 50')]

from fastapi import HTTPException
from .pricing import QuoteRequest, quote, REGIONS
import httpx
@app.get('/pricing/regions')
def regions(): return REGIONS
@app.post('/pricing/quote')
def pricing(q:QuoteRequest):
    try: return quote(q)
    except ValueError as e: raise HTTPException(422,str(e)) from e
    except (httpx.HTTPError,OSError) as e: raise HTTPException(503,'AWS pricing catalog unavailable; retry or use manual pricing.') from e


from .forecast import ForecastRequest, forecast

@app.post('/forecasts')
def create_forecast(req: ForecastRequest):
    result = forecast(req)
    with closing(db()) as conn, conn:
        cur = conn.execute('INSERT INTO forecasts(input,result) VALUES (?,?)',
                           (req.model_dump_json(), json.dumps(result)))
        return {'id': cur.lastrowid, **result}

@app.get('/forecasts')
def list_forecasts():
    with closing(db()) as conn:
        records = []
        for i, created, raw in conn.execute('SELECT id,created,result FROM forecasts ORDER BY id DESC LIMIT 50'):
            r = json.loads(raw)
            records.append({'id': i, 'created': created, 'name': r['name'],
                            'currency': r['currency'], 'months': r['months'],
                            'monthly_budget': r['monthly_budget']})
        return records

@app.get('/forecasts/{forecast_id}')
def get_forecast(forecast_id: int):
    with closing(db()) as conn:
        row = conn.execute('SELECT created,input,result FROM forecasts WHERE id=?', (forecast_id,)).fetchone()
    if row is None:
        raise HTTPException(404, 'Forecast not found')
    return {'id': forecast_id, 'created': row[0], 'input': json.loads(row[1]), **json.loads(row[2])}
