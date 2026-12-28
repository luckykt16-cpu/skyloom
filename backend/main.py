import json, sqlite3, os
from contextlib import closing
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from .engine import Scenario, simulate
app=FastAPI(title='SKYLOOM',version='1.0.0')
app.add_middleware(CORSMiddleware,allow_origins=['http://localhost:3000','http://127.0.0.1:3000'],allow_methods=['GET','POST'],allow_headers=['Content-Type'])
def db():
    conn=sqlite3.connect(os.getenv('SKYLOOM_DB','skyloom.db'))
    conn.execute('CREATE TABLE IF NOT EXISTS simulations (id INTEGER PRIMARY KEY, created TEXT DEFAULT CURRENT_TIMESTAMP, input TEXT, result TEXT)')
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
