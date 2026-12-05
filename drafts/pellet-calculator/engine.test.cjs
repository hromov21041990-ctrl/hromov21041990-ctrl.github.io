const { test } = require('node:test');
const assert = require('node:assert/strict');
const C = require('./engine.js');
const run = changes => C.calculate({ ...C.defaults, ...changes });
const close = (actual, expected) => assert.ok(Math.abs(actual - expected) < 1e-7, `${actual} != ${expected}`);

test('Independent reference: 100 W/K, 50 K winter, 25 K average for 200 days', () => {
  const r = run({ area: 100, height: 2.5, insulation: 'good', indoor: 20, design: -30, average: -5, days: 200, reserve: 20, calorific: 5, efficiency: 80, pelletPrice: 10000 });
  assert.equal(r.ok, true); close(r.peak, 5); close(r.capacity, 6);
  close(r.energy, 12000); close(r.massKg, 3000); close(r.cost, 30000);
  close(r.averageDayKg, 15); close(r.coldDayKg, 30); close(r.pricePerHeat.pellets, 2.5);
});
test('Area doubles heat demand, mass and cost; price per kWh stays constant', () => {
  const a = run({area:100}), b = run({area:200});
  for (const key of ['energy','peak','capacity','massKg','cost']) close(b[key], 2*a[key]);
  close(a.pricePerHeat.pellets,b.pricePerHeat.pellets);
});
test('Power reserve changes model requirement only, never fuel or heat loss', () => {
  const a = run({reserve:0}), b = run({reserve:30});
  close(a.peak,b.peak);close(a.energy,b.energy);close(a.massKg,b.massKg);close(b.capacity,1.3*a.capacity);
});
test('Price changes cost only, efficiency changes fuel only', () => {
  const a=run({pelletPrice:10000,efficiency:80}),b=run({pelletPrice:20000,efficiency:80}),c=run({pelletPrice:10000,efficiency:90});
  close(a.massKg,b.massKg);close(b.cost,2*a.cost);close(a.peak,c.peak);close(a.energy,c.energy);close(c.massKg,a.massKg*80/90);
});
test('Known heat loss mode reproduces the same thermal coefficient and ignores geometry', () => {
  const a=run({area:100,height:2.5,insulation:'good'});
  const b=run({knownLoss:true,loss:a.peak,area:NaN,height:NaN});
  assert.equal(b.ok,true);close(a.energy,b.energy);close(a.massKg,b.massKg);
});
test('Design outdoor temperature changes peak but not seasonal energy in volume mode', () => {
  const a=run({design:-20}),b=run({design:-40});close(a.energy,b.energy);assert.ok(b.peak>a.peak);
});
test('Heating season changes fuel but not peak; indoor temperature changes both', () => {
  const a=run({days:100}),b=run({days:200}),c=run({indoor:24,days:100});
  close(a.peak,b.peak);close(b.energy,a.energy*2);assert.ok(c.energy>a.energy);assert.ok(c.peak>a.peak);
});
test('All comparison fuels deliver the same useful energy', () => {
  const a=run({electricity:5,dieselPrice:90,gasPrice:9.5,dieselEfficiency:90,gasEfficiency:100});
  close(a.costs.electricity,a.energy*5);close(a.costs.diesel,a.energy*10);close(a.costs.gas,a.energy);
});
test('Invalid zero, blank, infinity, impossible climate and bounds are rejected', () => {
  for(const changes of [{area:0},{area:NaN},{area:Infinity},{efficiency:0},{efficiency:100},{pelletPrice:-1},{calorific:0},{days:200.5},{design:0,average:-5},{indoor:20,average:20},{knownLoss:true,loss:0},{insulation:'unknown'}]){
    assert.equal(run(changes).ok,false,JSON.stringify(changes));
  }
});
test('Every boundary is valid when temperatures remain physically ordered', () => {
  for(const [key,[min,max]] of Object.entries(C.limits)){
    for(const v of [min,max]){
      const changes={[key]:v};
      if(key==='loss')changes.knownLoss=true;
      if(key==='design'&&v===5)changes.average=8;
      if(key==='average'&&v===-35)changes.design=-40;
      if(key==='average'&&v===10)changes.indoor=22;
      assert.equal(run(changes).ok,true,`${key}=${v}`);
    }
  }
});
test('Selection uses actual maximum output and never silently recommends an undersized boiler', () => {
  const models=[{name:'A',max:17},{name:'B',max:22},{name:'C',max:31}];
  assert.equal(C.recommend(17,models).name,'A');assert.equal(C.recommend(17.1,models).name,'B');
  assert.equal(C.recommend(32,models),null);assert.equal(C.recommend(NaN,models),null);
});
