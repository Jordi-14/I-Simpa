// ISO 9613-1 pure-tone atmospheric attenuation. Input pressure is Pa,
// temperature Celsius, relative humidity percent; output is dB per metre.
export function atmosphericAbsorption(frequency:number,temperature:number,humidity:number,pressure:number):number {
 if(![frequency,temperature,humidity,pressure].every(Number.isFinite)||frequency<=0||temperature<=-273.15||humidity<0||humidity>100||pressure<=0)throw Error('Invalid atmospheric absorption inputs.');
 const T=temperature+273.15,ratio=T/293.15,p=pressure/101325;
 const saturation=10**(-6.8346*(273.16/T)**1.261+4.6151);
 const h=humidity*saturation/p;
 const oxygen=p*(24+4.04e4*h*(.02+h)/(.391+h));
 const nitrogen=p*ratio**(-.5)*(9+280*h*Math.exp(-4.17*(ratio**(-1/3)-1)));
 return 8.686*frequency**2*(1.84e-11/p*Math.sqrt(ratio)+ratio**(-2.5)*(.01275*Math.exp(-2239.1/T)/(oxygen+frequency**2/oxygen)+.1068*Math.exp(-3352/T)/(nitrogen+frequency**2/nitrogen)));
}
export const airEnergyLoss=(dbPerMetre:number)=>dbPerMetre*Math.LN10/10;
