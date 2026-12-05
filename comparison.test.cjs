const {test}=require('node:test');
const assert=require('node:assert/strict');
const {clean,rows}=require('./comparison.js');
const data=[
  {id:'A',brand:'Alpha',options:[{sku:'A1',label:'Base',price:100,specs:{'Мощность':'10 кВт','Бункер':'100 л'},description:'Description A',features:['Ignition'],warnings:[]}]},
  {id:'B',brand:'Beta',options:[{sku:'B1',label:'Plus',price:200,specs:{'Мощность':'10 кВт','Бункер':'200 л','КПД':'90%'},description:'Description B',features:['Ignition'],warnings:[]}]},
];
test('Storage/query accepts at most four unique safe model identifiers',()=>{
  assert.deepEqual(clean(null),[]);
  assert.equal(clean([{id:'<img>'},{id:'A'},{id:'A'},null,...['B','C','D','E'].map(id=>({id}))]).length,4);
});
test('Stale models disappear and unknown offer falls back to current default',()=>{
  assert.deepEqual(clean([{id:'A',sku:'stale'},{id:'deleted',sku:'x'}],data),[{id:'A',sku:'A1'}]);
});
test('Differences keep actual values, do not turn missing data into no',()=>{
  const result=rows(clean([{id:'A'},{id:'B'}],data),data);
  assert.equal(result.find(r=>r.label==='Мощность').different,false);
  assert.equal(result.find(r=>r.label==='Бункер').different,true);
  assert.deepEqual(result.find(r=>r.label==='КПД').values,['Не указано','90%']);
  assert.equal(result.find(r=>r.label==='Описание').different,true);
  assert.equal(result.find(r=>r.label==='Цена выбранной комплектации').different,true);
  assert.equal(result.find(r=>r.label==='Оснащение и возможности').different,false);
});
