'use client';
import {useEffect, useState, type FormEvent} from 'react';

export type ResourceInput={name:string;quantity:string;hours:string;rate:string;behavior:string};
type Extra={id:number;name:string;upfront:string;resources:ResourceInput[]};
type Month={month:number;workload:number;operating_cost:number;cumulative_cost:number;over_budget:boolean};
type ArchitectureResult={name:string;upfront_cost:number;total_operating_cost:number;total_cost:number;savings_vs_baseline:number;break_even_month:number|null;risk:{score:number;months_over_budget:number;level:string;peak_monthly:number;peak_budget_gap:number};sensitivity:{workload_lower:number;workload_higher:number;price_lower:number;price_higher:number};months:Month[]};
type ForecastResult={id:number;name:string;currency:string;months:number;monthly_budget:number;initial_workload:number;monthly_growth_percent:number;monthly_price_change_percent:number;sensitivity_percent:number;lowest_cost_index:number;architectures:ArchitectureResult[];limitations:string};
type Saved={id:number;name:string;created:string;currency:string;months:number;monthly_budget:number};
type Props={baseline:ResourceInput[];proposed:ResourceInput[];currency:string;growth:string;budget:string};
const api=process.env.NEXT_PUBLIC_API_URL||'http://localhost:8000';
const palette=['#9baabd','#8bcfc8','#f1bc79','#b9a4f6','#ed96a7'];
const blank=():ResourceInput=>({name:'',quantity:'',hours:'',rate:'',behavior:'fixed'});
const money=(value:number,currency:string)=>new Intl.NumberFormat('en',{style:'currency',currency}).format(value);
async function request<T>(path:string,options?:RequestInit):Promise<T>{
 const response=await fetch(api+path,options);
 if(!response.ok){
  const e=await response.json().catch(()=>null);
  const detail=typeof e?.detail==='string'?e.detail:Array.isArray(e?.detail)?e.detail.map((x:{loc:unknown[];msg:string})=>x.loc.join('.')+': '+x.msg).join('; '):'Request failed ('+response.status+')';
  throw new Error(detail);
 }
 return response.json();
}
function ResourceEditor({resources,onChange}:{resources:ResourceInput[];onChange:(r:ResourceInput[])=>void}){
 return <div>{resources.map((r,i)=><div className="forecast-resource" key={i}>
  <label>Resource name<input required maxLength={100} value={r.name} onChange={e=>onChange(resources.map((x,j)=>j===i?{...x,name:e.target.value}:x))}/></label>
  {(['quantity','hours','rate'] as const).map(key=><label key={key}>{key==='quantity'?'Quantity':key==='hours'?'Hours / month':'Unit price'}<input type="number" required min="0" max={key==='hours'?744:1000000} step={key==='quantity'?'1':'any'} value={r[key]} onChange={e=>onChange(resources.map((x,j)=>j===i?{...x,[key]:e.target.value}:x))}/></label>)}
  <label>Cost behavior<select value={r.behavior} onChange={e=>onChange(resources.map((x,j)=>j===i?{...x,behavior:e.target.value}:x))}><option>fixed</option><option>variable</option><option>scaling</option></select></label>
  <button type="button" disabled={resources.length===1} onClick={()=>onChange(resources.filter((_,j)=>i!==j))}>Remove</button>
 </div>)}<button type="button" disabled={resources.length>=100} onClick={()=>onChange([...resources,blank()])}>+ Add resource</button></div>;
}

