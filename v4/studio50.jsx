import React,{useState as state} from 'react'

export function pattern(data,rate){
 const step=Math.max(1,Math.floor(rate/10)),levels=[]
 for(let i=0;i+step<=Math.min(data.length,rate*12);i+=step){
  let sum=0
  for(let j=i;j<i+step;j++)sum+=data[j]*data[j]
  levels.push(Math.sqrt(sum/step))
 }
 if(levels.length<5)throw Error('Choose a clip at least half a second long.')
 const peak=Math.max(...levels)
 const bars=levels.map(v=>peak<.003?0:v/peak)
 let bursts=0,quiet=true
 for(const x of bars){if(x>.45&&quiet){bursts++;quiet=false}if(x<.18)quiet=true}
 return {bars,bursts,title:peak<.003?'Too quiet to interpret':bursts>1?'Intermittent sound':bars.filter(v=>v>.35).length>bars.length*.8?'Steady sound':'Variable sound'}
}
export function AudioReview(){
 const [result,set]=state(null),[busy,wait]=state(false)
 async function read(file){
  if(!file)return
  let ctx
  set(null);wait(true)
  try{
   if(file.size>2*1024*1024)throw Error('Choose a short recording under 2 MB.')
   ctx=new AudioContext()
   const clip=await ctx.decodeAudioData(await file.arrayBuffer())
   set(pattern(clip.getChannelData(0),clip.sampleRate))
  }catch(e){set({error:e.message||'Try a WAV or MP3 clip.'})}
  finally{wait(false);if(ctx)ctx.close()}
 }
 return <details className="panel sound50"><summary>Sound pattern · analyse a recording locally</summary>
 <p>Use an existing WAV or MP3. Do not start faulty equipment. The first 12 seconds stay on this device.</p>
 <input aria-label="Sound recording" disabled={busy} type="file" accept=".wav,.mp3" onChange={e=>{read(e.target.files[0]);e.target.value=''}}/>
 {busy&&<p>Reading audio…</p>}{result?.error&&<p role="alert">{result.error}</p>}
 {result?.bars&&<><div className="wave50">{result.bars.map((v,i)=><i key={i} style={{height:Math.max(3,100*v)+'%'}}/>)}</div>
 <b>{result.title} · {result.bursts} sound bursts</b>
 <p>Compare the timing with the reported cycle. Background noise can affect this result. A sound pattern cannot identify a faulty part.</p></>}</details>
}

const stages=[
 ['Power','Was a power indicator visible?','Some input power was present. A stable 3.3 V rail is still unconfirmed.','The input supply and indicator path remain possible causes.'],
 ['USB interface','Did the computer list a serial port?','The host detected an interface. That does not prove the processor booted.','The cable, host driver or USB bridge could explain missing communication.'],
 ['Boot state','Did an earlier log mention download mode?','Boot selection is a stronger lead than complete power loss.','Without a boot message, firmware and reset state remain open questions.']]
export function Circuit(){
 const [i,select]=state(0),[a,set]=state({})
 const answer=a[i]
 return <section className="panel diagram50"><small>PROFESSIONAL · ESP32 DEVKITC V4</small><h2>Trace a board that won’t boot</h2>
 <p>Functional diagram · Select a stage and use existing observations only.</p>
 <svg viewBox="0 0 460 143" role="img" aria-label="USB feeds the regulator and USB bridge. Both lead to the ESP32 module.">
 <g stroke="#48d9b2" fill="none" strokeWidth="2"><path d="M66 74H92V34H137M92 74V110H137M259 34H303V60H337M259 110H303V88H337"/><circle cx="92" cy="74" r="4" fill="#48d9b2"/></g>
 {[[9,53,57,'USB',-1],[137,13,122,'3.3 V regulator',0],[137,89,122,'USB to UART',1],[337,52,111,'ESP32',2]].map(([x,y,w,name,k])=><g key={name}><rect x={x} y={y} width={w} height="42" rx="7" fill={i===k?'#96edce':'#203f56'}/><text x={x+w/2} y={y+26} fill={i===k?'#09273c':'white'} fontSize="14" textAnchor="middle">{name}</text></g>)}</svg>
 <div className="partTags">{stages.map(([label],j)=><button key={label} aria-pressed={i===j} onClick={()=>select(j)}>{j+1} · {label}</button>)}</div>
 <b>{stages[i][1]}</b><div className="partTags">{['Yes','No','Unknown'].map((x,j)=><button key={x} aria-pressed={j===answer} onClick={()=>set({...a,[i]:j})}>{x}</button>)}</div>
 {answer!=null&&<p>{stages[i][answer+2]||'Evidence missing. Keep this stage unresolved.'}</p>}
 {answer!=null&&i<2&&<button className="primary" onClick={()=>select(i+1)}>Next stage →</button>}
 {Object.keys(a).length===3&&<p><b>Service note · </b>{stages.map(([n],k)=>n+' '+['yes','no','unknown'][a[k]]).join(' · ')}. {a[2]===0?'Review boot selection history.':a[1]===1?'Review host and USB interface records.':a[0]===1?'Review supply history.':'No single cause confirmed.'}</p>}
 <p><a href="https://docs.espressif.com/projects/esp-dev-kits/en/latest/esp32/esp32-devkitc/user_guide.html" target="_blank" rel="noreferrer">Espressif board guide ↗</a></p></section>
}

const show=[
 ['A stopped washer','“Meri Samsung washing machine par 5C aa raha hai.”','A customer sees a code and needs a useful question before agreeing to a repair.'],
 ['One question at a time','Kya drum mein pani reh gaya tha?','The Samsung guide points to drainage. The customer remembers water left in the drum.'],
 ['What the technician needs','5C · Water remained · Happened twice','The evidence supports a drainage concern. Ask for an inspection before paying for a pump.'],
 ['A repair decision','PKR 4,000 repair · 12,000 used · 25,000 new','These are sample quotes. A written warranty and an inspection still matter. The Repair Passport preserves the case for the next visit.']]
export function Showcase({start}){
 const [i,pick]=state(0)
 return <section className="panel show50"><div className="line"><small>SIMULATED DEMO · NO AI CALLS</small><b>{i+1} / 4</b></div>
 <progress value={i+1} max="4"/><h2>{show[i][0]}</h2><h3>{show[i][1]}</h3><p>{show[i][2]}</p>
 <div className="line"><button onClick={()=>pick(Math.max(0,i-1))} disabled={!i}>Back</button>
 <button className="primary" onClick={()=>i<3?pick(i+1):start()}>{i<3?'Continue →':'Try the sample in Assistant →'}</button></div></section>
}
