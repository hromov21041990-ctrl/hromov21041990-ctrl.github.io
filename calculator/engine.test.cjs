const { test } = require('node:test');
const assert = require('node:assert/strict');
const C = require('./engine.js');
const run = changes => C.calculate({ ...C.defaults, ...changes });
const close = (actual, expected) => assert.ok(Math.abs(actual - expected) < 1e-7, `${actual} != ${expected}`);

test('Independent reference: 100 W/K, 50 K winter and 25 K seasonal difference', () => {
  const r = run({ area: 100, height: 2.5, insulation: 'good', indoor: 20, design: -30, average: -5, days: 200, reserve: 20, calorific: 5, efficiency: 80, pelletPrice: 10000 });
  assert.equal(r.ok, true); close(r.peak, 5); close(r.capacity, 6);
  close(r.energy, 4000); close(r.massKg, 1000); close(r.cost, 10000);
  close(r.averageDayKg, 5); close(r.coldDayKg, 10); close(r.pricePerHeat.pellets, 2.5);
  close(r.referencePeak, 5.2); close(r.referenceDayKg, 10.4); close(r.seasonLoadFactor, 0.5);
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
test('Price changes cost, efficiency changes heat equivalent but not the empirical mass', () => {
  const a=run({pelletPrice:10000,efficiency:80}),b=run({pelletPrice:20000,efficiency:80}),c=run({pelletPrice:10000,efficiency:90});
  close(a.massKg,b.massKg);close(b.cost,2*a.cost);close(a.peak,c.peak);close(a.massKg,c.massKg);close(a.cost,c.cost);close(c.energy,a.energy*90/80);
});
test('Known heat loss mode reproduces the same thermal coefficient and ignores geometry', () => {
  const a=run({area:100,height:2.5,insulation:'good'});
  const b=run({knownLoss:true,loss:a.peak,area:NaN,height:NaN});
  assert.equal(b.ok,true);close(a.energy,b.energy);close(a.massKg,b.massKg);
});
test('Changing only winter design temperature changes sizing and maximum, not seasonal fuel', () => {
  const a=run({design:-20}),b=run({design:-40});
  assert.ok(b.peak>a.peak);assert.ok(b.coldDayKg>a.coldDayKg);
  close(a.massKg,b.massKg);close(a.averageDayKg,b.averageDayKg);close(a.referencePeak,b.referencePeak);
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

test('Owner reference: 10 kW at -30/+22, -5.1 average and 216 days', () => {
  const r=run({knownLoss:true,loss:10,days:216,reserve:30,pelletPrice:12500});
  close(r.coldDayKg,20);close(r.seasonLoadFactor,27.1/52);
  close(r.averageDayKg,10.423076923076923);close(r.massKg,2251.3846153846152);
  close(r.cost,28142.30769230769);close(r.capacity,13);
});
test('Warmer season reduces average fuel proportionally, keeping maximum unchanged', () => {
  const a=run({average:-5}),b=run({average:2});close(a.peak,b.peak);close(a.coldDayKg,b.coldDayKg);
  close(b.massKg,a.massKg*20/27);assert.ok(b.massKg<a.massKg);
});
test('Pellet calorific value changes comparison heat, not the empirical quantity', () => {
  const a=run({calorific:4}),b=run({calorific:5});close(a.massKg,b.massKg);close(a.cost,b.cost);close(b.energy,a.energy*1.25);
});
test('Reference climate norm is preserved when the actual indoor temperature changes', () => {
  const a=run({indoor:22}),b=run({indoor:24});
  close(a.referenceDayKg,b.referenceDayKg);close(b.coldDayKg,a.coldDayKg*54/52);
  close(b.averageDayKg,a.averageDayKg*29.1/27.1);
});
test('Mean fuel approaches the winter maximum near the design temperature', () => {
  const r=run({average:-29.999});
  assert.ok(r.averageDayKg<r.coldDayKg);assert.ok(r.averageDayKg/r.coldDayKg>0.9999);
});
test('Across all city presets average consumption is below the design maximum', () => {
  for(const [city,climate] of Object.entries(C.climates)){
    const r=run({city,...climate});assert.equal(r.ok,true);
    assert.ok(r.seasonLoadFactor>0&&r.seasonLoadFactor<1);
    close(r.coldDayKg,2*r.peak);close(r.massKg,r.averageDayKg*climate.days);
  }
});
