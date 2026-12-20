// Run with node v4/check50.cjs. No browser, network or AI requests.
const React=require("react"), render=require("react-dom/server").renderToStaticMarkup,assert=require("node:assert/strict")
const src=require("esbuild").transformSync(require("fs").readFileSync(__dirname+"/studio50.jsx","utf8"),{loader:"jsx",format:"cjs"}).code
const ui={}; new Function('module','require',src)(ui,require)
const {AudioReview,Circuit,Showcase,pattern}=ui.exports
const show=(c,p)=>render(React.createElement(c,p))
assert.match(show(Circuit),/3.3 V regulator/)
assert.match(show(Circuit),/Was a power indicator visible/)
assert.match(show(Showcase),/5C/)
assert.match(show(AudioReview),/Sound recording/)
assert.match(pattern(new Float32Array(500),1000).title,/quiet/)
assert.match(pattern(new Float32Array(1000).fill(0.3),1000).title,/Steady/)
assert.equal(pattern(Float32Array.from({length:1000},(_,i)=>i<100||i>=500&&i<700?0.4:0),1000).bursts,2)
assert.throws(()=>pattern(new Float32Array(4),1000))
assert.equal(pattern(new Float32Array(16000),1000).bars.length,120)
console.log("9 frontend checks passed")
