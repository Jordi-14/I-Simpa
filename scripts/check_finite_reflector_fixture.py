#!/usr/bin/env python3
"""Independent FP-G01 geometry check. No pressure evaluation or FP-01 pass."""
import argparse
import hashlib
import json
import math
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / 'Docs/redesign/gates/finite-reflector/geometry-fixture.json'

def distance(a, b):
    return math.sqrt(sum((x-y)**2 for x, y in zip(a, b)))

def check_fixture(fixture):
    source, receiver, plane = fixture['source'], fixture['receiver'], fixture['plane']
    normal, offset = plane['normal'], plane['offset']
    if abs(sum(v*v for v in normal)-1) > 1e-12:
        raise ValueError('Fixture plane must be normalized')
    signed = sum(v*n for v, n in zip(source, normal))-offset
    mirrored = [v-2*n*signed for v, n in zip(source, normal)]
    segment = [b-a for a, b in zip(mirrored, receiver)]
    t = (offset-sum(v*n for v, n in zip(mirrored, normal)))/sum(v*n for v, n in zip(segment, normal))
    point = [v+t*d for v, d in zip(mirrored, segment)]
    length = distance(mirrored, receiver)
    tolerance = fixture['coordinate_tolerance_m']
    assert distance(point, fixture['expected_nominal_point']) <= tolerance
    assert abs(length-fixture['expected_reference_length_m']) <= tolerance
    results = []
    for row in fixture['first_zone']:
        wavelength = fixture['sound_speed_m_s']/row['frequency_hz']
        def radius(axis):
            low, high = 0., 1.
            def excess(value):
                q = list(point);q[axis] += value
                return distance(source,q)+distance(q,receiver)-length
            while excess(high) < wavelength/2:
                high *= 2
            for _ in range(100):
                mid = (low+high)/2
                if excess(mid) > wavelength/2:high=mid
                else:low=mid
            return (low+high)/2
        x, y = radius(0), radius(1)
        assert abs(x-row['x_halfwidth_m']) <= tolerance
        assert abs(y-row['y_halfwidth_m']) <= tolerance
        # The supplied patch spans x>=1 and +/-11 in y; the reference point
        # lies outside it and the first contact is along its nearest x edge.
        overlaps = x >= min(p[0] for p in fixture['patch'])
        assert overlaps == row['patch_overlaps_first_zone']
        results.append({'frequency_hz':row['frequency_hz'],'x_halfwidth_m':x,'y_halfwidth_m':y,'patch_overlaps_first_zone':overlaps})
    return {'fixture':fixture['id'],'state':'passed_geometry_only','scope':'Exact geometric construction only; no acoustic pressure or scientific qualification','checks_passed':2+3*len(results),'mirrored_source':mirrored,'nominal_point':point,'reference_length_m':length,'first_zone':results,'qualifies_FP_01':False,'pressure_evidence':'not_run'}

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--report',type=Path);args=parser.parse_args()
    report=check_fixture(json.loads(FIXTURE.read_text()));report['fixture_sha256']=hashlib.sha256(FIXTURE.read_bytes()).hexdigest()
    if args.report:
        target=(ROOT/args.report).resolve()
        if not target.is_relative_to(ROOT):raise SystemExit('Report must stay in repository')
        target.write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,indent=2))
if __name__=='__main__':main()
