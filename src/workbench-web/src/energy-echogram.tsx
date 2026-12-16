import {useLifecycle} from './project-context';
import React from 'react';
import type {Run,ResultSample} from './domain';
import {syntheticEnergyResponse,responseDuration} from './synthetic-response';
import {Button} from './components';
import {EnergyResponseChart} from './energy-response-chart';
export function EnergyEchogram({run,sample,band}:{run:Run;sample?:ResultSample;band:number}){
 const lifecycle=useLifecycle(),rows=sample?syntheticEnergyResponse(run,sample,band):[];
 if(!sample)return <div className="empty-state">Select a point receiver.</div>;
 if(!rows.length)return <div className="empty-state">This band has no captured energy response.</div>;
 return <><EnergyResponseChart points={rows.map(p=>({time:p.time,levelDb:p.levelDb}))} duration={responseDuration(run)} initialWindowMs={100} title={sample.name+' synthetic energy echogram'} extra={<><label title="A Haas comparison needs an individual direct arrival."><input type="checkbox" disabled/>Haas diagram</label><span>Energy over time · individual paths unavailable</span>{lifecycle?.action&&<Button onClick={()=>lifecycle.action?.('saved-reflection-example')}>Try saved-path example</Button>}</>}/><p className="micro">{band} Hz · synthetic energy, peak 0 dB</p></>
}