function Results({result}:{result:ForecastResult}){
 const [metric,M]=useState<'operating_cost'|'cumulative_cost'>('operating_cost');
 const [month,Month]=useState(1);
 const selected=Math.min(month,result.months);
 const f=(v:number)=>money(v,result.currency);
 const peak=Math.max(1,...result.architectures.flatMap(a=>a.months.map(m=>m[metric])),metric==='operating_cost'?result.monthly_budget:0);
 const best=result.architectures[result.lowest_cost_index];
 return <div className="forecast-results">
  <h2>{result.name} · {result.months}-month forecast</h2>
  <p>Initial workload {result.initial_workload}× · Monthly workload change {result.monthly_growth_percent}% · Monthly price change {result.monthly_price_change_percent}% · Operating budget {f(result.monthly_budget)}</p>
  <div className="forecast-highlight"><div><small>Lowest modeled total cost</small><h3>{best.name}</h3></div><strong>{f(best.total_cost)}</strong></div>
  <div className="forecast-chart-head"><h3>Projected cost by month</h3><label>Chart measure<select value={metric} onChange={e=>M(e.target.value as typeof metric)}><option value="operating_cost">Monthly operating cost</option><option value="cumulative_cost">Cumulative cost incl. upfront</option></select></label></div>
  <div className="forecast-legend">{result.architectures.map((a,i)=><span key={i}><i style={{background:palette[i]}}/>{a.name}</span>)}{metric==='operating_cost'&&<span><i className="budget-key"/>Budget: {f(result.monthly_budget)}</span>}</div>
  <div className="forecast-chart-scroll"><div className="forecast-chart" style={{minWidth:Math.max(420,result.months*(result.architectures.length*11+15))}}>
    {metric==='operating_cost'&&<div className="budget-line" style={{bottom:result.monthly_budget/peak*100+'%'}}/>}
    {Array.from({length:result.months},(_,m)=><button type="button" className={'month-group '+(selected===m+1?'month-active':'')} key={m} onClick={()=>Month(m+1)} aria-label={'Show month '+(m+1)} aria-pressed={selected===m+1}><div className="month-bars">{result.architectures.map((a,i)=><span key={i} title={a.name+': '+f(a.months[m][metric])} style={{height:a.months[m][metric]/peak*100+'%',background:palette[i]}}/>)}</div><small>{m+1}</small></button>)}
  </div></div>
  <div className="forecast-month"><label>Inspect month<select value={selected} onChange={e=>Month(Number(e.target.value))}>{Array.from({length:result.months},(_,i)=><option key={i} value={i+1}>{i+1}</option>)}</select></label><div className="forecast-month-values">{result.architectures.map(a=><div key={a.name}><small>{a.name}</small><strong>{f(a.months[selected-1][metric])}</strong><small>{a.months[selected-1].workload.toFixed(2)}× workload{metric==='operating_cost'&&a.months[selected-1].over_budget?' · Over budget':''}</small></div>)}</div></div>
  <h3>Architecture comparison</h3>
  <div className="forecast-table"><table><thead><tr><th>Architecture</th><th>Upfront</th><th>Operating total</th><th>Total cost</th><th>Net savings vs baseline</th><th>Break-even month</th><th>Budget risk</th></tr></thead><tbody>{result.architectures.map((a,i)=><tr key={a.name}><th>{a.name}</th><td>{f(a.upfront_cost)}</td><td>{f(a.total_operating_cost)}</td><td>{f(a.total_cost)}</td><td>{i===0?'—':f(a.savings_vs_baseline)}</td><td>{i===0?'—':a.break_even_month===null?'Not reached':a.break_even_month}</td><td><span className={'risk-'+a.risk.level}>{a.risk.score}%</span><small>{a.risk.months_over_budget}/{result.months} months</small><small>Peak overrun: {f(a.risk.peak_budget_gap)}</small></td></tr>)}</tbody></table></div>
  <p>Break-even is the first month where cumulative savings stay nonnegative through the modeled horizon; migration cost is included in total cost, but not the monthly operating budget.</p>
  <h3>Sensitivity · ±{result.sensitivity_percent}%</h3>
  <div className="forecast-table"><table><thead><tr><th>Architecture</th><th>Lower workload</th><th>Higher workload</th><th>Lower unit price</th><th>Higher unit price</th></tr></thead><tbody>{result.architectures.map(a=><tr key={a.name}><th>{a.name}</th><td>{f(a.sensitivity.workload_lower)}</td><td>{f(a.sensitivity.workload_higher)}</td><td>{f(a.sensitivity.price_lower)}</td><td>{f(a.sensitivity.price_higher)}</td></tr>)}</tbody></table></div>
  <p>Each sensitivity case changes one assumption independently and shows total cost, including upfront costs. {result.limitations}</p>
 </div>;
}

