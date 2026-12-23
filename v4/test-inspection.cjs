const assert = require('node:assert/strict')
const source = require('node:fs').readFileSync('public/inspection.js','utf8')
const compare = require('node:vm').runInNewContext(source.split('const $')[0]+';compare')
const range = {unit:'V',low:'-1',high:'2',reading:'0'}
assert.equal(compare({}), null)
for (const reading of ['-1','0','2']) assert.equal(compare({...range,reading}).outside,false)
assert.equal(compare({...range,reading:'2.1'}).outside,true)
for (const bad of [{low:'3'},{reading:''},{high:'Infinity'},{unit:''}])
  assert.throws(()=>compare({...range,...bad}))
