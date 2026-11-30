const $=id=>document.getElementById(id);
const ids=['cap','front','beta_g','ell_g','trigger','duration','db','neighbor','kappa','slow','H','beta_h','O','K','beta_o','beta_k'];
const defaults=Object.fromEntries(ids.map(id=>[id,$(id).value]));
const descriptions={nominal:'The UAV approaches, slows near the endpoint, and holds position.',calm:'One imposed calmness interruption requests retreat. After the animal settles, the UAV can retry.',sound:'A temporary sound increase changes the acoustic contribution. A large enough adverse change requests retreat.',neighbor:'At the trigger distance, companion spacing increases by its initial value, then recovers. The initially solitary animal has no companion change.',low_sound:'A 2 dB sound increase is below the 0.08 adverse-change threshold at the example settings. The UAV continues approaching.',persistent_sound:'A sound increase remains active. If it crosses the threshold, the UAV retreats and waits for recovery.',absence:'The grouped animal temporarily loses all companions. Its initial social reference stays fixed through retreat and retry.',repeated_calm:'Calmness is interrupted on each attempt. The controller can retry twice before ending the encounter.'};
const units={cap:' m/s',ell_g:' m',trigger:' m',duration:' s',db:' dB',neighbor:' m',slow:' m'};
const colors=['#087f81','#a66616'];
const stateColors={OBSERVE:'#687b80',APPROACH:'#087f81',HOLD:'#39794e',RETREAT:'#a45b23',END:'#a44444'};
let worker,ready=false,result=null,time=0,total=1,playing=false,lastTick=null,request=0,debounce,submitted=null,settings=null;

