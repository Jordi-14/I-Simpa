"""Energy-bin postprocessing with explicit finite-window and fit-quality guards.

Fit intervals follow the room parameter definitions in NF EN ISO 3382-1.
The quality heuristics here are conservative software guards, not certification.
"""
import math
from .contracts import ValidationError

P0_SQUARED = (20e-6)**2


def analyse(values, dt, mode='unknown', direct=False, options=None):
    options = {} if options is None else options
    if not isinstance(options,dict) or 'stageReference' in options and type(options['stageReference']) is not bool:
        raise ValidationError('Use a settings object and an explicit boolean stage-reference declaration')
    if not isinstance(options.get('rtIntervalsDb',[]),list):raise ValidationError('RT intervals must be a list')
    if not math.isfinite(dt) or dt <= 0 or any(v is not None and (not math.isfinite(v) or v < 0) for v in values):
        raise ValidationError('Acoustic parameters require nonnegative energy bins and a positive finite time step')
    if set(options) - {'clarityMs','definitionMs','rtIntervalsDb','stageReference','strengthReferencePa2'}:
        raise ValidationError('Unknown acoustic post-processing setting')
    for key in ('clarityMs','definitionMs'):
        if not isinstance(options.get(key, []), list) or len(options.get(key, [])) > 20 or any(type(v) not in (int,float) or not math.isfinite(v) or not 1 <= v <= 10000 for v in options.get(key, [])):
            raise ValidationError('Energy windows must be between 1 and 10,000 ms')
    custom_fits = []
    for interval in options.get('rtIntervalsDb', []):
        if not isinstance(interval,(list,tuple)) or len(interval) != 2 or any(type(v) not in (int,float) or not math.isfinite(v) for v in interval) or not -100 <= interval[1] < interval[0] <= 0:
            raise ValidationError('RT intervals require decreasing finite levels from 0 to −100 dB')
        top, bottom = interval
        custom_fits.append((f'rt_{abs(top):g}_{abs(bottom):g}',f'RT {top:g}…{bottom:g} dB',top,bottom))
    if len(custom_fits) > 20:
        raise ValidationError('Use at most 20 custom fitting intervals')
    n = len(values); duration = n*dt
    good = [i for i,v in enumerate(values) if v is not None and v>0]
    warnings = []; metrics = []
    def metric(key,label,unit,value=None,reason=None,fit=None,caution=False):
        metrics.append(dict(id=key,label=label,unit=unit,value=value,
                            status='unavailable' if value is None else 'caution' if caution else 'available',
                            reason=reason,fitStartS=fit[0] if fit else None,
                            fitEndS=fit[1] if fit else None,rSquared=fit[2] if fit else None))
    missing = any(v is None for v in values)
    total = sum(v for v in values if v is not None)
    edc = [None]*n; acc = 0.
    if not missing and total>0:
        for i in range(n-1,-1,-1):
            acc += values[i]
            edc[i] = 10*math.log10(acc/total) if acc>0 else None
    first = good[0]*dt if good else None;last = good[-1]*dt if good else None
    if mode=='Random': warnings.append('Random mode: late empty bins mean no sampled arrivals, not physical silence. Check particle-count convergence.')
    if missing:warnings.append('Missing samples prevent energy integration and decay fitting.')
    truncated = total>0 and sum(v for v in values[max(0,n-max(3,n//10)):] if v is not None)/total>0.01
    if truncated:warnings.append('More than 1% of recorded energy lies in the final 10% of the window; increase duration before accepting decay/clarity results.')
    metric('total_spl','Total SPL','dB re 20 µPa',10*math.log10(total/P0_SQUARED) if total>0 and not missing else None,
           'Captured-window sum of native Pa² bin contributions; may underestimate a truncated response.' if truncated else 'Sum of native Pa² bin contributions; no extra time-step multiplier.',caution=truncated)
    for key,label,top,bottom in [('edt','EDT',0,-10),('t20','T20',-5,-25),('t30','T30',-5,-35), *custom_fits]:
        reason = None;fit = None;value = None
        indexes = [i for i,v in enumerate(edc) if v is not None and bottom<=v<=top and (not good or i>=good[0])]
        if missing or not total:reason='No complete positive-energy response.'
        elif truncated:reason='Captured response is still decaying at the end of the window.'
        elif len(indexes)<8:reason='Fewer than eight samples in the fitting interval; use a smaller time step or a longer decay.'
        elif len(good)<12 or edc[good[-min(10,len(good))]]>bottom-10:
            reason='Insufficient sampled decay beyond the fitting interval (10 dB tail margin required).'
        elif sum(values[i]>0 for i in indexes)/len(indexes)<.8:
            reason='Too many empty arrival bins in the fitting interval; increase particle count or use Energetic mode.'
        else:
            xs=[i*dt for i in indexes];ys=[edc[i] for i in indexes];xm=sum(xs)/len(xs);ym=sum(ys)/len(ys)
            xx=sum((x-xm)**2 for x in xs);yy=sum((y-ym)**2 for y in ys)
            slope=sum((x-xm)*(y-ym) for x,y in zip(xs,ys))/xx if xx else 0
            residual=sum((y-(ym+slope*(x-xm)))**2 for x,y in zip(xs,ys));r2=1-residual/yy if yy else 0
            fit=(xs[0],xs[-1],r2)
            if slope>=0 or r2<.98:reason='Decay is not sufficiently linear in the fitting interval (R² < 0.98).'
            else:value=-60/slope
        metric(key,label,'s',value,reason,fit,caution=value is not None and (mode=='Random' or fit[2]<.995))
    custom_clarity=[(f'c_{v:g}',f'C{v:g}',v/1000) for v in dict.fromkeys(options.get('clarityMs',[])) if v not in (50,80)]
    for key,label,bound in [('c50','C50',.05),('c80','C80',.08), *custom_clarity]:
        reason=None;value=None
        if missing or not good:reason='No complete positive-energy response.'
        elif dt>bound/5:reason='Time step is too coarse for this early-energy interval.'
        elif duration-first<bound+dt or truncated:reason='Insufficient captured late response.'
        else:
            early=sum(v*max(0,min(1,(first+bound-i*dt)/dt)) for i,v in enumerate(values))
            late=total-early
            if early<=0 or late<=0:reason='Both early and late energy are required.'
            else:value=10*math.log10(early/late)
        metric(key,label,'dB',value,reason,caution=value is not None and mode=='Random')
    for key,label,bound in [('d50','D50',.05),('ts','Centre time',None),('stearly','STearly',.1)]:
        value=None;reason=None;unit='%' if key=='d50' else 's' if key=='ts' else 'dB'
        if missing or not good:reason='No complete positive-energy response.'
        elif truncated:reason='Captured response is still decaying at the end of the window.'
        elif key=='d50' and (dt>.01 or duration-first<.05+dt):reason='Insufficient time resolution or captured extent for the 50 ms interval.'
        elif key=='d50':
            value=100*sum(v*max(0,min(1,(first+.05-i*dt)/dt)) for i,v in enumerate(values))/total
        elif key=='ts':value=sum(max(0,(i+.5)*dt-first)*v for i,v in enumerate(values))/total
        else:
            if not options.get('stageReference'):
                reason='STearly requires a qualified stage source/receiver reference configuration; no automatic value is inferred.'
            elif dt>.002 or duration-first<.1+dt:
                reason='Stage support needs at least 100 ms of response and a time step no greater than 2 ms.'
            else:
                def integral(start,end):
                    return sum(v*max(0,min((i+1)*dt,first+end)-max(i*dt,first+start))/dt for i,v in enumerate(values))
                reference=integral(0,.01);reflected=integral(.02,.1)
                if reference>0 and reflected>0:value=10*math.log10(reflected/reference)
                else:reason='Positive reference energy in 0–10 ms and reflected energy in 20–100 ms are required.'
                warnings.append('STearly uses the user-declared stage reference geometry; this declaration is not a measurement qualification.')
        metric(key,label,unit,value,reason,caution=value is not None and mode=='Random')
    for window in dict.fromkeys(options.get('definitionMs',[])):
        if window==50:continue
        value=None;reason=None;bound=window/1000
        if missing or not good:reason='No complete positive-energy response.'
        elif truncated or duration-first<bound+dt:reason='Insufficient captured late response.'
        elif dt>bound/5:reason='Time step is too coarse for this early-energy interval.'
        else:value=100*sum(v*max(0,min(1,(first+bound-i*dt)/dt)) for i,v in enumerate(values))/total
        metric(f'd_{window:g}',f'D{window:g}','%',value,reason,caution=value is not None and mode=='Random')
    if 'strengthReferencePa2' in options:
        reference=options['strengthReferencePa2']
        if type(reference) not in (int,float) or not math.isfinite(reference) or reference<=0:
            raise ValidationError('Strength requires a positive calibrated free-field 10 m reference in Pa²')
        metric('g','Strength G','dB',10*math.log10(total/reference) if total>0 and not missing and not truncated else None,
               'User-supplied free-field 10 m reference; source power and calibration must match.' if total>0 and not missing and not truncated else 'A complete captured response is required.',caution=True)
    if dt>0.005:warnings.append('Time-bin resolution exceeds 5 ms; early parameters and arrival timing are coarse.')
    warnings.append('Clarity onset is the first recorded bin; the physical direct arrival is not independently identified.')
    warnings.append('EDT/T20/T30 use least-squares Schroeder fits. Guard thresholds are software heuristics; convergence and measurement validation remain separate.')
    if direct:
        for item in metrics:
            if item['id']=='total_spl':item['label']='Direct SPL'
            else:item.update(value=None,status='unavailable',reason='Direct-field-only capture: reverberant room parameters are unavailable.')
        warnings.append('Direct-field-only propagation was selected; no reverberant room parameters are inferred.')
    return dict(derivationId='schroeder-iso3382-intervals-v1',metrics=metrics,schroederDb=edc,warnings=warnings,firstArrivalS=first,lastNonzeroS=last,
                positiveBins=len(good),durationS=duration,mode=mode)
