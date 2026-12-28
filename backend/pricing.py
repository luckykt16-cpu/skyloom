"""Public AWS regional price-list lookup; no credentials required."""
import json, time, os
from pathlib import Path
from decimal import Decimal
from typing import Literal
import httpx
from pydantic import BaseModel, Field

REGIONS = ['us-east-1','us-west-2','eu-west-1','ap-south-1','ap-southeast-1']
class QuoteRequest(BaseModel):
    region: Literal['us-east-1','us-west-2','eu-west-1','ap-south-1','ap-southeast-1']
    kind: Literal['ec2','ebs','transfer']
    instance_type: str = Field(default='t3.micro', pattern=r'^[a-z0-9]+\.[a-z0-9]+$')
    volume_type: Literal['gp3','gp2'] = 'gp3'
    usage: Decimal = Field(ge=0,le=1000000000)

# Public bulk offer files can be large. Stream with a hard size limit.
def catalog(region, service):
    root=Path(os.getenv('SKYLOOM_PRICE_CACHE','.price-cache')); root.mkdir(parents=True,exist_ok=True)
    path=root/f'{service}-{region}.json'
    url=f'https://pricing.us-east-1.amazonaws.com/offers/v1.0/aws/{service}/current/{region}/index.json'
    if path.exists() and time.time()-path.stat().st_mtime<86400:
        return json.loads(path.read_bytes()),url,'cache'
    with httpx.stream('GET',url,timeout=httpx.Timeout(120,connect=15),follow_redirects=False) as response:
        response.raise_for_status(); data=bytearray()
        for chunk in response.iter_bytes():
            data.extend(chunk)
            if len(data)>350_000_000: raise ValueError('Catalog exceeds local size limit')
    parsed=json.loads(data); tmp=path.with_suffix('.tmp'); tmp.write_bytes(data); tmp.replace(path)
    return parsed,url,'live'

def matches(p,q):
    a=p.get('attributes',{}); u=a.get('usagetype','')
    if q.kind=='ec2':
        return p.get('productFamily')=='Compute Instance' and a.get('instanceType')==q.instance_type and a.get('operatingSystem')=='Linux' and a.get('tenancy')=='Shared' and a.get('preInstalledSw')=='NA' and a.get('capacitystatus')=='Used' and a.get('operation')=='RunInstances' and 'BoxUsage' in u
    if q.kind=='ebs':
        return p.get('productFamily')=='Storage' and u.endswith('EBS:VolumeUsage.'+q.volume_type)
    return a.get('transferType')=='AWS Outbound' and a.get('fromRegionCode')==q.region and a.get('toLocation')=='External' and 'DataTransfer-Out-Bytes' in u

def calculate(q,data):
    expected={'ec2':'Hrs','ebs':'GB-Mo','transfer':'GB'}[q.kind]; candidates=[]
    for sku,p in data.get('products',{}).items():
        if not matches(p,q): continue
        for term in data.get('terms',{}).get('OnDemand',{}).get(sku,{}).values():
            dims=[]
            for d in term.get('priceDimensions',{}).values():
                if d.get('unit')!=expected or 'USD' not in d.get('pricePerUnit',{}): continue
                dims.append((Decimal(d['beginRange']),Decimal(d['endRange']) if d['endRange']!='Inf' else Decimal('Infinity'),Decimal(d['pricePerUnit']['USD'])))
            if dims: candidates.append((sku,sorted(dims)))
    if len(candidates)!=1: raise ValueError(f'Expected one matching offer; found {len(candidates)}. Use manual pricing if unavailable.')
    sku,tiers=candidates[0]; cost=Decimal(0); covered=Decimal(0)
    for start,end,rate in tiers:
        units=max(Decimal(0),min(q.usage,end)-start); cost+=units*rate; covered+=units
    if covered!=q.usage: raise ValueError('Price tiers do not cover requested usage')
    return {'sku':sku,'currency':'USD','unit':expected,'usage':str(q.usage),'estimated_cost':str(cost.quantize(Decimal('.01'))),'unit_rate':str(tiers[0][2]) if len(tiers)==1 else None,'tiers':[{'start':str(a),'end':str(b),'rate':str(c)} for a,b,c in tiers]}

def quote(q):
    data,url,source=catalog(q.region,'AWSDataTransfer' if q.kind=='transfer' else 'AmazonEC2')
    return {**calculate(q,data),'source_url':url,'source':source,'publication_date':data.get('publicationDate'),'region':q.region,'kind':q.kind,'limitations':'Public on-demand list prices only; excludes discounts, taxes, free allowances and extra charges.'}