export default function ForecastStudio({baseline,proposed,currency,growth,budget}:Props){
 const [scenario,N]=useState(''),[horizon,H]=useState('12'),[growthPct,G]=useState('0'),[pricePct,P]=useState('0'),[sensitivity,S]=useState('20'),[migration,C]=useState('0');
 const [extra,X]=useState<Extra[]>([]),[nextId,ID]=useState(1),[result,R]=useState<ForecastResult|null>(null),[comparison,Q]=useState<ForecastResult|null>(null),[saved,V]=useState<Saved[]>([]),[selected,J]=useState(''),[busy,B]=useState(false),[error,E]=useState(''),[historyError,HE]=useState('');
 async function refresh(){try{V(await request<Saved[]>('/forecasts'));HE('')}catch(e){HE(String(e))}}
 useEffect(()=>{void refresh()},[]);
 function update(id:number,patch:Partial<Extra>){X(items=>items.map(a=>a.id===id?{...a,...patch}:a))}
 async function run(e:FormEvent<HTMLFormElement>){
  e.preventDefault();B(true);E('');
  try{
   const req={name:scenario,currency,months:Number(horizon),initial_workload:growth,monthly_budget:budget,monthly_growth_percent:growthPct,monthly_price_change_percent:pricePct,sensitivity_percent:sensitivity,architectures:[{name:'Baseline',resources:baseline,upfront_cost:0},{name:'Proposed',resources:proposed,upfront_cost:migration},...extra.map(a=>({name:a.name,resources:a.resources,upfront_cost:a.upfront}))]};
   const newResult=await request<ForecastResult>('/forecasts',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(req)});
   R(newResult);Q(null);J('');await refresh();
  }catch(e){E(String(e))}finally{B(false)}
 }
 async function openSaved(compare:boolean){
  if(!selected)return;
  B(true);E('');
  try{
   const item=await request<ForecastResult>('/forecasts/'+selected);
   if(compare)Q(item);else{R(item);Q(null)}
  }catch(e){E(String(e))}finally{B(false)}
 }
 return <section className="forecast-studio" id="forecasts">
  <h2>Forecast studio</h2><p>Use the baseline, proposed architecture, currency, workload multiplier and monthly budget entered above. Add optional alternatives and a one-time migration cost.</p>
  <form onSubmit={run}>
   <div className="forecast-form"><label>Scenario name<input required maxLength={100} value={scenario} onChange={e=>N(e.target.value)} placeholder="e.g. Capacity expansion"/></label>
    <label>Forecast horizon<select value={horizon} onChange={e=>H(e.target.value)}>{[3,6,12,24].map(n=><option key={n} value={n}>{n} months</option>)}</select></label>
    <label>Monthly workload change (%)<input required type="number" min="-50" max="25" step="any" value={growthPct} onChange={e=>G(e.target.value)}/></label>
    <label>Monthly unit price change (%)<input required type="number" min="-20" max="20" step="any" value={pricePct} onChange={e=>P(e.target.value)}/></label>
    <label>Proposed migration cost ({currency})<input required type="number" min="0" max="1000000000000000" step="any" value={migration} onChange={e=>C(e.target.value)}/></label>
    <label>Sensitivity variation (%)<input required type="number" min="0" max="50" step="any" value={sensitivity} onChange={e=>S(e.target.value)}/></label>
   </div>
   {extra.map(a=><div className="forecast-extra" key={a.id}><div className="forecast-form"><label>Alternative name<input required maxLength={80} value={a.name} onChange={e=>update(a.id,{name:e.target.value})}/></label><label>Upfront cost ({currency})<input required type="number" min="0" max="1000000000000000" step="any" value={a.upfront} onChange={e=>update(a.id,{upfront:e.target.value})}/></label><button type="button" onClick={()=>X(items=>items.filter(x=>x.id!==a.id))}>Remove architecture</button></div><ResourceEditor resources={a.resources} onChange={resources=>update(a.id,{resources})}/></div>)}
   <div className="forecast-actions"><button type="button" disabled={extra.length>=3} onClick={()=>{X(items=>[...items,{id:nextId,name:'Alternative '+nextId,upfront:'0',resources:proposed.map(r=>({...r}))}]);ID(n=>n+1)}}>+ Add alternative</button><button className="primary" disabled={busy}>{busy?'Working…':'Run & save forecast'}</button></div>
  </form>
  {error&&<p role="alert" className="forecast-error">{error}</p>}
  {result&&<Results key={result.id} result={result}/>}
  <div className="forecast-history"><h3>Saved scenarios</h3><p>Up to 50 recent runs appear here, stored locally.</p>{historyError&&<p role="alert">{historyError}</p>}
   <label>Choose a saved scenario<select value={selected} onChange={e=>J(e.target.value)}><option value="">Select a scenario</option>{saved.map(a=><option key={a.id} value={a.id}>{a.name} · {a.months}mo · {a.currency} · #{a.id}</option>)}</select></label>
   <div className="forecast-actions"><button type="button" onClick={()=>void refresh()} disabled={busy}>Refresh</button><button type="button" onClick={()=>void openSaved(false)} disabled={busy||!selected}>Open forecast</button><button type="button" onClick={()=>void openSaved(true)} disabled={busy||!selected||!result||Number(selected)===result.id}>Compare to displayed forecast</button></div>
   {result&&comparison&&<div><h3>Saved scenario comparison</h3>{result.currency!==comparison.currency||result.months!==comparison.months?<p>Choose forecasts with the same currency and horizon to compare total costs.</p>:<><div className="forecast-table"><table><thead><tr><th>Scenario</th><th>Lowest-cost architecture</th><th>Total cost</th><th>Budget</th><th>Initial workload</th><th>Monthly growth</th><th>Monthly price change</th></tr></thead><tbody>{[result,comparison].map(a=><tr key={a.id}><th>{a.name} (#{a.id})</th><td>{a.architectures[a.lowest_cost_index].name}</td><td>{money(a.architectures[a.lowest_cost_index].total_cost,a.currency)}</td><td>{money(a.monthly_budget,a.currency)}</td><td>{a.initial_workload}×</td><td>{a.monthly_growth_percent}%</td><td>{a.monthly_price_change_percent}%</td></tr>)}</tbody></table></div><p>Difference (compared minus displayed): {money(comparison.architectures[comparison.lowest_cost_index].total_cost-result.architectures[result.lowest_cost_index].total_cost,result.currency)}. Different assumptions and architectures can affect this difference.</p></>}</div>}
  </div>
 </section>;
}