function values(){return {...Object.fromEntries(ids.map(id=>[id,Number($(id).value)])),scenario:$('scenario').value};}
function labels(){ids.forEach(id=>{if($(id+'-out'))$(id+'-out').textContent=Number($(id).value).toFixed(['H','duration','db'].includes(id)?0:2)+(units[id]||'');});$('scenario-description').textContent=descriptions[$('scenario').value];document.querySelectorAll('[data-preset]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.preset===$('scenario').value)));$('duration').disabled=$('scenario').value==='persistent_sound';if($('duration').disabled)$('duration-out').textContent='Persistent';}
function queue(){labels();if(!ready)return;playing=false;clearTimeout(debounce);$('status').textContent='Updating simulation…';debounce=setTimeout(run,450);}
function chooseScenario(key){$('scenario').value=key;if(key==='low_sound'){$('db').value=2;$('duration').value=3;}if(key==='persistent_sound')$('db').value=12;if(key==='calm'||key==='repeated_calm'||key==='neighbor'||key==='absence')$('duration').value=3;queue();}
ids.forEach(id=>{$(id).addEventListener('input',queue);});$('scenario').addEventListener('change',()=>chooseScenario($('scenario').value));
document.querySelectorAll('[data-preset]').forEach(b=>b.onclick=()=>chooseScenario(b.dataset.preset));
$('reset').onclick=()=>{for(const id of ids)$(id).value=defaults[id];$('scenario').value='neighbor';queue();};
$('run').onclick=run;
function run(){if(!ready)return;clearTimeout(debounce);playing=false;const id=++request;$('status').textContent='Running scenarios and undisturbed comparisons…';$('run').textContent='Running…';submitted=values();worker.postMessage({id,options:submitted});}
function fail(error){$('status').textContent='The model could not load. Check your internet connection and reload the page. '+error;$('run').textContent='Reload page';$('run').disabled=false;$('run').onclick=()=>location.reload();}
try{
  worker=new Worker('worker.js?v=2',{type:'module'});
  worker.onmessage=({data})=>{
    if(data.type==='error'){fail(data.error);return;}
    if(data.type==='ready'){ready=true;$('run').disabled=false;run();return;}
    if(data.id!==request)return;
    result=data.result;settings=submitted;total=result[0].view_end;time=0;playing=false;lastTick=null;
    $('play').disabled=$('scrub').disabled=$('download').disabled=false;
    $('run').textContent='Run simulation';$('status').textContent='Ready. Drag the timeline or click an event to explore.';
    buildMilestones();metrics();explain();draw();
  };
  worker.onerror=e=>fail(e.message);
}catch(e){fail(e.message);}
labels();
function row(run,t=time){return run.rows[Math.min(run.rows.length-1,Math.max(0,Math.floor(t/(run.config?.dt||.1)+1e-7)))];}
function fit(canvas){const rect=canvas.getBoundingClientRect(),dpr=devicePixelRatio||1;const w=Math.round(rect.width*dpr),h=Math.round(rect.height*dpr);if(canvas.width!==w||canvas.height!==h){canvas.width=w;canvas.height=h;}const ctx=canvas.getContext('2d');ctx.setTransform(dpr,0,0,dpr,0,0);ctx.clearRect(0,0,rect.width,rect.height);return [ctx,rect.width,rect.height];}
function text(c,s,x,y,size=11,color='#617378',align='left',weight=400){c.fillStyle=color;c.font=`${weight} ${size}px "DM Sans", sans-serif`;c.textAlign=align;c.fillText(s,x,y);}
function line(c,x,y,x2,y2,color,width=1,dash=[]){c.beginPath();c.strokeStyle=color;c.lineWidth=width;c.setLineDash(dash);c.moveTo(x,y);c.lineTo(x2,y2);c.stroke();c.setLineDash([]);}
function round(c,x,y,w,h,r=7,fill='#fff',stroke=null){c.beginPath();c.roundRect(x,y,w,h,r);c.fillStyle=fill;c.fill();if(stroke){c.strokeStyle=stroke;c.lineWidth=1;c.stroke();}}
function cow(c,x,y,size=1,alpha=1){c.save();c.translate(x,y);c.scale(size,size);const f=Number($('front').value);c.rotate(f===1?-Math.PI/2:f===0?Math.PI/2:f===.625?-Math.PI/4:Math.PI/4);c.globalAlpha=alpha;round(c,-10,-24,22,48,10,'#c9d4cd','#779086');round(c,-8,-27,18,16,7,'#eff2e9','#779086');c.fillStyle='#71887b';c.beginPath();c.ellipse(-3,-4,6,10,-.5,0,7);c.fill();c.beginPath();c.ellipse(4,14,5,6,.5,0,7);c.fill();line(c,-10,-19,-16,-23,'#779086',3);line(c,11,-19,16,-23,'#779086',3);line(c,1,24,5,34,'#779086',2);c.restore();}
function drone(c,x,y,color,retreat=false){c.save();c.translate(x,y);c.shadowColor='#1b3c3b22';c.shadowBlur=10;line(c,-13,-11,13,11,color,3);line(c,-13,11,13,-11,color,3);for(const [xx,yy] of [[-14,-12],[14,12],[-14,12],[14,-12]]){c.fillStyle='#fff';c.strokeStyle=color;c.lineWidth=2;c.beginPath();c.ellipse(xx,yy,10,7,0,0,Math.PI*2);c.fill();c.stroke();line(c,xx-6,yy,xx+6,yy,color,1);}round(c,-7,-8,14,16,4,color);c.fillStyle=color;c.beginPath();c.moveTo(retreat?-28:28,0);c.lineTo(retreat?-21:21,-4);c.lineTo(retreat?-21:21,4);c.fill();c.restore();}
function active(run,t){return run.summary.scenario_onsets.some(on=>t>=on&&(run.disturbance.persistent||t<on+run.disturbance.duration));}
function companionMotion(run,t){
  if(!run||!['neighbor','absence'].includes(run.disturbance.kind))return {progress:0,phase:'near'};
  const ease=x=>{x=Math.max(0,Math.min(1,x));return x*x*(3-2*x);};
  let returned=false;
  for(const onset of run.summary.scenario_onsets){
    if(t<onset)continue;
    const duration=run.disturbance.duration,transition=Math.min(1.2,duration*.4),end=onset+duration;
    if(t<end){const progress=ease((t-onset)/transition);return {progress,phase:progress<1?'leaving':'away'};}
    if(t<end+1.2)return {progress:1-ease((t-end)/1.2),phase:'returning'};
    returned=true;
  }
  return {progress:0,phase:returned?'returned':'near'};
}
function companions(c,run,t,right,y,w){
  const motion=companionMotion(run,t),p=motion.progress,absent=run?.disturbance.kind==='absence';
  const nearX=right+60,farX=absent?w+20:w-24,x=nearX+(farX-nearX)*p,spread=31+12*p;
  c.save();c.beginPath();c.rect(right+35,y-75,w-right-35,150);c.clip();
  for(const sign of [-1,1]){
    const cy=y+sign*spread;
    if(p>.02){line(c,nearX,y+sign*31,Math.min(w-10,x),cy,'#91b2a6',1,[3,4]);}
    if(motion.phase==='leaving'||motion.phase==='returning'){
      const dir=motion.phase==='leaving'?1:-1,ax=x-dir*22;
      line(c,ax-dir*12,cy,ax,cy,'#568b79',1.5);
      line(c,ax,cy,ax-dir*5,cy-4,'#568b79',1.5);line(c,ax,cy,ax-dir*5,cy+4,'#568b79',1.5);
    }
    cow(c,x,cy,.47,absent?Math.max(0,1-p*.8):.9);
  }
  c.restore();return motion;
}
function scene(){const [c,w,h]=fit($('scene'));const left=32,right=w-Math.min(155,w*.30),scale=(right-left)/5.4,px=d=>right-d*scale,xs=px(Math.sqrt(25-.25**2)),xe=px(Math.sqrt(.6**2-.25**2)),laneH=h/2;
  for(let i=0;i<2;i++){
    const run=result?.[i],r=run?row(run):null,y=laneH*i+laneH*.53;
    round(c,0,laneH*i+3,w,laneH-10,9,i===0?'#f0f7f4':'#faf5ec');
    text(c,i===0?'GROUPED ANIMAL':'SOLITARY ANIMAL',16,laneH*i+23,10,colors[i],'left',700);
    const state=r?.state||'OBSERVE',badge=state==='RETREAT'?`${state} · ${r.phase==='BRAKE'?'BRAKING':'WITHDRAWING'}`:state;
    text(c,badge,w-15,laneH*i+23,10,stateColors[state],'right',700);
    if(r){let observation=r.calm?'Animal calm':'CALMNESS LOST';const on=active(run,r.time);if(on&&run.disturbance.kind==='sound')observation=`Sound +${run.disturbance.db} dB${run.disturbance.persistent?' · persistent':''}`;if(i===0&&['neighbor','absence'].includes(run.disturbance.kind)){const m=companionMotion(run,time);const phase={near:'Companions nearby',leaving:'Companions moving away',away:run.disturbance.kind==='absence'?'Companions absent':'Companions farther away',returning:'Companions returning',returned:'Companions returned'}[m.phase];observation=phase+(run.disturbance.kind==='neighbor'?` · input ${on?2*settings.neighbor:settings.neighbor} m`:'');}text(c,observation,16,laneH*i+43,10,r.calm?'#617378':'#a44444');}
    c.fillStyle='#e1e8e1';c.fillRect(px(.34),y-28,.34*scale,56);
    line(c,xs,y+15,right,y+15,'#d2ded8',2,[4,5]);line(c,xe,y-40,xe,y+45,'#758f83',1.5,[3,3]);
    if(r){line(c,xs,y+15,px(r.rho),y+15,colors[i],3);drone(c,px(r.rho),y+15,colors[i],r.closing_speed<-.001);}else drone(c,xs,y+15,colors[i]);
    cow(c,right+23,y+5,.8);if(i===0)companions(c,run,time,right,y,w);
    text(c,'start',xs,y+56,9);text(c,'endpoint',xe,y+56,9,'#617378','center');
    if(r){text(c,`${r.d.toFixed(2)} m · ${r.closing_speed.toFixed(3)} m/s`,16,laneH*(i+1)-17,11,colors[i],'left',600);text(c,`C ${r.score.toFixed(3)} · G ${r.G.toFixed(2)}`,w-15,laneH*(i+1)-17,11,colors[i],'right');}
  }
  text(c,'Top view. Companion motion illustrates the imposed social input.',w/2,h-1,8,'#7b8a87','center');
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
function chart(id,key,lo,hi,tickFormat,reference=null){const [c,w,h]=fit($(id)),m={l:39,r:10,t:12,b:25},pw=w-m.l-m.r,ph=h-m.t-m.b,xx=t=>m.l+pw*t/total,yy=v=>m.t+ph*(1-(v-lo)/(hi-lo)),value=r=>key==='calmness'?Number(!r.calm):r[key];
  if(result)for(const onset of result[0].summary.scenario_onsets){if(onset>total)continue;const end=result[0].disturbance.persistent?total:Math.min(total,onset+result[0].disturbance.duration);c.fillStyle='#e7d8bf70';c.fillRect(xx(onset),m.t,xx(end)-xx(onset),ph);}
  for(let k=0;k<=4;k++){const v=lo+(hi-lo)*k/4,y=yy(v);line(c,m.l,y,w-m.r,y,'#e9eeeb');text(c,tickFormat(v),m.l-7,y+3,9,'#74827e','right');}
  for(let k=0;k<=4;k++)text(c,Math.round(total*k/4)+'s',xx(total*k/4),h-5,9,'#74827e','center');
  if(reference!==null)line(c,m.l,yy(reference),w-m.r,yy(reference),'#a44444',1,[4,4]);
  function trace(run,color,dash){c.save();c.beginPath();c.rect(m.l,m.t,pw,ph);c.clip();c.beginPath();c.strokeStyle=color;c.lineWidth=2;c.setLineDash(dash);let first=true;for(const r of run.rows){if(r.time>total+0.05)break;if(value(r)===null)continue;const x=xx(r.time),y=yy(value(r));if(first){c.moveTo(x,y);first=false;}else c.lineTo(x,y);}c.stroke();c.setLineDash([]);const r=row(run);c.beginPath();c.arc(xx(Math.min(time,run.summary.completion_s)),yy(value(r)),3,0,Math.PI*2);c.fillStyle=color;c.fill();c.restore();}
  if(result){trace(result[0].baseline,'#778780',[3,4]);for(let i=0;i<2;i++)trace(result[i],colors[i],i?[7,4]:[]);}
  line(c,xx(time),m.t,xx(time),m.t+ph,'#18393a55',1);
}
function draw(){scene();if(!result)return;breakdown();$('clock').textContent=time.toFixed(1)+' s';$('scrub').value=Math.round(time/total*1000);$('play').textContent=playing?'Ⅱ Pause':'▶ Play';
  chart('distance','d',0,5.5,v=>v.toFixed(1),.6);chart('score','score',0,1,v=>v.toFixed(2));
  const vmax=Math.max((settings?.cap||.1)*1.05,.11);chart('velocity','closing_speed',-vmax,vmax,v=>v.toFixed(2),0);
  const max=Math.max(.12,...result.map(r=>r.summary.max_D*1.15));chart('adverse','D',0,max,v=>v.toFixed(2),.08);chart('calmness','calmness',0,1.1,v=>v===0?'Calm':v>.99?'Lost':'');
}
function outcome(run){const r=row(run,total),retreated=run.summary.events.some(e=>e.kind==='retreat_requested'&&e.time<=total);if(r.state==='END')return run.summary.end_reason==='retry_limit'?'End after retries':'Encounter ended';if(r.state==='OBSERVE'&&retreated)return 'Retreat and wait';if(run.summary.success&&run.summary.completion_s<=total+.1)return retreated?'Retreat and retry':'Continue approaching';return 'Approach in progress';}
function metrics(){
  const social=['neighbor','absence'].includes(settings.scenario);$('comparison-note').hidden=!social;$('comparison-note').textContent=settings.scenario==='absence'?'Social-context comparison: companions leave the grouped animal temporarily. The animal that starts alone has no companion change.':'Social-context comparison: companion distance increases in the grouped encounter. The animal that starts alone has no companion change.';
  $('outcome-summary').innerHTML=result.map((run,i)=>{const r=row(run,total),o=outcome(run);let detail;if(o==='Continue approaching')detail=`Reached the endpoint. Maximum D = ${run.summary.max_D.toFixed(3)}; threshold = 0.080.`;else if(o==='Retreat and retry')detail=`Completed ${run.summary.retreats} retreat${run.summary.retreats===1?'':'s'} and ${run.summary.retries} retr${run.summary.retries===1?'y':'ies'}, then reached the endpoint.`;else if(o==='Retreat and wait')detail=`Waiting at ${r.d.toFixed(2)} m at ${total.toFixed(0)} s. D = ${r.D.toFixed(3)} remains at or above 0.080.`;else detail=run.summary.end_reason==='retry_limit'?`Ended after ${run.summary.retries} retries. Each attempt encountered another loss of calmness.`:`Run ended: ${run.summary.end_reason.replaceAll('_',' ')}.`;return `<div class="outcome-card ${i?'solitary':''}"><p>${run.label}</p><h2>${o}</h2><span>${detail}</span></div>`;}).join('');
  const g=result[0].summary,s=result[1].summary,b=result[0].baseline.summary;
  const finish=x=>x.success?x.completion_s.toFixed(1)+' s':'Not reached';
  $('metrics').innerHTML=`<div class="metric"><span>Completion time</span><strong>${finish(g)} / ${finish(s)}</strong><small>Grouped / solitary. Undisturbed: ${b.completion_s.toFixed(1)} s.</small></div><div class="metric"><span>Maximum adverse change</span><strong>${g.max_D.toFixed(3)} / ${s.max_D.toFixed(3)}</strong><small>Grouped / solitary. Threshold: 0.080.</small></div><div class="metric"><span>Retreats / retries</span><strong>${g.retreats} / ${g.retries} &nbsp; · &nbsp; ${s.retreats} / ${s.retries}</strong><small>Grouped · solitary</small></div>`;
  $('view-note').textContent=total<Math.max(g.completion_s,s.completion_s)-.1?`Showing 0–${total.toFixed(0)} s, including waiting after retreat. The unchanged controller ends this persistent disturbance case at its 600 s deadline. Full traces are included in the download.`:'Gray dashed traces show the undisturbed run with the same parameters. Shading marks when the imposed disturbance is active.';
}
function buildMilestones(){const names={approach_started:'Approach',retreat_requested:'Brake',retreat_withdraw:'Retreat',retreat_completed:'Retreat complete',hold_entered:'Hold',end:'End'};const list=[];
  for(let i=0;i<2;i++)for(const e of result[i].summary.events){if(!names[e.kind]||e.time>total)continue;const existing=list.find(x=>x.kind===e.kind&&Math.abs(x.time-e.time)<.05);if(existing)existing.label='Both: '+names[e.kind];else list.push({...e,label:(i?'Solitary: ':'Grouped: ')+names[e.kind]});}
  if(['neighbor','absence'].includes(result[0].disturbance.kind))for(const on of result[0].summary.scenario_onsets){list.push({time:on,label:'Companions move away'});list.push({time:on+result[0].disturbance.duration,label:'Companions return'});}
  list.push({time:result[0].baseline.summary.completion_s,label:'Undisturbed complete'});list.sort((a,b)=>a.time-b.time);$('milestones').replaceChildren(...list.slice(0,16).map(e=>{const b=document.createElement('button');b.textContent=`${e.label} ${e.time.toFixed(1)}s`;b.onclick=()=>{time=e.time;playing=false;draw();};return b;}));
}
function explain(){const a=settings,g=result[0].summary,s=result[1].summary;let message;
  if(a.scenario==='nominal')message='No imposed disturbance is present. The selected and undisturbed trajectories overlap.';
  else if(a.scenario==='calm'||a.scenario==='repeated_calm')message='Loss of calmness is a separate retreat trigger. The calmness chart changes to 1 during each interruption, even when D stays zero. The gray comparison proceeds directly to the endpoint.';
  else if(a.scenario==='persistent_sound')message='The sound increase stays active after withdrawal. When D remains above 0.08, the UAV waits at the observation position instead of retrying. The timeline shows the waiting period. The complete simulation also retains the original 600 s deadline.';
  else if(a.scenario==='sound'||a.scenario==='low_sound')message=`The sound increase produces maximum D = ${g.max_D.toFixed(3)}. ${g.max_D<.08?'It remains below 0.08, so the UAV continues and its distance trace overlaps the undisturbed run, while its Comfort Score dips.':'It reaches the 0.08 threshold, requesting retreat. Recovery allows a retry.'}`;
  else message='The social change affects the grouped encounter. The initially solitary animal keeps G = 0 and follows its undisturbed trajectory. Compare the context contribution, score, and retreat trigger.';
  $('insight').textContent=message;
}
$('play').onclick=()=>{if(time>=total)time=0;playing=!playing;lastTick=null;draw();};$('scrub').oninput=()=>{time=Number($('scrub').value)/1000*total;playing=false;draw();};
function frame(stamp){if(playing&&result){if(lastTick!==null)time=Math.min(total,time+(stamp-lastTick)/1000*Number($('speed').value));if(time>=total)playing=false;draw();}lastTick=stamp;requestAnimationFrame(frame);}requestAnimationFrame(frame);
new ResizeObserver(()=>draw()).observe($('scene'));
$('download').onclick=()=>{const blob=new Blob([JSON.stringify({settings,encounters:result},null,2)],{type:'application/json'}),url=URL.createObjectURL(blob),a=document.createElement('a');a.href=url;a.download='uav-approach-simulation.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);};
draw();
