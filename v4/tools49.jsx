import React,{useState,useEffect} from 'react'

export function Meter({log}){
 const rows=log.filter(t=>t.usage)
 const sum=k=>rows.reduce((n,t)=>n+t.usage[k],0)
 const input=sum('prompt_tokens'),output=sum('completion_tokens'),total=sum('total_tokens')
 return <div className="panel"><small>CURRENT CASE · GROQ</small><h2>{total.toLocaleString()} reported tokens</h2>
 <div className="meter49"><div style={{width:100*input/(input+output||1)+'%'}}/></div>
 <div className="partTags"><b>Input {input}</b> · Output {output} · {rows.length} measured replies</div>
 <p>Includes earlier visits in this case. Missing usage and failed calls are excluded. This is not your account balance.</p></div>
}

const places=['Top left','Top centre','Top right','Middle left','Centre','Middle right','Bottom left','Bottom centre','Bottom right']
export function position(cell){
 return {left:((cell-1)%3)*100/3+'%',top:Math.floor((cell-1)/3)*100/3+'%'}
}
export function PhotoMap({file,regions}){
 const [url,set]=useState(''),[i,pick]=useState(0)
 useEffect(()=>{const u=URL.createObjectURL(file);set(u);return ()=>URL.revokeObjectURL(u)},[file])
 const [edits,edit]=useState({})
 const cell=edits[i]??regions[i]?.cell
 return <div className="panel"><small>PCB · ESTIMATED LOCATION</small>
 <h3>{regions.length?'Select a visible label':'No reliable position returned'}</h3>
 <div className="pcb49"><img src={url||undefined} alt="Your submitted board"/>{cell>0&&<div style={position(cell)}/>}</div>
 <div className="partTags">{regions.map((r,j)=><button key={j} aria-pressed={i===j} onClick={()=>pick(j)}>{r.label} · {places[(edits[j]??r.cell)-1]||'Hidden'}</button>)}</div>
 {regions[i]&&<label>Correct location · {regions[i].label}
 <select value={edits[i]??-1} onChange={e=>{const next={...edits};if(e.target.value==='-1')delete next[i];else next[i]=Number(e.target.value);edit(next)}}>
 <option value="-1">AI estimate · {places[regions[i].cell-1]}</option>
 <option value="0">Hide unverified label</option>
 {places.map((name,j)=><option key={name} value={j+1}>{name}</option>)}</select></label>}
 <p>Approximate area only. Verify against the original. Photos and corrections stay in this preview only.</p></div>
}

export function Bench49({codes:base,device,guides={Samsung:base}}){
 const [brand,brandSet]=useState('Samsung')
 const codes=guides[brand]
 const [code,choose]=useState('5C')
 const [cost,change]=useState(device.includes('Refrigerator')?'Refrigerator':'Washing machine')
 const row=codes.find(x=>x.codes.includes(code))
 const prices=cost==='Refrigerator'?[1800,4000,7500]:[1500,3500,6000]
 return <div className="grid2">
 {!device.includes("Refrigerator")&&<section className="panel"><small>ERROR GUIDE · WASHING MACHINES</small><h2>What did the display show?</h2>
 <select aria-label="Washer manufacturer" value={brand} onChange={e=>{brandSet(e.target.value);choose(guides[e.target.value][0].codes[0])}}>{Object.keys(guides).map(b=><option key={b}>{b}</option>)}</select>
 <div className="partTags">{codes.flatMap(c=>c.codes).map(c=><button key={c} aria-pressed={code===c} onClick={()=>choose(c)}>{c}</button>)}</div>
 {row&&<><h3>{code} · {row.name}</h3><p>{row.roman}</p><p>{row.question}</p><a href={row.url} target="_blank" rel="noreferrer">{brand} family guide ↗</a></>}
 <p>Check the exact model and region. A code alone cannot confirm a failed part.</p></section>}
 <section className="panel"><small>PAKISTAN · STARTING PRICES</small><h2>Service estimates</h2>
 <select aria-label="Price reference device" value={cost} onChange={e=>change(e.target.value)}><option>Washing machine</option><option>Refrigerator</option></select>
 {prices.map((p,i)=><div className="line" key={p}><p>{['Basic diagnosis','Advanced repair','Premium repair'][i]}</p><b>From PKR {p.toLocaleString('en-US')}</b></div>)}
 <a href="https://www.ahmadelectronics.pk/pricing" target="_blank" rel="noreferrer">Ahmad Electronics · listed packages ↗</a>
 <p>20 Dec 2026 · Single provider. Confirm city, parts and labour. These rates do not change your quote.</p>
 <a href="https://www.samsung.com/pk/support/repair-cost/" target="_blank" rel="noreferrer">Samsung Pakistan estimator ↗</a></section></div>
}
