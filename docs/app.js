const $=id=>document.getElementById(id);
const ids=['cap','front','beta_g','ell_g','trigger','duration','db','neighbor','kappa','slow','H','beta_h','O','K','beta_o','beta_k'];
const defaults=Object.fromEntries(ids.map(id=>[id,$(id).value]));
const descriptions={nominal:'The UAV approaches, slows near the endpoint, and holds position.',calm:'One imposed calmness interruption requests retreat. After the animal settles, the UAV can retry.',sound:'A temporary sound increase changes the acoustic contribution. A large enough adverse change requests retreat.',neighbor:'At the trigger distance, companion spacing increases by its initial value, then recovers. The initially solitary animal has no companion change.',absence:'The grouped animal temporarily loses all companions. Its initial social reference stays fixed through retreat and retry.',repeated_calm:'Calmness is interrupted on each attempt. The controller can retry twice before ending the encounter.'};
const units={cap:' m/s',ell_g:' m',trigger:' m',duration:' s',db:' dB',neighbor:' m',slow:' m'};
const colors=['#087f81','#a66616'];
const stateColors={OBSERVE:'#687b80',APPROACH:'#087f81',HOLD:'#39794e',RETREAT:'#a45b23',END:'#a44444'};
let worker,ready=false,result=null,time=0,total=1,playing=false,lastTick=null,request=0,debounce;
const reduced=matchMedia('(prefers-reduced-motion: reduce)').matches;
function values(){return {...Object.fromEntries(ids.map(id=>[id,Number($(id).value)])),scenario:$('scenario').value};}
function labels(){ids.forEach(id=>{if($(id+'-out'))$(id+'-out').textContent=Number($(id).value).toFixed(['H','duration','db'].includes(id)?0:2)+(units[id]||'');});$('scenario-description').textContent=descriptions[$('scenario').value];}
function queue(){labels();if(!ready)return;playing=false;clearTimeout(debounce);$('status').textContent='Updating simulation…';debounce=setTimeout(run,450);}
ids.forEach(id=>{$(id).addEventListener('input',queue);});$('scenario').addEventListener('change',queue);
document.querySelectorAll('[data-preset]').forEach(b=>b.onclick=()=>{$('scenario').value=b.dataset.preset;queue();});
$('reset').onclick=()=>{for(const id of ids)$(id).value=defaults[id];$('scenario').value='calm';queue();};
$('run').onclick=run;
function run(){if(!ready)return;clearTimeout(debounce);playing=false;const id=++request;$('status').textContent='Running both encounters…';$('run').textContent='Running…';worker.postMessage({id,options:values()});}
function fail(error){$('status').textContent='The model could not load. Check your internet connection and reload the page. '+error;$('run').textContent='Reload page';$('run').disabled=false;$('run').onclick=()=>location.reload();}
try{
  worker=new Worker('worker.js',{type:'module'});
  worker.onmessage=({data})=>{
    if(data.type==='error'){fail(data.error);return;}
    if(data.type==='ready'){ready=true;$('run').disabled=false;run();return;}
    if(data.id!==request)return;
    result=data.result;total=Math.max(...result.map(r=>r.summary.completion_s));time=0;playing=false;lastTick=null;
    $('play').disabled=$('scrub').disabled=$('download').disabled=false;
    $('run').textContent='Run simulation';$('status').textContent='Ready. Drag the timeline or click an event to explore.';
    buildMilestones();metrics();explain();draw();
  };
  worker.onerror=e=>fail(e.message);
}catch(e){fail(e.message);}
labels();
function row(run,t=time){return run.rows[Math.min(run.rows.length-1,Math.max(0,Math.floor(t/run.config.dt+1e-7)))];}
function fit(canvas){const rect=canvas.getBoundingClientRect(),dpr=devicePixelRatio||1;const w=Math.round(rect.width*dpr),h=Math.round(rect.height*dpr);if(canvas.width!==w||canvas.height!==h){canvas.width=w;canvas.height=h;}const ctx=canvas.getContext('2d');ctx.setTransform(dpr,0,0,dpr,0,0);ctx.clearRect(0,0,rect.width,rect.height);return [ctx,rect.width,rect.height];}
function text(c,s,x,y,size=11,color='#617378',align='left',weight=400){c.fillStyle=color;c.font=`${weight} ${size}px "DM Sans", sans-serif`;c.textAlign=align;c.fillText(s,x,y);}
function line(c,x,y,x2,y2,color,width=1,dash=[]){c.beginPath();c.strokeStyle=color;c.lineWidth=width;c.setLineDash(dash);c.moveTo(x,y);c.lineTo(x2,y2);c.stroke();c.setLineDash([]);}
function round(c,x,y,w,h,r=7,fill='#fff',stroke=null){c.beginPath();c.roundRect(x,y,w,h,r);c.fillStyle=fill;c.fill();if(stroke){c.strokeStyle=stroke;c.lineWidth=1;c.stroke();}}
function cow(c,x,y,size=1,alpha=1){c.save();c.translate(x,y);c.scale(size,size);c.globalAlpha=alpha;round(c,-10,-24,22,48,10,'#c9d4cd','#779086');round(c,-8,-27,18,16,7,'#eff2e9','#779086');c.fillStyle='#71887b';c.beginPath();c.ellipse(-3,-4,6,10,-.5,0,7);c.fill();c.beginPath();c.ellipse(4,14,5,6,.5,0,7);c.fill();line(c,-10,-19,-16,-23,'#779086',3);line(c,11,-19,16,-23,'#779086',3);line(c,1,24,5,34,'#779086',2);c.restore();}
function drone(c,x,y,color,retreat=false){c.save();c.translate(x,y);c.shadowColor='#1b3c3b22';c.shadowBlur=10;line(c,-13,-11,13,11,color,3);line(c,-13,11,13,-11,color,3);for(const [xx,yy] of [[-14,-12],[14,12],[-14,12],[14,-12]]){c.fillStyle='#fff';c.strokeStyle=color;c.lineWidth=2;c.beginPath();c.ellipse(xx,yy,10,7,0,0,Math.PI*2);c.fill();c.stroke();line(c,xx-6,yy,xx+6,yy,color,1);}round(c,-7,-8,14,16,4,color);c.fillStyle=color;c.beginPath();c.moveTo(retreat?-28:28,0);c.lineTo(retreat?-21:21,-4);c.lineTo(retreat?-21:21,4);c.fill();c.restore();}
function scene(){const [c,w,h]=fit($('scene'));const left=32,right=w-86,span=right-left,scale=span/5.4;const px=d=>right-d*scale;const xs=px(Math.sqrt(25-.25**2)),xe=px(Math.sqrt(.6**2-.25**2));const laneH=h/2;
  for(let i=0;i<2;i++){
    const run=result?.[i],r=run?row(run):null,y=laneH*i+laneH*.53;
    round(c,0,laneH*i+3,w,laneH-10,9,i===0?'#f0f7f4':'#faf5ec');
    text(c,i===0?'GROUPED ANIMAL':'SOLITARY ANIMAL',16,laneH*i+23,10,colors[i],'left',700);
    const state=r?.state||'OBSERVE',badge=state==='RETREAT'?`${state} · ${r.phase==='BRAKE'?'BRAKING':'WITHDRAWING'}`:state;
    text(c,badge,w-15,laneH*i+23,10,stateColors[state],'right',700);
    if(r){let observation=r.calm?'Animal calm':'CALMNESS LOST';const on=run.summary.scenario_onsets.some(t=>r.time>=t&&r.time<t+Number($('duration').value));if(on&&$('scenario').value==='sound')observation=`Sound +${$('db').value} dB`;if(on&&i===0&&$('scenario').value==='neighbor')observation=`Companion distance ${2*Number($('neighbor').value)} m`;if(on&&i===0&&$('scenario').value==='absence')observation='Companions absent';text(c,observation,16,laneH*i+43,10,r.calm?'#617378':'#a44444');}
    // Top view, with the designated animal surface at zero.
    c.fillStyle='#e1e8e1';c.fillRect(px(.34),y-28,.34*scale,56);
    line(c,xs,y,right,y,'#d2ded8',2,[4,5]);line(c,xe,y-28,xe,y+28,'#758f83',1.5,[3,3]);
    if(r){line(c,xs,y,px(r.rho),y,colors[i],3);drone(c,px(r.rho),y,colors[i],r.closing_speed<-.001);}
    else drone(c,xs,y,colors[i]);
    cow(c,right+18,y,.8);if(i===0){const on=run?.summary.scenario_onsets.some(t=>r.time>=t&&r.time<t+Number($('duration').value));const absent=on&&$('scenario').value==='absence';const spread=on&&$('scenario').value==='neighbor'?43:26;if(!absent){cow(c,right+48,y-spread,.48,.75);cow(c,right+48,y+spread,.48,.75);}}
    text(c,'start',xs,y+43,9);text(c,'endpoint',xe,y+43,9,'#617378','center');
    if(r){text(c,`${r.d.toFixed(2)} m  ·  ${Math.abs(r.closing_speed).toFixed(3)} m/s`,16,laneH*(i+1)-20,11,colors[i],'left',600);text(c,`C ${r.score.toFixed(3)}  ·  G ${r.G.toFixed(2)}  ·  B ${r.B.toFixed(2)}`,w-15,laneH*(i+1)-20,11,colors[i],'right');}
  }
  text(c,'Top view. UAV corridor position is to scale. Animal symbols are enlarged.',w/2,h-1,8,'#7b8a87','center');
}
function breakdown(){const [c,w,h]=fit($('breakdown'));const left=105,right=w-85,zero=left+(right-left)*.42,unit=(right-left)*.35;
  line(c,zero,12,zero,h-12,'#c6d2cc',1,[3,3]);
  for(let i=0;i<2;i++){
    const run=result[i],r=row(run),y=30+i*79;const parts=[['Baseline',run.config.w0,'#aebdb5'],['Acoustic',-run.config.ws*r.p_S,'#bd8059'],['Context',run.config.wb*r.B,colors[i]]];
    text(c,run.label,0,y+13,12,colors[i],'left',700);text(c,'C '+r.score.toFixed(3),w,y+13,17,colors[i],'right',700);
    for(let j=0;j<3;j++){const [name,value,color]=parts[j],yy=y-7+j*18;const len=Math.abs(value)*unit;round(c,value>=0?zero:zero-len,yy,Math.max(1,len),10,3,color);text(c,`${name} ${value>=0?'+':''}${value.toFixed(2)}`,value>=0?zero+len+7:zero-len-7,yy+9,9,'#617378',value>=0?'left':'right');}
  }
  $('live-values').textContent=`Internal index: grouped ${(result[0].config.w0-result[0].config.ws*row(result[0]).p_S+result[0].config.wb*row(result[0]).B).toFixed(3)}, solitary ${(result[1].config.w0-result[1].config.ws*row(result[1]).p_S+result[1].config.wb*row(result[1]).B).toFixed(3)}. The logistic mapping produces C.`;
}
function chart(id,key,lo,hi,tickFormat,reference=null){const [c,w,h]=fit($(id));const m={l:39,r:10,t:12,b:25},pw=w-m.l-m.r,ph=h-m.t-m.b;const xx=t=>m.l+pw*t/total,yy=v=>m.t+ph*(1-(v-lo)/(hi-lo));
  if(result)for(const onset of result[0].summary.scenario_onsets){const duration=Number($('duration').value);c.fillStyle='#e7d8bf70';c.fillRect(xx(onset),m.t,xx(Math.min(total,onset+duration))-xx(onset),ph);}
  for(let k=0;k<=4;k++){const v=lo+(hi-lo)*k/4,y=yy(v);line(c,m.l,y,w-m.r,y,'#e9eeeb');text(c,tickFormat(v),m.l-7,y+3,9,'#74827e','right');}
  for(let k=0;k<=4;k++){const t=total*k/4;text(c,Math.round(t)+'s',xx(t),h-5,9,'#74827e','center');}
  if(reference!==null)line(c,m.l,yy(reference),w-m.r,yy(reference),'#a44444',1,[4,4]);
  if(result)for(let i=0;i<2;i++){
    c.save();c.beginPath();c.rect(m.l,m.t,pw,ph);c.clip();c.beginPath();c.strokeStyle=colors[i];c.lineWidth=2;c.setLineDash(i?[5,4]:[]);
    let first=true;for(const r of result[i].rows){if(r[key]===null)continue;const x=xx(r.time),y=yy(r[key]);if(first){c.moveTo(x,y);first=false;}else c.lineTo(x,y);}c.stroke();c.setLineDash([]);
    const r=row(result[i]);c.beginPath();c.arc(xx(Math.min(time,result[i].summary.completion_s)),yy(r[key]),3.5,0,Math.PI*2);c.fillStyle=colors[i];c.fill();c.restore();
  }
  line(c,xx(time),m.t,xx(time),m.t+ph,'#18393a55',1);
}
function draw(){scene();if(!result)return;breakdown();$('clock').textContent=time.toFixed(1)+' s';$('scrub').value=Math.round(time/total*1000);$('play').textContent=playing?'Ⅱ Pause':'▶ Play';
  chart('distance','d',0,5.5,v=>v.toFixed(1),.6);chart('score','score',0,1,v=>v.toFixed(2));
  const vmax=Math.max(Number($('cap').value)*1.05,.11);chart('velocity','closing_speed',-vmax,vmax,v=>v.toFixed(2),0);
  const max=Math.max(.12,...result.map(r=>r.summary.max_D*1.15));chart('adverse','D',0,max,v=>v.toFixed(2),.08);
}
function metrics(){const g=result[0].summary,s=result[1].summary;const status=r=>r.success?'Endpoint reached':r.end_reason==='retry_limit'?'Retry limit reached':r.end_reason==='deadline'?'Waiting at deadline':r.end_reason.replaceAll('_',' ');
  $('metrics').innerHTML=`<div class="metric"><span>Outcome</span><strong>${g.success&&s.success?'Both reached endpoint':'Compare encounters'}</strong><small>Grouped: ${status(g)} · Solitary: ${status(s)}</small></div><div class="metric"><span>Completion / end time</span><strong>${g.completion_s.toFixed(1)} / ${s.completion_s.toFixed(1)} s</strong><small>Grouped / solitary</small></div><div class="metric"><span>Retreats / retries</span><strong>${g.retreats} / ${g.retries} &nbsp; · &nbsp; ${s.retreats} / ${s.retries}</strong><small>Grouped &nbsp; · &nbsp; Solitary</small></div>`;
}
function buildMilestones(){const names={approach_started:'Approach',retreat_requested:'Brake',retreat_withdraw:'Retreat',retreat_completed:'Retreat complete',hold_entered:'Hold',end:'End'};const list=[];
  for(let i=0;i<2;i++)for(const e of result[i].summary.events){if(!names[e.kind])continue;const existing=list.find(x=>x.kind===e.kind&&Math.abs(x.time-e.time)<.05);if(existing)existing.label='Both: '+names[e.kind];else list.push({...e,label:(i?'Solitary: ':'Grouped: ')+names[e.kind]});}
  list.sort((a,b)=>a.time-b.time);$('milestones').replaceChildren(...list.slice(0,16).map(e=>{const b=document.createElement('button');b.textContent=`${e.label} ${e.time.toFixed(1)}s`;b.onclick=()=>{time=e.time;playing=false;draw();};return b;}));
}
function explain(){const a=values(),g=result[0].summary,s=result[1].summary;let message;
  if(a.scenario==='nominal')message='With unchanged companion spacing, G stays zero. The grouped and solitary trajectories overlap. The score still changes as sound increases nearer the animal.';
  else if(a.scenario==='calm'||a.scenario==='repeated_calm')message='Loss of calmness is a separate observation input. It requests retreat even if the Comfort Score has not dipped. The UAV brakes before withdrawing along the same corridor.';
  else if(a.scenario==='sound')message='The imposed sound increase lowers the Comfort Score and raises the adverse-change signal. Returning to the original sound level allows reassessment and, when needed, retry.';
  else message='Only the grouped encounter changes its social contribution. The solitary animal starts with G = 0 and keeps that reference. A brief score dip can precede braking because sound exposure increases slightly while the UAV slows to a stop.';
  if(g.retreats===0&&s.retreats===0&&a.scenario!=='nominal')message+=' With these settings, neither encounter completes a retreat.';
  $('insight').textContent=message;
}
$('play').onclick=()=>{if(time>=total)time=0;playing=!playing;lastTick=null;draw();};$('scrub').oninput=()=>{time=Number($('scrub').value)/1000*total;playing=false;draw();};
function frame(stamp){if(playing&&result){if(lastTick!==null)time=Math.min(total,time+(stamp-lastTick)/1000*Number($('speed').value));if(time>=total)playing=false;draw();}lastTick=stamp;requestAnimationFrame(frame);}requestAnimationFrame(frame);
new ResizeObserver(()=>draw()).observe($('scene'));
$('download').onclick=()=>{const blob=new Blob([JSON.stringify({settings:values(),encounters:result},null,2)],{type:'application/json'}),url=URL.createObjectURL(blob),a=document.createElement('a');a.href=url;a.download='uav-approach-simulation.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);};
draw();
