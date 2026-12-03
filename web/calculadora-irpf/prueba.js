const I=require("./irpf.js"); const assert=require("assert");
const r=(b,o)=>I.calcular(b,Object.assign({hijos:0,deflacta:0,joven:0},o||{})).res;
const near=(a,b,t=0.6)=>assert(Math.abs(a-b)<=t,a+" vs "+b);
// SMI 2026: exento
near(r(17094).actual.irpf,0);
// 30.000 €: SS 1.950; RN 26.050; cuota 5.980,5-1.054,5 = 4.926
near(r(30000).actual.irpf,4926);
// Vox 30.000: 15 % de 4.050 = 607,5
near(r(30000).vox.irpf,607.5);
// Contraste con la cifra del Ministerio de Economía: con 100.000 € se ahorrarían 18.935 €
near(r(100000).actual.irpf-r(100000).vox.irpf,18935,40);
// FA igual que hoy por debajo de 300.000
near(r(30000).fa.irpf,r(30000).actual.irpf,0.01);
assert(r(400000).fa.irpf>r(400000).actual.irpf);
// PP joven primer año: 0
near(r(30000,{joven:1}).pp.irpf,0);
// deflactar baja el impuesto
assert(r(40000,{deflacta:0.1}).pp.irpf<r(40000).actual.irpf);
// Vox con 4 hijos por debajo de 70.000: no paga
near(r(60000,{hijos:4}).vox.irpf,0);
// continuidad alrededor de la deducción
for(const b of [17000,18000,19000,20000,20100]) console.log(b, r(b).actual.irpf.toFixed(2));
for(const b of [20000,30000,45000,60000,100000,400000]){const x=r(b);console.log(b,Object.entries(x).map(([k,v])=>k+" "+v.irpf.toFixed(0)+" ("+(v.tipo*100).toFixed(1)+"%)").join(" · "));}
console.log("ok");
