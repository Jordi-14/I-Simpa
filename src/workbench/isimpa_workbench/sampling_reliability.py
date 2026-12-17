"""Repeat-seed summaries in linear energy, with explicit missing/zero samples.

These are sampling diagnostics, not acoustic validation or proof of a physical
change. A configured display tolerance never establishes a scientific standard.
"""
import math
import statistics
from collections import defaultdict


def percentile(values, fraction):
    ordered = sorted(values)
    if not ordered:
        return None
    index = (len(ordered)-1)*fraction
    a, b = math.floor(index), math.ceil(index)
    return ordered[a]+(ordered[b]-ordered[a])*(index-a)


def replicate_summary(values, reference=4e-10):
    valid = [v for v in values if v is not None and math.isfinite(v) and v >= 0]
    positive = [v for v in valid if v > 0]
    levels = [10*math.log10(v/reference) for v in positive]
    # Zero energy is a genuine Monte Carlo observation. Retain it in the
    # energy mean, but do not replace log(0) with a fabricated dB floor.
    mean = statistics.mean(valid) if valid else None
    return {'replicates': len(values), 'valid': len(valid), 'zero': len(valid)-len(positive),
            'missing': len(values)-len(valid), 'meanEnergy': mean,
            'meanDb': 10*math.log10(mean/reference) if mean and mean > 0 else None,
            'seedStdDevDb': statistics.stdev(levels) if len(levels) > 1 and len(levels) == len(values) else None}


def summarize(cases, seed_std_db=.5, refinement_db=.5):
    groups = defaultdict(list)
    for case in cases:
        groups[(case['scenarioId'], case['particles'])].append(case)
    output = []
    for (scenario, particles), runs in sorted(groups.items()):
        if len({r['seed'] for r in runs}) != len(runs):
            raise ValueError('Repeated seeds are not independent replicates')
        keys = set().union(*(set(r['samples']) for r in runs))
        samples = {key: replicate_summary([r['samples'].get(key) for r in runs]) for key in sorted(keys)}
        deviations = [s['seedStdDevDb'] for s in samples.values() if s['seedStdDevDb'] is not None]
        previous = [n for s, n in groups if s == scenario and n < particles]
        refinement = []
        if previous:
            older = groups[(scenario, max(previous))]
            for key, current in samples.items():
                before = replicate_summary([r['samples'].get(key) for r in older])
                if current['meanDb'] is not None and before['meanDb'] is not None:
                    refinement.append(abs(current['meanDb']-before['meanDb']))
        p95 = percentile(deviations,.95)
        delta = percentile(refinement,.95)
        complete = all(s['missing'] == 0 and s['zero'] == 0 for s in samples.values())
        output.append({'scenarioId': scenario, 'particles': particles, 'seeds': sorted(r['seed'] for r in runs),
                       'samples': samples, 'p95SeedStdDevDb': p95, 'p95RefinementChangeDb': delta,
                       'missingObservations': sum(s['missing'] for s in samples.values()),
                       'zeroObservations': sum(s['zero'] for s in samples.values()),
                       'meetsConfiguredSamplingCheck': len(runs) >= 3 and bool(previous) and complete and p95 is not None and p95 <= seed_std_db and delta is not None and delta <= refinement_db})
    return {'groups': output, 'thresholds': {'p95SeedStdDevDb': seed_std_db, 'p95RefinementChangeDb': refinement_db},
            'scope': 'Unweighted sample percentiles across repeat seeds. Levels are formed after linear-energy averaging. Sampling repeatability does not establish physical-model accuracy.'}


def paired_treatment(cases, reference_scenario, alternative_scenario):
    by_key = {(r['scenarioId'], r['particles'], r['seed']): r for r in cases}
    result = []
    for count in sorted({r['particles'] for r in cases}):
        pairs = [(r, by_key[(alternative_scenario,count,r['seed'])]) for r in cases
                 if r['scenarioId'] == reference_scenario and r['particles'] == count and (alternative_scenario,count,r['seed']) in by_key]
        keys = set().union(*(set(a['samples']) | set(b['samples']) for a,b in pairs))
        observed = []
        for key in sorted(keys):
            differences = []
            for a,b in pairs:
                x,y = a['samples'].get(key),b['samples'].get(key)
                if x is not None and y is not None and x > 0 and y > 0:
                    differences.append(10*math.log10(y/x))
            if len(differences) != len(pairs) or len(pairs) < 3:
                continue
            n = len(differences)
            critical = {2:4.303,3:3.182,4:2.776,5:2.571,6:2.447,7:2.365,8:2.306,9:2.262}.get(n-1,2.262 if n<=30 else 1.96)
            mean = statistics.mean(differences)
            half = critical*statistics.stdev(differences)/math.sqrt(n)
            observed.append({'sampleId':key,'meanDifferenceDb':mean,'intervalHalfWidthDb':half,'signResolved':abs(mean)>half})
        result.append({'particles':count,'pairedSeeds':len(pairs),'observations':len(keys),'matchedPositiveSamples':len(observed),
                       'excludedSamples':len(keys)-len(observed),'resolvedSigns':sum(s['signResolved'] for s in observed),
                       'p95IntervalHalfWidthDb':percentile([s['intervalHalfWidthDb']for s in observed],.95),
                       'medianDifferenceDb':percentile([s['meanDifferenceDb']for s in observed],.5),'samples':observed})
    return {'groups':result,'scope':'Paired-seed 95% Student-t intervals. Three-seed diagnostics are approximate; spatial multiple-testing correction is not applied. Unresolved signs must not be presented as a proven treatment effect.'}
