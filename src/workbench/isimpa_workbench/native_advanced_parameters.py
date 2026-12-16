"""Native GAP directional channels and calibrated source references.

Channel order follows SPPS ReportManager::SaveRecpAcousticParamsAdvance, not the historical
GUI's swapped LF/LFC labels. The second decimal header is response duration.
"""
import math
from .contracts import ValidationError
from .results import read_gabe


def read(path):
    table=read_gabe(path);cols=table.columns
    if not cols or len(cols[0].values)!=8 or any(type(v) is not int for v in cols[0].values):raise ValidationError('Unsupported native GAP integer index header')
    header=list(cols[0].values);count,stride,steps=header[5],header[6],header[7]
    if header[:5]!=[1,2,3,4,5] or stride!=3 or not 1<=count<=100 or not 1<=steps<=1_000_000 or len(cols)!=5+count*stride:raise ValidationError('Unsupported native GAP column layout or dimensions')
    params=cols[header[0]].values
    if len(params)!=2 or any(type(v) not in (int,float) or not math.isfinite(v) or v<=0 for v in params):raise ValidationError('Invalid native GAP time step/duration')
    dt,duration=map(float,params)
    if not math.isclose(duration,steps*dt,rel_tol=1e-5,abs_tol=1e-8):raise ValidationError('Native GAP duration does not match the recorded time bins')
    frequencies=cols[header[2]].values;source=cols[header[1]].values;noise=cols[header[3]].values;channels={}
    if any(len(v)!=count for v in (frequencies,source,noise)) or any(type(v) is not int or v<=0 for v in frequencies) or len(set(frequencies))!=count:raise ValidationError('Invalid native GAP source, frequency or background-noise dimensions')
    if any(type(v) not in (int,float) or not math.isfinite(v) or v<0 for v in source) or any(type(v) not in (int,float) or not math.isfinite(v) for v in noise):raise ValidationError('Invalid native GAP source/noise metadata')
    for band in range(count):
        series=[list(cols[header[4]+band*stride+i].values) for i in range(3)]
        if any(len(s)!=steps or any(type(v) not in (int,float) or v<0 or not math.isfinite(v) for v in s) for s in series):raise ValidationError('Invalid native GAP energy channels')
        if any(squared>absolute+max(1e-12,total*1e-5) or absolute>total+max(1e-12,total*1e-5) for total,squared,absolute in zip(*series)):raise ValidationError('Native lateral channel ordering/bounds are inconsistent')
        channels[int(frequencies[band])]={'energy':series[0],'cosSquared':series[1],'absoluteCos':series[2],'sourceRhoC':float(source[band]),'backgroundDb':float(noise[band])}
    return {'step':dt,'duration':duration,'channels':channels,'steps':steps}


def metrics(data,bands,start_ms=5,end_ms=80):
    if not (0<=start_ms<end_ms and end_ms<=10000):raise ValidationError('Use increasing lateral-energy limits from 0 to 10,000 ms')
    dt=data['step'];selected=[data['channels'][int(b['nominalHz'])] for b in bands if int(b['nominalHz']) in data['channels']]
    if len(selected)!=len(bands):raise ValidationError('The selected lateral band was not captured')
    summed=lambda key:[sum(c[key][i] for c in selected) for i in range(data['steps'])]
    energy=summed('energy');lf=summed('cosSquared');lfc=summed('absoluteCos');positive=[i for i,v in enumerate(energy) if v>0];first=positive[0]*dt if positive else 0;duration=len(energy)*dt;total=sum(energy);tail=sum(energy[-max(3,len(energy)//10):]);truncated=total>0 and tail/total>.01
    def integral(values,start,end):return sum(v*max(0,min((i+1)*dt,first+end)-max(i*dt,first+start))/dt for i,v in enumerate(values))
    result=[]
    def add(key,label,unit,value,reason=None):result.append({'id':key,'label':label,'unit':unit,'value':value,'status':'unavailable' if value is None else 'caution' if dt>.005 else 'available','reason':reason,'fitStartS':None,'fitEndS':None,'rSquared':None})
    denominator=integral(energy,0,end_ms/1000);ok=bool(positive and denominator>0 and duration-first>=end_ms/1000 and dt<=.02)
    for key,label,series in [('lf','LF',lf),('lfc','LFC',lfc)]:add(key,label+f' {start_ms:g}–{end_ms:g} ms','%',100*integral(series,start_ms/1000,end_ms/1000)/denominator if ok else None,'Native recorded lateral projection; bin-overlap integration.' if ok else 'Insufficient captured directional early-energy support.')
    reference=sum(c['sourceRhoC'] for c in selected)/(4*math.pi*100)
    for key,label,series,start in [('g','Strength G',energy,0),('lg','Late lateral level LG',lf,.08)]:
        value=integral(series,start,duration-first);valid=reference>0 and value>0 and not truncated
        add(key,label,'dB',10*math.log10(value/reference) if valid else None,'Native source ρcW/(4π·10² m²) reference.' if valid else 'A complete captured tail and positive matching source reference are required.')
    return result
