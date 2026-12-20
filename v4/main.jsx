import {AudioReview,Circuit,Showcase} from './studio50'
import React,{useState as S,useEffect as E,useRef} from 'react'
import {Meter,PhotoMap,Bench49} from './tools49'
import {createRoot} from 'react-dom/client'
import {Menu,X as CloseIcon} from 'lucide-react'
import {UserRound,Activity,MessageSquare,Microscope,History,Settings,Sun,Moon,Plus,ArrowUp,Paperclip,Mic,ShieldCheck,PanelRight,ChevronRight,Refrigerator,Monitor,Cpu,Sparkles,FileText,Check,BookOpen} from 'lucide-react'
const menus=[['Assistant',MessageSquare],['Workshop',BookOpen],['Virtual Lab',Microscope],['History',History],['Account',UserRound],['AI settings',Settings]]
const examples=[['Refrigerator','Home appliances','Fridge isn’t cooling',Refrigerator],['LED monitor','TV, audio & displays','Screen stays black',Monitor],['ESP32','Boards & instruments','Board won’t boot',Cpu]]
const money=x=>x==null?'Unknown':'PKR '+x.toLocaleString('en-US')
let account=null,hosted=false
async function api(url,data,headers={},method=data?'POST':'GET'){
 if(/^(workspace|history|report\/save)(\/|$)/.test(url)){
 if(account){url='member/'+url;headers={'X-Account':account.name}}
 else if(hosted){if(method==='GET')return [];throw Error('Sign in before saving.')}
 }
 const r=await fetch('/api/'+url,{method,headers:{'Content-Type':'application/json','X-CS-Client':'studio',...headers},body:data?JSON.stringify(data):undefined})
 if(!r.ok){let msg=await r.json().catch(()=>({})); throw Error(typeof msg.detail==='string'?msg.detail:'Request failed. Check your inputs.')}
 return r.headers.get('Content-Type').includes('json')?r.json():r.blob()
}
function file64(f){return new Promise((ok,no)=>{const reader=new FileReader();reader.onload=()=>ok(reader.result.split(',')[1]);reader.onerror=no;reader.readAsDataURL(f)})}
function Explorer({parts,attach,sources,disabled}){
 const [query,search]=S(''),[selected,pick]=S([])
 const matches=parts.filter(p=>[p.id,p.family,p.role,p.spec].join(' ').toLowerCase().includes(query.trim().toLowerCase()))
 const [expanded,expand]=S(false)
 const shown=selected.length===2?selected:expanded?matches:matches.slice(0,4)
 return <div className="panel library"><div className="line"><small>LOCAL LIBRARY · TEXAS INSTRUMENTS</small><b>{parts.length} parts</b></div>
 <h2>Component explorer</h2>
 {disabled&&<p>To attach a reference, open an active Assistant case without a safety stop.</p>}
 <label>Part number or function<input type="search" placeholder="LM2596, timer, power…" value={query} onChange={e=>search(e.target.value)}/></label>
 <div className="partTags">{selected.map(p=><button key={p.id} onClick={()=>pick(selected.filter(x=>x!==p))}>{p.id} ×</button>)}{selected.length===2?<button onClick={()=>pick([])}>Clear comparison</button>:<span>{matches.length} matches · Select two to compare</span>}</div>
 {!shown.length&&<p>No match. Check the marking and package suffix in the original datasheet.</p>}
 <div className="partGrid">{shown.map(p=><div className="partCard" key={p.id}><small>{p.family}</small><h3>{p.id}</h3><b>{p.role}</b><p>{p.spec}</p><p>Review · {p.review}</p>
 <a href={p.url} target="_blank" rel="noreferrer">TI datasheet & pinout ↗</a>
 <div className="partTags">{selected.length<2&&<button aria-pressed={selected.includes(p)} onClick={()=>pick(selected.includes(p)?selected.filter(x=>x!==p):[...selected,p])}>{selected.includes(p)?'Selected':'Compare'}</button>}
 <button className="primary" disabled={disabled||sources.includes(p.url+'\n')} onClick={()=>attach(p)}>{sources.includes(p.url+'\n')?'Added':'Add to case'}</button></div></div>)}</div>
 {selected.length<2&&matches.length>4&&<button onClick={()=>expand(!expanded)}>{expanded?'Show fewer':'Show all '+matches.length+' parts'}</button>}
 <p>Reference only. Confirm the full marking, package, pinout and ratings. Comparison does not establish interchangeability.</p></div>
}
function App(){
 const [show,Show]=S(false)
 const [preview,Preview]=S(null)
 const drawer=useRef(null)
 const [compact,Compact]=S(()=>window.matchMedia('(max-width:1050px)').matches)
 E(()=>{
   const size=window.matchMedia('(max-width:1050px)')
   const resize=()=>{drawer.current?.close();Compact(size.matches)}
   size.addEventListener('change',resize)
   return ()=>size.removeEventListener('change',resize)
 },[])
 const [catalog,C]=S(null),[page,P]=S('Assistant'),[dark,D]=S(false),[group,G]=S('Auto'),[device,V]=S('Auto'),[model,M]=S(''),[pro,R]=S(false),[quick,Q]=S(false),[lang,L]=S('Roman Urdu'),[log,T]=S([]),[input,I]=S(''),[err,X]=S(''),[busy,B]=S(false),[photo,F]=S(null),[consent,K]=S(false),[key,A]=S(''),[secret,H]=S(''),[free,J]=S(false),[demo,Y]=S(false),[prices,U]=S(['1','','','','']),[sources,Z]=S(''),[manual,W]=S(null),[query,N]=S(''),[outcome,O]=S('Unresolved'),[history,List]=S([]),[token,Token]=S(()=>sessionStorage.csVault||crypto.randomUUID()),[restore,Restore]=S(''),[saved,Save]=S(false),[step,Step]=S(0),[board,Board]=S(0),[lab,Lab]=S(null),[vision,Vision]=S(false)
 const [id,Id]=S(()=>crypto.randomUUID()),[profile,Profile]=S(null),[name,Name]=S(''),[cases,Cases]=S([]),[used,Used]=S(''),[offset,Offset]=S(0),[seed,Seed]=S(7)
 const [username,Username]=S(''),[password,Password]=S(''),[register,Register]=S(false)
 const [ai,AI]=S(false),[reset,Reset]=S(false),[code,Code]=S(''),[backup,Backup]=S('')
 const locked=!!log.length
 const googleButton=useRef()
 E(()=>{if(page!=='Account'||!catalog?.google||account||reset)return
 let valid=true
 async function init(){if(!valid||!googleButton.current)return
 const challenge=await api('member/identity/challenge',{}).catch(()=>null)
 if(!valid||!googleButton.current)return
 if(!challenge){X('Google sign-in unavailable. Reopen Account to retry.');return}
 googleButton.current.replaceChildren()
 window.google.accounts.id.initialize({client_id:catalog.google,nonce:challenge.nonce,callback:r=>{if(valid&&(!locked||confirm('Signing in clears this guest case. Continue?')))perform(async()=>{await api('member/identity/google',{credential:r.credential,pro});location.reload()})}})
 window.google.accounts.id.renderButton(googleButton.current,{theme:'outline',size:'large'})}
 if(window.google?.accounts)init()
 else{let script=document.createElement('script');script.src='https://accounts.google.com/gsi/client';script.onload=init;document.head.appendChild(script)}
 return ()=>{valid=false}
 },[page,catalog,reset,pro,locked])
 E(()=>{Backup('');Password('');Code('')},[page])
 function signout(){perform(async()=>{if(account)await api('member/logout',{});sessionStorage.removeItem('csVault');location.reload()})}
 const active=log.slice(offset),usedCost=used===''?null:Number(used)
 function refresh(k){return api('workspace',null,{'X-Vault':k}).then(rows=>{const user=rows.find(x=>x.id==='profile')?.body;Profile(user);Cases(rows.filter(x=>x.id!=='profile'));if(user&&!log.length&&page!=='History')R(user.pro)})}

 function persist(entries,extra={}){return api('workspace',{id,body:{group,device,model,pro,quick,lang,log:entries,prices,used,outcome,offset,sources,demo,date:new Date().toLocaleDateString(),...extra}},vault)}
 function resume(row){fresh();const x=row.body;Id(row.id);G(x.group);V(x.device);M(x.model);R(x.pro);Q(x.quick);L(x.lang);T(x.log);U(x.prices);Used(x.used);O(x.outcome);Z(x.sources||'');Y(x.demo);Offset(x.offset)}
 const upload=useRef(),bottom=useRef()
 const vault={'X-Vault':token},auth={'X-Account':account?.name||''},last=log.at(-1),done=active.at(-1)?.done,online=!!(account&&catalog?.ai&&ai)&&!demo
 const values=prices.map(x=>x===''?null:Number(x)),[qty,part,labor,fees,repl]=values
 const total=values.slice(0,4).includes(null)?null:qty*part+labor+fees
 const target=[group,device,model].filter(x=>x&&x!=='Auto').join(' / ')||'Auto'
 E(()=>{Promise.all([api('catalog'),api('member/me')]).then(([cat,user])=>{account=user;hosted=cat.hosted;C(cat);return refresh(token)}).catch(e=>X(e.message))},[])
 E(()=>{sessionStorage.csVault=token;if(page==='History'){refresh(token).catch(e=>X(e.message))}if(page==='History')api('history',null,vault).then(List).catch(e=>X(e.message))},[page,token])
 E(()=>{if(page==='Virtual Lab')api('lab?seed='+seed+'&step='+step+'&board='+board).then(Lab)},[step,board,page,seed])
 E(()=>{if(log.length)bottom.current?.scrollIntoView({block:'nearest'})},[log])
 async function perform(fn){X('');B(true);try{await fn()}catch(e){X(e.message)}finally{B(false)}}
 function fresh(){Show(false);Preview(null);Id(crypto.randomUUID());Offset(0);Used('');Q(false);if(profile)R(profile.pro);G('Auto');V('Auto');M('');T([]);I('');Y(false);F(null);K(false);U(['1','','','','']);Z('');W(null);N('');O('Unresolved');Save(false);X('');P('Assistant')}
 function send(example,reply){
 const msg=example?example[2]:reply||input.trim()
 if(!msg||busy||done)return
 perform(async()=>{
 if(photo&&!example&&(!online||!consent||photo.size>5242880))throw Error('Connect Groq and approve a photo under 5 MB.')
 const data={prior:log.slice(0,offset).slice(-4).map(x=>x.msg).join(" | "),model,device:example?example[0]:target,messages:[...active.map(x=>x.msg),msg],replies:active.map(x=>x.answer),language:lang,quick,pro,online:online&&!example,photo:photo&&!example?await file64(photo):'',consent}
 const res=await api('turn',data,data.online?auth:{})
 Preview(data.photo&&res.source.startsWith('Groq')?{id,file:photo,turn:log.length+1,regions:res.regions||[]}:null)
 if(example){Used(example[0]==='Washing machine'?'12000':'');Y(true);G(example[1]);V(example[0]);M('');Z('');W(null);U(['1','3000','1000','0','25000'])}
 const detected=!example&&device==='Auto'&&res.detected?.device&&(group==='Auto'||group===res.detected.group)?res.detected:{}
 if(detected.device){G(detected.group);V(detected.device)}
 if(!model&&res.identity?.model){M(res.identity.model);detected.model=res.identity.model}
 const entries=[...log,{msg,...res,visit:offset&&!active.length?new Date().toLocaleDateString():null}]
 if(profile)await persist(entries,example?{demo:true,group:example[1],device:example[0],model:'',used:example[0]==='Washing machine'?'12000':'',prices:['1','3000','1000','0','25000']}:detected)
 T(entries);I('');F(null);K(false);Save(false)
 })
 }
 function report(kind){perform(async()=>{
 const docs=[...new Set(active.filter(x=>x.reference).map(x=>x.reference.scope+' · '+x.reference.title+' '+x.reference.url))]
 if(pro&&last.source!=='Safety'){
  const observed=new Set(active.flatMap(x=>(x.photoParts||[]).map(p=>p.id)))
  for(const p of catalog.parts.filter(x=>observed.has(x.id)))docs.push('Image candidate (unconfirmed) · '+p.id+' · '+p.role+' · '+p.review+' '+p.url)
 }
 const data={device:device==='Auto'?group:device,model,mode:pro?'Professional':'Consumer',used:usedCost,prices:values,log:active.map(x=>[x.msg,x.answer]),sources:[sources,...docs].filter(Boolean).join('\n'),outcome,demo}
 const res=await api('report/'+kind,data,vault)
 if(kind==='save'){if(profile)await persist(log);Save(true);return}
 const a=document.createElement('a');a.href=URL.createObjectURL(res);a.download='CircuitSage-Passport.'+kind;a.click();setTimeout(()=>URL.revokeObjectURL(a.href),2000)
 })}
 function dictate(){let Speech=window.SpeechRecognition||window.webkitSpeechRecognition;if(!Speech)return X('Voice input unavailable in this browser. Type instead.')
 if(!confirm('Voice recognition may send audio to your browser provider. Continue?'))return
 let rec=new Speech();rec.lang=lang==='English'?'en-PK':'ur-PK';rec.onresult=e=>I(e.results[0][0].transcript);rec.onerror=()=>X('Voice unavailable. Type instead.');rec.start()}
 if(!catalog)return <p>{err||'Opening CircuitSage…'}</p>
 const select=(label,value,opts,set,disabled=false)=><label>{label}<select aria-label={label} disabled={disabled||busy} value={value} onChange={e=>set(e.target.value)}>{opts.map(o=><option key={o}>{o}</option>)}</select></label>
 const partNotes=sources.split('\n').filter(x=>x.startsWith('TI · ')).map(x=>x+'\n').join('')
 const label=n=>n==='Account'&&!account?'Sign in':n
 const brand=<div className="brand"><Activity/>CircuitSage</div>
 const navigation=<aside aria-label="Main navigation">
 <div className="navTitle">{brand}{compact&&<button aria-label="Close menu" onClick={()=>drawer.current.close()}><CloseIcon/></button>}</div>
 <button className="new" disabled={busy} onClick={()=>{drawer.current?.close();fresh()}}><Plus/>New case</button>
 <small>{profile?'AUTO-SAVE ON':'GUEST'}</small>
 {menus.map(([n,Icon])=><button key={n} aria-current={page===n?'page':undefined} className={page===n?'active':''} onClick={()=>{drawer.current?.close();P(n);X('')}}><Icon/>{label(n)}</button>)}
 <footer><small>PAKISTAN PILOT · 5.0</small><div className="navStatus"><i className={online?'on':''}/>{online?'AI enabled':'Local guide'}</div></footer></aside>
 return <div className={dark?'shell dark':'shell'}>
 {compact?<><div className="mobileBar"><button aria-label="Open menu" aria-haspopup="dialog" aria-controls="navigation" onClick={()=>drawer.current.showModal()}><Menu/></button>{brand}<button className="new" disabled={busy} onClick={fresh}><Plus/>New case</button></div>
 <dialog id="navigation" ref={drawer} aria-label="CircuitSage menu" onClick={e=>{if(e.target===e.currentTarget)drawer.current.close()}}>{navigation}</dialog></>:navigation}
 <main><header><b>{label(page)}</b><div className="seg">{['Consumer','Professional'].map((m,i)=><button disabled={busy} key={m} className={+pro===i?'sel':''} onClick={()=>R(!!i)}>{m}</button>)}</div>
 {select('',lang,['English','Roman Urdu','اردو'],L)}<button aria-label="Theme" onClick={()=>D(!dark)}>{dark?<Sun/>:<Moon/>}</button></header>
 {err&&<div role="alert">{err}</div>}
 <div className="body"><section>
 {page==='Assistant'&&<>
 {!locked?<><div className="hero"><div><small>CIRCUITSAGE &nbsp; / &nbsp; REPAIR STUDIO</small><h1>{lang==='English'?'What needs fixing?':lang==='اردو'?'کیا مسئلہ ہے؟':'Kya masla hai?'}</h1><p>{pro?'Trace symptoms, compare evidence and prepare a service note.':'Describe the device and what changed. We’ll ask one question at a time.'}</p></div><svg className="scope" viewBox="0 0 220 160" aria-hidden="true"><g fill="none" stroke="#88efce"><circle cx="110" cy="80" r="67" opacity=".3"/><circle cx="110" cy="80" r="52" strokeDasharray="2 6"/><path d="M0 81H59L77 61L94 111L116 27L135 96L150 81H220" strokeWidth="3" strokeLinejoin="round"/><circle cx="116" cy="27" r="6" fill="#103753"/><path d="M110 0V160M0 80H220" opacity=".2"/></g></svg></div>
 <button className="demo50" disabled={busy} onClick={()=>Show(!show)}>{show?'Close demo':'Guided demo · 60 seconds →'}</button>
 {show&&<Showcase start={()=>{Show(false);send(['Washing machine','Home appliances','Meri Samsung washing machine par 5C aa raha hai.'])}}/>}
 <div className="line"><b>Explore a sample case</b><small>SIMULATED · OFFLINE</small></div><div className="examples">{examples.map(e=>{const Icon=e[3];return <button key={e[0]} disabled={busy} onClick={()=>send(e)}><Icon/><strong>{e[2]}</strong><span>{e[0]} <ChevronRight/></span></button>})}</div></>:<div className="line"><b>{device==='Auto'?'Diagnosis':device}</b><small>{demo?'SIMULATED · ':''}{done?'REVIEW':'V5.0 · '+last.stage+' · '+active.length+''}</small></div>}
 {locked&&<div className="panel"><div className="line"><b>{done?'Review':last.stage||'Interview'}</b><small>{online?'AI enabled · '+last.source:'Local only · '+last.source}</small></div><progress max="3" value={done?3:active.length>1?2:1}/><p>{online?'Local safety checks stay active. Each reply shows its source.':'Groq is off. Open AI settings to enable AI chat and optional photos.'}</p></div>}
 {log.map((t,i)=><article key={i}>{t.visit&&<h3>Follow-up · {t.visit}</h3>}<p className="me" dir="auto">{t.msg}</p><div className="answer"><Activity/><div><small>{t.source}</small><p dir="auto">{t.answer}</p>
 {!!t.photoParts?.length&&last.source!=='Safety'&&<div className="partTags"><span>Possible markings · verify package and suffix</span>{catalog.parts.filter(p=>t.photoParts.some(m=>m.id===p.id)).map(p=><a key={p.id} href={p.url} target="_blank" rel="noreferrer">{p.id} · {p.role} ↗</a>)}</div>}
 {t.usage&&<details><summary>Groq · {t.usage.total_tokens} tokens</summary><p>{t.usage.model} · Input {t.usage.prompt_tokens} · Output {t.usage.completion_tokens}</p></details>}
 {t.fallback&&<p>Local guide · {t.fallback}</p>}
 </div></div></article>)}
 {preview?.id===id&&preview.turn===log.length&&active.length>0&&<PhotoMap key={log.length} file={preview.file} regions={preview.regions}/>}
 {!!active.length&&!last.source?.startsWith('Safety')&&<div className="panel evidenceBox">
 {last.reference&&/^https:\/\/(www\.samsung\.com|www\.lg\.com|www\.bosch-home\.com|www\.ti\.com|docs\.espressif\.com|docs\.arduino\.cc|www\.raspberrypi\.com|www\.documents\.philips\.com|dl\.dell\.com)\//.test(last.reference.url)?<><small>{last.reference.scope}</small><h3><a target="_blank" rel="noreferrer" href={last.reference.url}>{last.reference.title} ↗</a></h3><p>{last.reference.note}</p></>:<small>{lang==='Roman Urdu'?'Exact manual ka match nahi mila':'No matching manufacturer reference'}</small>}
 {pro&&device==="ESP32"&&<Circuit/>}
 {pro&&last.technical&&<><small>TECHNICIAN REVIEW · UNCONFIRMED</small><h3>{last.technical[0]}</h3><p>{last.technical[1]}</p></>}
 {Object.keys(last.facts||{}).length>0&&<details><summary>Case memory · {Object.keys(last.facts).length} observations</summary>{Object.entries(last.facts).map(([k,v])=><p key={k}><b>{k}</b> · {v}</p>)}</details>}</div>}
 {busy&&<p>Reviewing…</p>}<div ref={bottom}/>
 {!done?<div className="composer">{last?.quickReply&&<div className="line">{(lang==='Roman Urdu'?['Haan','Nahi','Pata nahi']:lang==='English'?['Yes','No','Unsure']:['ہاں','نہیں','معلوم نہیں']).map(x=><button key={x} disabled={busy||!!input} onClick={()=>send(null,x)}>{x}</button>)}</div>}<textarea aria-label="Message" value={input} maxLength={600} onChange={e=>I(e.target.value)} onKeyDown={e=>{if(e.key==='Enter'&&!e.shiftKey){e.preventDefault();send()}}} placeholder={locked?'Your answer…':'Mera microwave on nahi ho raha…'} dir="auto"/>
 {photo&&<><p>Use an existing, clear crop. Hide serial numbers and personal details. Never open equipment for a photo.</p><label><input type="checkbox" checked={consent} onChange={e=>K(e.target.checked)}/> Send {photo.name} to Groq <button onClick={()=>F(null)}>Remove</button></label></>}
 <div className="line"><input type="file" hidden ref={upload} accept="image/png,image/jpeg" onChange={e=>{F(e.target.files[0]);K(false);e.target.value=''}}/><button title="Attach photo" onClick={()=>online?upload.current.click():P('AI settings')}><Paperclip/></button><button title="Voice input" onClick={dictate}><Mic/></button><span>{online?'Groq · shares conversation':'Local guide'}</span><button className="primary" disabled={busy||!input.trim()} onClick={()=>send()}>Send <ArrowUp/></button></div></div>:<div className="panel"><h2>Technician handoff</h2>{last.source!=='Safety'&&<button onClick={()=>{Offset(log.length);O('Unresolved');Save(false);U(['1','','','','']);Used('');I('')}}>Start follow-up</button>}<h3>{lang==='Roman Urdu'?'Asal masla':'Reported issue'}</h3><p dir="auto">{active[0]?.msg}</p>
 <h3>{lang==='Roman Urdu'?'Aapki maloomat':'Reported observations'}</h3>
 <div className="grid2">{Object.entries(last.facts||{}).map(([k,v])=><div className="panel" key={k}><small>{k}</small><p dir="auto">{v}</p></div>)}</div>
 {last.evidence?.length>0&&<div className="panel"><h3>{lang==='Roman Urdu'?'Jaizay ki wajah':'Evidence review'}</h3>{last.evidence.map(x=><p key={x}>{x}</p>)}<p>{lang==='Roman Urdu'?'Kisi part ki kharabi ki tasdeeq nahi hui. Pehle service ka likha hua kharcha lein.':'Unverified. Request a service estimate first.'}</p></div>}
 <div style={{borderLeft:'4px solid '+(last.source==='Safety'?'#dc573c':'#139583'),paddingLeft:14}}><b>{last.source==='Safety'?'Safety review required':'Repairability · pending inspection'}</b><p>{device} · {model||'Model unconfirmed'} · {last.source}</p></div>
 <h3>{last.source==='Safety'?'Safety · stop':lang==='Roman Urdu'?'Ibtidai jaiza · tasdeeq baqi hai':'Preliminary assessment'}</h3><p dir="auto" style={{whiteSpace:'pre-line'}}>{last.answer}</p><button onClick={()=>P('Workshop')}>Compare repair, used & new →</button>
 {select('Outcome',outcome,['Unresolved','Referred to technician','Repaired','Replaced'],O,saved)}
 <div className="line"><button className="primary" disabled={saved||busy} onClick={()=>report('save')}>{saved?'Saved':'Save case'}</button><button onClick={()=>report('html')}>HTML</button>{!/[\u0600-\u06ff]/.test(JSON.stringify(log))&&<button onClick={()=>report('pdf')}>PDF</button>}</div><p>Saving includes chat text and evidence. Photos stay out of the passport.</p></div>}
 {active.length>1&&!saved&&last.source!=='Safety'&&<button disabled={busy} onClick={()=>{I(last.msg);T(log.slice(0,-1))}}>Edit last answer</button>}
 </>}
{page==='Workshop'&&<><h1>Workshop</h1><p>{target} · Same case as Assistant</p>
 <AudioReview key={id}/>
 <Bench49 guides={catalog.guides} codes={catalog.codes||[]} device={target}/>
 <Meter log={log}/>
 {catalog.parts&&<Explorer parts={catalog.parts} disabled={!active.length||saved||busy||last?.source?.startsWith('Safety')} sources={sources} attach={p=>perform(async()=>{const next=sources+'\nTI · '+p.id+' · '+p.role+' '+p.url+'\n';if(profile)await persist(log,{sources:next});Z(next)})}/>}
<div className="panel"><h2>Repair or replace?</h2><p>{demo?'Simulated quote':'Your prices'} · PKR · Leave unknown costs blank</p><div className="grid2">{['Quantity','Part price','Labour','Fees','New device'].map((l,i)=><label key={l}>{l}<input type="number" min={i?0:1} value={prices[i]} disabled={saved} onChange={e=>U(prices.map((x,j)=>j===i?e.target.value:x))}/></label>)}</div>
<label>Used / refurbished · PKR<input type="number" min="0" value={used} disabled={saved} onChange={e=>Used(e.target.value)}/></label>
{[['Repair',total],['Used',usedCost],['New',repl]].map(([label,v])=><div key={label}><p>{label} · {money(v)}</p>{v!=null&&<progress value={v} max={Math.max(total,repl,usedCost,1)}/>}</div>)}
<p>{[total,repl,usedCost].some(x=>x==null||x<0)||qty<1?'Collect all three quotes before deciding.':(total<=Math.min(repl,usedCost)?'Repair is among the cheapest. Ask whether the fault can be serviced with a warranty.':usedCost<=repl?'Used costs less than repair. Ask the shop about a tested trade-in, return period and warranty.':'New costs less than repair and used. Confirm equivalent specifications and warranty first.')}</p>
<p>Pehle technician se service ka poochhein. Agar mumkin na ho to tested purana device aur exchange ki final qeemat lein.</p>
{profile&&locked&&<button disabled={busy} onClick={()=>perform(async()=>{await persist(log);X('Quote saved to case')})}>Save quote to case</button>}</div>
<div className="panel"><h2>Model evidence</h2><p>Enter the exact model in Case details. Match a PDF for any device. Built-in links cover five reference models.</p>
<input type="file" accept=".pdf" onChange={e=>{W(e.target.files[0]);Z(partNotes)}}/><input placeholder="Search manual for…" value={query} onChange={e=>N(e.target.value)}/>
<button className="primary" disabled={!manual||!query||!model||busy||saved} onClick={()=>perform(async()=>{if(manual.size>15728640)throw Error('Use a PDF under 15 MB');const r=await api('manual',{data:await file64(manual),model,query});Z(partNotes+r.mode+' · '+r.hash.slice(0,12)+'\n'+(r.hits.join('\n')||'No relevant passages'))})}>Search PDF</button><p style={{overflowWrap:"anywhere",whiteSpace:"pre-line"}}>{sources}</p>
{catalog.sources.filter(x=>!model||model.toLowerCase()===x.model.toLowerCase()).map(x=><p key={x.model}><a href={x.url} target="_blank" rel="noreferrer">{x.model} · {x.title}</a></p>)}</div><button onClick={()=>P('Assistant')}>Return to diagnosis →</button></>}
{page==='Virtual Lab'&&lab&&<><h1>Virtual Lab</h1><Circuit/><h2>Find the hidden fault</h2><p>Simulated training · No physical hardware</p><div className="panel"><p>Three possible causes start equally likely. Reveal a clue to see which cause fits best. These weights are illustrative.</p>
<button onClick={()=>{Seed(seed+1);Step(0)}}>New scenario · {seed}</button>{select('Device / board',catalog.lab[board],catalog.lab,x=>{Board(catalog.lab.indexOf(x));Step(0)})}
{lab.ranks.map(([n,w])=><div key={n}><p>{n} · {(100*w).toFixed(1)}%</p><progress value={w} max="1"/></div>)}
{lab.steps.map(([n,y])=><p key={n}>{n} — {y?'Yes':'No'}</p>)}
{lab.fault?<h2>Simulated fault · {lab.fault}</h2>:<button className="primary" onClick={()=>Step(step+1)}>Reveal clue {step+1} of 3</button>}<button onClick={()=>Step(0)}>Reset</button></div></>}
 {page==='Account'&&<div className="account"><div className="hero"><div><small>CIRCUITSAGE / ACCOUNT</small><h1>{account?account.name:'Your repair records'}</h1><p>{hosted?'Private account workspace':'Local account · saved on this computer'}</p></div><UserRound size={52}/></div>
 {account?<div className="panel"><h2>{account.pro?'Professional':'Consumer'} workspace</h2><p>{cases.length} saved conversations · Session expires after 8 hours.</p><button className="primary" onClick={()=>P('History')}>View history</button><button onClick={signout}>Sign out</button>{!account.name.startsWith('google:')&&<><h3>Password recovery</h3><p>Save this single-use code privately. Generating a new one cancels the previous code.</p><label>Current password<input type="password" autoComplete="current-password" maxLength={128} value={password} onChange={e=>Password(e.target.value)}/></label><button disabled={busy||password.length<12} onClick={()=>perform(async()=>{Backup('');try{Backup((await api('member/backup/code',{password},auth)).code)}finally{Password('')}})}>Generate recovery code</button>{backup&&<p><code>{backup}</code></p>}</>}</div>:<form className="panel" onSubmit={e=>{e.preventDefault();if(reset){perform(async()=>{await api('member/backup/reset',{name:username,password,code:code.trim()});Reset(false);Code('');Password('');X('Password changed. Sign in and generate a new recovery code.')});return}if(locked&&!confirm('Signing in resets this workspace. Save guest work first. Continue?'))return;perform(async()=>{await api('member/auth/'+(register?'register':'login'),{name:username,password,pro});Password('');location.reload()})}}>
 <div className="seg"><button type="button" className={!register?'sel':''} onClick={()=>{Register(false);Reset(false)}}>Sign in</button><button type="button" className={register?'sel':''} onClick={()=>{Register(true);Reset(false)}}>Create account</button></div>
 <label>Username<input autoComplete="username" required pattern="[a-zA-Z0-9_\-]{3,32}" value={username} onChange={e=>Username(e.target.value)}/></label>
 {reset&&<label>Recovery code<input type="password" required value={code} onChange={e=>Code(e.target.value)}/></label>}<label>{reset?'New password':'Password'}<input type="password" autoComplete={register?'new-password':'current-password'} required minLength={12} maxLength={128} value={password} onChange={e=>Password(e.target.value)}/></label>
 <p>{register?'Use 3–32 letters, numbers, underscores or hyphens. Choose a unique password of at least 12 characters. After signing in, generate your private recovery code. Your selected mode will be saved.':'Enter your account details. Legacy recovery keys still work under History on your original computer.'}</p>
 <button disabled={busy} className="primary">{reset?'Reset password':register?'Register and sign in':'Continue'} <ArrowUp/></button><button type="button" onClick={()=>{Register(false);Reset(!reset);Password('')}}>{reset?'Back to login':'Forgot password?'}</button>{!reset&&<div ref={googleButton}/>}</form>}</div>}
{page==='History'&&<><h1>Repair history</h1>
{account?<div className="line"><b>{account.name} · Private records</b><button onClick={signout}>Sign out</button></div>:hosted?<button className="primary" onClick={()=>P("Account")}>Sign in to save</button>:<><div className="panel">{profile?<><h2>{profile.name} · {profile.pro?'Professional':'Consumer'}</h2><p>Auto-save active on this computer. Save your recovery key privately.</p><button disabled={busy} onClick={()=>{sessionStorage.removeItem('csVault');location.reload()}}>Sign out</button></>:<><h2>Local profile</h2><input placeholder="Display name" value={name} maxLength={50} onChange={e=>Name(e.target.value)}/><p>Uses your selected mode. Saves future chat text on this computer. Anyone with your recovery key can access it.</p><button className="primary" disabled={!name.trim()||busy} onClick={()=>perform(async()=>{await api('workspace',{id:'profile',body:{name,pro}},vault);if(locked)await persist(log);await refresh(token)})}>Create profile</button></>}</div><p>Saved on this computer. Keep your key private to reopen cases after closing the tab.</p><details className="panel"><summary>Recovery key</summary><p>{token}</p><input type="password" placeholder="Previous recovery key" value={restore} onChange={e=>Restore(e.target.value)}/><button onClick={()=>perform(async()=>{const r=await api('history',null,{'X-Vault':restore});const rows=await api('workspace',null,{'X-Vault':restore});if(!r.length&&!rows.length)throw Error('No matching records');fresh();P("History");A("");H("");Vision(false);Token(restore);R(!!rows.find(x=>x.id==="profile")?.body.pro);Restore('');List(r)})}>Restore</button></details>
</>}
<h2>Conversations</h2>{cases.map(row=><div key={row.id} className="panel"><b>{row.body.device} · {row.body.model} · {row.body.date}</b><p>{row.body.log[0].msg}</p><button disabled={busy} className="primary" onClick={()=>resume(row)}>Resume case</button><button disabled={busy} onClick={()=>perform(async()=>{if(confirm('Delete conversation? Saved passports remain separate.')){await api('workspace/'+row.id,null,vault,'DELETE');if(id===row.id){fresh();P('History')}await refresh(token)}})}>Delete chat</button></div>)}<h2>Passport snapshots</h2>{!history.length&&<p>No saved cases in this session.</p>}{history.map(r=><details key={r.Case} className="panel"><summary>{r.Model} · {r.Device} · {r['Generated UTC'].slice(0,10)}</summary>{Object.entries(r).map(([k,v])=><p key={k}><b>{k}</b><br/>{String(v)}</p>)}<button onClick={()=>{if(confirm('Delete this saved case?'))perform(async()=>{await api('history/'+r.Case,null,vault,'DELETE');List(history.filter(x=>x!==r))})}}>Delete case</button></details>)}</>}
{page==='AI settings'&&<div className="panel"><h2>AI assistance</h2><p>No personal API key needed. The local guide works without an account.</p>{!account?<button className="primary" onClick={()=>P('Account')}>Sign in</button>:!catalog.ai?<p>Cloud AI is not configured yet. Local guidance is available.</p>:<><p>Enabling AI shares your case, recent messages and approved photos with Groq. Avoid personal details. Limit of 15 requests per account each day.</p><button className="primary" onClick={()=>{AI(!ai);F(null);K(false);P('Assistant')}}>{ai?'Use local guide':'Enable AI for this session'}</button></>}</div>}
</section>
{['Assistant','Workshop'].includes(page)&&<div className="rail"><div className="panel"><div className="line"><b>Case details</b><PanelRight/></div>
{select('Category',group,['Auto',...Object.keys(catalog.groups)],x=>{G(x);V('Auto');M('');Z('')},locked)}
{select('Device',device,['Auto',...(catalog.groups[group]||[]),'Other / custom'],x=>{V(x);M('');Z('')},locked)}
<label>Device name / model<input placeholder="Optional" value={model} maxLength={70} disabled={busy||saved} onChange={e=>{M(e.target.value);Z(partNotes)}}/></label>
<b>Diagnosis</b><div className="seg"><button className={quick?'sel':''} disabled={locked} onClick={()=>Q(true)}>Quick</button><button className={!quick?'sel':''} disabled={locked} onClick={()=>Q(false)}>Deep</button></div><p>{quick?'Short interview before review.':'Follow-up questions as needed.'}</p>
<button onClick={()=>P(page==='Workshop'?'Assistant':'Workshop')}><FileText/>{page==='Workshop'?'Open assistant':'Manuals & quote'}<ChevronRight/></button></div>
<div className="safe"><ShieldCheck/><b>Safety first</b><p>Describe past observations only. If there is smoke, sparking or shock, keep clear and seek qualified help.</p></div></div>}
</div></main></div>
}
createRoot(document.getElementById('root')).render(<App/>)
