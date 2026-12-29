



const $=id=>document.getElementById(id), modal=$('modal'), app=$('app'),esc=v=>String(v??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c])),ic=(name,n=18)=>'<svg aria-hidden="true" width="'+n+'" height="'+n+'" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.85" stroke-linecap="round" stroke-linejoin="round">'+icons[name]+'</svg>';
const notebookServer=false;
const local=false,uid=()=>Array.from(crypto.getRandomValues(new Uint8Array(12)),x=>x.toString(16).padStart(2,'0')).join('');
let ownerAccess=false,chosen=false,db,state=initial(),me=0,seat=null,page=0,week=sun(today()),boardGroup=-1,person=-1,statusF=-1,view='cards',logperson=-1,loggroup=-1,logtype='',dateFilter='',fileFilter='',timeFilter=-1,tab='entries',busy=false,timer,urls={},localCache={},online=true,shown=20,taskOpen='',auth='',gallery=0;
const names=['Team overview','Task board','Schedule','Team','Volunteers','Engineering log','Links','Judging','Settings','Build manual','Missing parts','Practice tests','Management'],nav=['Overview',...names.slice(1)],symbols=['LayoutDashboard','ListChecks','CalendarDays','Users','HandHeart','BookOpen','FolderOpen','Trophy','Settings','BookOpenText','Package','Gauge','Lock'];
const fmt=(s,opt={month:'short',day:'numeric'})=>new Date(s+'T12:00:00Z').toLocaleDateString('en-US',{...opt,timeZone:'UTC'}),long=d=>fmt(d,{weekday:'long',month:'long',day:'numeric',year:'numeric'}),stamp=at=>new Date(at).toLocaleString('en-US',{month:'short',day:'numeric',hour:'numeric',minute:'2-digit',timeZone:'Asia/Kuwait'}),days=d=>Math.round((Date.parse(d)-Date.parse(today()))/86400000),dur=m=>m>=60?Math.floor(m/60)+'h'+(m%60?' '+m%60+'m':''):m+'m',clock=m=>String(Math.floor(m/60)).padStart(2,'0')+':'+String(m%60).padStart(2,'0'),range=(d,e)=>fmt(d)+(e&&d!==e?' – '+(e.slice(0,7)===d.slice(0,7)?+e.slice(8):fmt(e)):'');
const N=i=>i<0?'Unassigned':esc(state.names[i]),aicon=(i,s='')=>i<0?'<span class="avatar avv">'+ic('UserRound',15)+'</span>':'<span class="avatar av'+i+' '+s+'" title="'+N(i)+'">'+(avatarImage(i)||chosen&&i===me&&'<span class="fallbackFace" aria-hidden="true"></span>'||esc(state.names[i].startsWith('Volunteer ')?'V'+(i-5):state.names[i][0].toUpperCase()))+'</span>',avlist=arr=>'<span class="faces">'+arr.map(i=>aicon(i)).join('')+'</span>';
const btn=(act,txt,icon='',style='',more='')=>'<button type="button" data-do="'+act+'" class="'+style+'" '+more+'>'+(icon?ic(icon):'')+txt+'</button>',ico=(act,icon,title,sty='ghost square')=>btn(act,'',icon,sty,'aria-label="'+esc(title)+'" title="'+esc(title)+'"'),tag=(v,c='')=>'<span class="tag '+c+'">'+v+'</span>',empty=(title,txt,action='')=>'<div class="empty"><b>'+title+'</b><p>'+txt+'</p>'+action+'</div>',opt=(v,txt,value)=>'<option value="'+esc(v)+'" '+(String(v)===String(value)?'selected':'')+'>'+esc(txt)+'</option>',options=(arr,val)=>arr.map((v,i)=>opt(i,v,val)).join(''),sel=(name,ops,more='')=>'<select name="'+name+'" aria-label="'+name+'" '+more+'>'+ops+'</select>',filter=(name,arr,v,all)=>sel(name,opt(-1,all,v)+options(arr,v),'data-filter="'+name+'"'),inp=(k,v='',type='text',extra='')=>'<input name="'+k+'" type="'+type+'" value="'+esc(v)+'" '+extra+'>',ta=(k,v='',hint='',more='')=>'<textarea name="'+k+'" rows="3" placeholder="'+esc(hint)+'" '+more+'>'+esc(v)+'</textarea>',field=(label,content,cls='')=>'<label class="field '+cls+'"><span>'+label+'</span>'+content+'</label>',twos=(...a)=>'<div class="two">'+a.join('')+'</div>',note=v=>'<p class="muted">'+v+'</p>',notice=v=>'<div class="notice">'+ic('Info')+'<div>'+v+'</div></div>';
const task=id=>state.tasks.find(x=>x.id===id), file=id=>state.files.find(x=>x.id===id),mine=i=>state.tasks.filter(t=>t.owner===i),owned=(t,i)=>t.g===3?isVol(i):t.owner===i||t.partner===i,done=ts=>ts.filter(t=>t.status===3).length,percent=(n,d)=>d?Math.round(n*100/d):0,progress=(n,d,c='')=>'<div class="track '+c+'"><i style="width:'+Math.min(100,percent(n,d))+'%"></i></div>',late=t=>t.deadline_known!==false&&t.due<today()&&t.status!==3,sorting=(a,b)=>(a.status===3)-(b.status===3)||a.due.localeCompare(b.due)||a.start.localeCompare(b.start),due=t=>t.deadline_known===false?'<span class="date">No deadline set</span>':'<span class="date '+(late(t)?'late':'')+'">'+(late(t)?'Urgent · overdue ':'')+(t.due===today()?'Today':t.due===add(today(),1)?'Tomorrow':fmt(t.due))+'</span>',stat=t=>tag(ic(['CircleDashed','CircleDot','CirclePause','CircleCheck'][t.status],14)+statuses[t.status],'s'+t.status);
const inweek=x=>x.date>=week&&x.date<add(week,7),sum=a=>a.reduce((n,x)=>n+x.mins,0),hours=(i,booked=false)=>sum((booked?state.shifts:state.logs).filter(x=>inweek(x)&&(i===-1?isVol(x.actor):x.actor===i))),sortedLogs=()=>state.logs.slice().sort((a,b)=>b.date.localeCompare(a.date)||b.at.localeCompare(a.at)),when=(m)=>range(m[1],m[4]);
function celebrate(){if(window.matchMedia('(prefers-reduced-motion: reduce)').matches)return;for(let i=0;i<22;i++){let dot=document.createElement('i');dot.className='confetti';dot.style.background=['#ff671e','#28a67b','#5393ff','#ffc359'][i%4];document.body.append(dot);dot.animate([{transform:'translate(0,0)'},{transform:'translate('+(Math.random()*380-190)+'px,'+(-90-Math.random()*155)+'px) rotate(350deg)',offset:.58},{transform:'translate('+(Math.random()*440-220)+'px,60px) rotate(650deg)',opacity:0}],{duration:900+Math.random()*400,easing:'ease-out'}).onfinish=()=>dot.remove()}}
function tip(msg){clearTimeout(timer);$('toast').textContent=msg;$('toast').className='visible';timer=setTimeout(()=>$('toast').className='',4100)}
function writeError(s){if($('err')&&modal.open){$('err').textContent=s;$('err').scrollIntoView({block:'nearest'})}else tip(s)}
function getLocal(k){try{return localStorage.getItem('pitboard-'+k)||''}catch{return ''}}
function setLocal(k,v){try{localStorage.setItem('pitboard-'+k,v)}catch{}}
function idb(){return new Promise((res,rej)=>{let req=indexedDB.open('Pitboard-KW-Override-2027',1);req.onupgradeneeded=()=>req.result.createObjectStore('data');req.onerror=()=>rej(req.error);req.onsuccess=()=>res(req.result)})}
function read(k){if(!db)return Promise.resolve(localCache[k]);return new Promise((ok,no)=>{let q=db.transaction('data').objectStore('data').get(k);q.onsuccess=()=>ok(q.result);q.onerror=()=>no(q.error)})}
function persist(next,files=[],rev){if(!db){localCache.state=next;for(let [k,f] of files)localCache[k]=f;return Promise.resolve()}return new Promise((ok,no)=>{let tx=db.transaction('data','readwrite'),b=tx.objectStore('data');let q=b.get('state');q.onsuccess=()=>{if(rev!=null&&(q.result?.rev||0)!==rev){tx.abort();return}b.put(next,'state');for(let [k,f] of files)b.put(f,k)};tx.onabort=()=>no(Error('Save failed. Check device space or reload a newer revision.'));tx.oncomplete=()=>ok()})}
async function api(path,opts={}){let r=await fetch('/api/'+path,{cache:'no-store',...opts,headers:{...opts.headers,...auth?{Authorization:'Bearer '+auth}:{}}});if(!r.ok){const message=r.headers.get('Content-Type')?.includes('application/json')?(await r.json()).error:await r.text();throw Error(message?.slice(0,240)||'Check access to the team server.')}return r}
async function reload(force=false){
if(!force&&(catEdit||busy||modal.open||['INPUT','SELECT','TEXTAREA'].includes(document.activeElement?.tagName)))return;
try{let next;if(local)next=updateRoster(await read('state'));else{let r=await api('board?rev='+(force?-1:state.rev)+'&owner='+Number(ownerAccess));if(r.status!==204){let v=await r.json();if(ownerAccess!==v.owner)force=true;ownerAccess=v.owner===true;seat=v.seat;if(seat!==null)me=seat;next=v.board}}
let was=online;online=true;if(next&&(force||next.rev!==state.rev)){state=next;if(state.activeProfiles&&!state.activeProfiles.includes(me))chosen=false;if(ownerAccess&&!local&&managementData)await loadManager();render()}else if(!was||force)render()}catch(e){online=false;if(force&&!local){app.innerHTML='<div class="empty center"><h2>Team board unavailable</h2>'+note(esc(e.message))+btn('retry','Reconnect','RefreshCw')+'</div>'}else if(!force&&!modal.open)render()}}
async function commit(type,p,actor=me,uploads=[]){
if(!chosen){choose();return}
if(busy)return;busy=true;let b=modal.querySelector('[type=submit]');if(b)b.disabled=true;
try{
let before=state.tokens.length,a={type,p,actor,rev:state.rev},next=apply(structuredClone(state),a,seat,ownerAccess);
if(local){
 const items=type==='catAdd'?uploads.map(([id,f])=>['cat:'+id,f]):uploads;
 await persist(next,items,a.rev);
 if(type==='catAdd'&&uploads.length)offlineCats.set(p.id,URL.createObjectURL(uploads[0][1]));
 managementData.attention=managementAttention(next)
}
else{for(let [id,f] of uploads)await api((type==='catAdd'?'cats/':'file/')+id,{method:'PUT',body:f,headers:{'Content-Type':type==='catAdd'?f.type:'application/octet-stream'}});let r=await api('board',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(a)});next=await r.json()}
const reaction=savedReaction(type,p,state,next);
state=next;if(ownerAccess&&!local)await loadManager();if(type==='log'&&isVol(actor)){week=sun(p.date);dailyDate=p.date}online=true;if(modal.open)modal.close();render();if(state.tokens.length>before){if(Element.prototype.animate)celebrate();tokenToast(state.tokens.slice(before),reaction)}else tip(type==='log'?'Work logged for '+state.names[actor]+(p.status===3?' · Task complete!':''):type==='shift'?'Shift booked for '+state.names[actor]:type==='file'?'Files added':type==='deleteTask'?'Task deleted':'Saved');
if(reaction)popReaction(reaction);return true;
}catch(e){writeError(e.message);if(e.message.includes('newer revision'))await updateBehind()}finally{busy=false;if(b)b.disabled=false}}
async function updateBehind(){try{let prev=state.rev;let v=local?await read('state'):(await(await api('board')).json()).board;if(v&&v.rev>prev){state=updateRoster(v);render();writeError('Someone updated the board. Review your changes before saving again.')}}catch{}}
async function blob(id){if(!urls[id]){let f=local?await read(id):await (await api('file/'+id+(notebookServer&&file(id)?.image?'/preview':''))).blob();if(!f)throw Error('Attachment unavailable on this device.');urls[id]=URL.createObjectURL(new Blob([f],{type:notebookServer&&file(id)?.image?'image/jpeg':file(id)?.mime||(file(id)?.image?'image/jpeg':'application/octet-stream')}))}return urls[id]}
async function hydrate(){for(let el of document.querySelectorAll('[data-photo]')){try{el.src=await blob(el.dataset.photo)}catch{el.alt='Image unavailable'}}}
const section=(title,action='',cls='')=>'<div class="heading '+cls+'"><h2>'+title+'</h2>'+action+'</div>',panel=(title,body,action='',cls='')=>'<section class="card '+cls+'">'+section(title,action)+body+'</section>';
function identity(){
 if(!chosen)return btn('profile','Choose your name','UserRound','profile');
 const label=me<4?'Small robot':me<6?'Big robot':me===9?'Support':'Volunteer';
 return '<div class="profile currentUser">'+
  btn('portrait',aicon(me,'big')+'<i>'+ic('Camera',12)+'</i>','','photoEdit','aria-label="Change '+N(me)+' profile photo" title="Change profile photo"')+
  btn('profile','<span><b>'+N(me)+'</b><small>'+label+'</small></span>'+ic(seat===null?'ChevronsUpDown':'UserRound',16),'','ghost switchMember','aria-label="Switch profile · '+N(me)+'"')+'</div>'
}
function navigation(){let navbtn=i=>btn('nav:'+i,nav[i],symbols[i],'nav '+(i===page?'selected':''));return '<aside><div class="logo"><span class="mark"><i></i><i></i><i></i></span>Pitboard</div><div class="sidegroup">Workspace</div>'+[0,1,3,5,9,11,7].map(navbtn).join('')+'<div class="sidegroup">Resources</div>'+navbtn(6)+(ownerAccess?navbtn(12):'')+'<div class="bottom">'+btn('share','Share board','Share2','nav')+btn('mode',!online?'Disconnected':local?(db?'On this device':'Temporary session'):'Team sync',online?(local?'HardDrive':'Cloud'):'WifiOff','nav mode')+navbtn(8)+identity()+'</div></aside><div class="shade" data-do="menu"></div>'}
let teamExpanded=false,stockExpanded=false;
function routePage(i){
 if(i===4){teamExpanded=true;return 3}
 if(i===10){stockExpanded=true;return 1}
 return i===2?0:i
}
function render(){
 if(catEdit)finishCats('cancel');
 page=routePage(page);
let buttons=[btn('new','New task','Plus')+btn('log','Log work','Camera','primary'),btn('new','New task','Plus','primary'),btn('new','New task','Plus','primary'),btn('log','Log work','Camera','primary'),'',btn('print','Print','Printer')+btn('log','Log work','Plus','primary'),btn('upload','Upload','Upload','primary'),'',btn('backup','Back up','Download')];
let intro=[long(today()),'Open a task for its handoff and work history.','Kuwait time · Weekly plan and deadlines','Responsibilities, work history and feedback','5 hours each per week · Sunday to Saturday','Dated evidence from the team · Kuwait time','Team resources, original designs and uploads','How to run the next session and prepare for judging','Roster, priorities and data'];
prepareHeaders(intro,buttons);
 if(!ownerAccess)buttons[8]='';
 intro[1]=chosen?'Tasks for '+state.names[me]+' · Kuwait time':'Choose your name to see your tasks';
 intro[3]='Robot teams, volunteer tasks and driver roles';
 if(chosen&&isVol(me)){
  buttons[0]=btn('nav:1','Shared tasks','HandHeart','primary');
  buttons[1]='';intro[1]='Shared volunteer tasks'
 }else if(!chosen)buttons[1]='';
 app.innerHTML=navigation()+'<main><div class="wrap"><div class="mobile">'+ico('menu','Menu','Open menu')+'<b>Pitboard</b>'+ico('share','Share2','Share board')+btn('profile',chosen?aicon(me)+'<span class="usercaption">'+N(me)+'</span>':ic('UserRound'),'','ghost','aria-label="Choose your name"')+'</div><header><div><h1>'+names[page]+'</h1><div class="sub">'+esc(intro[page])+'</div></div><div class="actions">'+buttons[page]+'</div></header>'+(!online?notice('Cannot reach the host. Reconnect before saving.'):'')+(local&&!db?notice('Offline copy · Changes stay in this window. Download a backup before you close it.'):'') + [overview,board,overview,team,team,journal,filesPage,judging,settings,buildBook,board,practice,manager][page]()+'</div></main>';placeCats();hydrate();if(notebookServer)hostNavigation()
}
function hero(){
 const practice=state.milestones[4],main=state.milestones[7];
 return '<div class="hero"><div class="gridart"></div><div class="heroCopy">'+
 '<button class="eyebrow practiceTitle" data-do="milestone:4"><span class="checkflag"></span>Practice competition</button>'+
 '<div id="eventTime" role="timer" aria-label="Time to practice competition" aria-live="off">'+eventClock(4)+'</div>'+
 '<div class="practiceDate">'+ic('CalendarDays',15)+when(practice)+', '+practice[1].slice(0,4)+' · Kuwait time</div>'+
 '<button class="mainEvent" data-do="milestone:7">'+ic('Trophy',20)+'<span><b>VEX U Override</b><small>'+when(main)+', '+main[1].slice(0,4)+'</small></span>'+
 '<span id="competitionTime" role="timer" aria-label="Time to VEX U Override" aria-live="off">'+eventClock(7)+'</span></button></div>'+
 '<img src="'+robot+'" alt="SPARC competition robot with an open gripper and an orange lightning bolt" title="Concept illustration · not team CAD"></div>'
}
function overview(){
let all=state.tasks.filter(t=>t.g!==3);
const dueToday=all.filter(t=>t.due===today()).sort(sorting);
const rows=ts=>ts.map(t=>taskrow(t,true)).join('');
const open=dueToday.filter(t=>t.status!==3),finished=dueToday.filter(t=>t.status===3);
const overdue=all.filter(late).sort(sorting);
const next='<div class="tasks">'+(dueToday.length?rows(open):note('Nothing due today.'))+'</div>'+
 (overdue.length?'<details class="pbd lateFold"><summary>Overdue · '+overdue.length+overdueFace()+'</summary>'+rows(overdue)+'</details>':'')+
 (finished.length?'<div class="finishedToday"><h3>Completed · '+finished.length+'</h3>'+rows(finished)+'</div>':'');
let pct=percent(done(all),all.length),m=state.milestones.map((x,i)=>[x,i]).sort((a,b)=>a[0][1].localeCompare(b[0][1])).filter(([x])=>x[2]!=='Confirmed'&&(x[4]||x[1])>=today());
return hero()+overviewStrip(pct)+'<div class="dash">'+panel('Up next',next,tag('Today · '+fmt(today()),'g0'),'next')+panel('Deadlines','<div class="milestones">'+(m.map(([x,i])=>'<button data-do="milestone:'+i+'"><span class="mdate"><b>'+fmt(x[1],{month:'short'})+'</b><strong>'+Number(x[1].slice(-2))+'</strong></span><span><b>'+esc(x[0])+'</b><small>'+(x[4]?when(x):x[2]==='Official'?'Official deadline':'Team target')+'</small></span>'+ic('ChevronRight',16)+'</button>').join('')||empty('Season complete','Review your team log.'))+'</div>')+'</div>'+panel('Recent activity',historyRows(state.history.slice(0,5)),btn('activity','View all','','link'))}
function taskrow(t,compact=false){
return '<div class="taskrow '+(compact?'compact':'')+'">'+ico('task:'+t.id,['Circle','CircleDot','CirclePause','CircleCheck'][t.status],'Open '+t.title,'ghost circle s'+t.status)+'<button class="tasktitle" data-do="task:'+t.id+'"><b>'+esc(t.title)+'</b><small>'+(t.block?'Waiting · '+esc(t.block):(!compact?groups[t.g]+' · ':'')+dur(t.est)+(t.partner>=0?' · With '+N(t.partner):''))+'</small></button><button class="assignee" data-do="'+(t.owner<0?'task:'+t.id:'person:'+t.owner)+'">'+aicon(t.owner)+'<span>'+N(t.owner)+'</span></button>'+(!compact?stat(t):'')+(compact&&t.status===3?'<span class="date">Done</span>':due(t))+'</div>'}
function historyRows(a){return a.length?a.map(x=>'<div class="hist">'+aicon(x.actor)+'<div><b>'+N(x.actor)+'</b> '+esc(x.label)+'</div><small>'+stamp(x.at)+'</small></div>').join(''):empty('No updates yet','Log a session or update a task to start the team history.')}
function board(){
 if(chosen&&isVol(me))return volunteers();
 if(!chosen)return empty('Your task board','Choose your name to see your to-do list.',btn('profile','Choose your name','UserRound','primary'));
 return '<div class="toolbar boardFilters">'+
 filter('status',statuses,statusF,'All statuses')+
 (boardGroup>=0?btn('all',groups[boardGroup]+' · Clear','X','tiny'):'')+
 '<div class="switch">'+ico('cards','LayoutDashboard','Card view',view==='cards'?'on':'')+ico('list','List','List view',view==='list'?'on':'')+ico('kanban','SquareKanban','Board view',view==='kanban'?'on':'')+'</div></div><div id="results">'+results()+'</div>'
}
function myChecks(){
 return state.parts.filter(p=>p.owner===me).map(p=>({
  part:p,id:p.id,title:(shortage(p)?'Find parts · ':'Check stock · ')+p.name,g:p.g,owner:p.owner,partner:-1,
  due:p.due,start:p.due,proof:p.size,block:p.note||'',status:p.need!==null&&p.have!==null&&!shortage(p)?3:p.stage===1||p.stage===2?1:0
 }))
}
function stockTask(t){
 const p=t.part;
 return '<button class="card personalStock" data-do="editpart:'+p.id+'"><span class="jobtags">'+tag(ic('Package',14)+'Parts','g'+p.g)+partFlag(p)+'</span><b>'+esc(t.title)+'</b><small>'+esc(p.size||'Size pending')+' · Need '+(p.need??'—')+' · Have '+(p.have??'—')+'</small>'+due(t)+'</button>'
}
function workGroup(ts){
 if(view==='list')return '<section class="card list personalList">'+ts.map(t=>t.part?stockTask(t):taskrow(t)).join('')+'</section>';
 if(view==='kanban')return '<div class="kanban">'+statuses.map((v,i)=>{
 const list=ts.filter(t=>t.status===i);
 return list.length?'<div><h3>'+v+' · '+list.length+'</h3>'+list.map(t=>t.part?stockTask(t):'<button class="card kitem" data-do="task:'+t.id+'">'+tag(groups[t.g],'g'+t.g)+'<b>'+esc(t.title)+'</b>'+due(t)+'</button>').join('')+'</div>':''
 }).join('')+'</div>';
 return '<div class="jobgrid">'+ts.map(t=>t.part?stockTask(t):jobCard(t)).join('')+'</div>'
}
function results(){
 if(!chosen)return '';
 const ts=[...state.tasks.filter(t=>owned(t,me)&&!t.confirmed),...myChecks()].filter(t=>
 (boardGroup<0||t.g===boardGroup)&&(statusF<0||t.status===statusF)).sort(sorting);
 const open=ts.filter(t=>t.status!==3),closed=ts.filter(t=>t.status===3);
 const urgent=open.filter(late),current=open.filter(t=>!late(t)&&(t.start<=today()||t.status!==0)),later=open.filter(t=>t.start>today()&&t.status===0);
 const sectionHead=(title,list)=>section(title,tag(String(list.length)));
 const noMatch=!ts.length&&(statusF>=0||boardGroup>=0);
 return (ts.length?taskOverview(ts):'')+(noMatch?empty('No matching tasks','Try a different status.',btn('all','Reset filters')):
 (statusF===3?'':'<section class="todayList">'+sectionHead('To do today',[...urgent,...current])+
 (urgent.length?'<div class="urgentJobs"><h3>Urgent · '+urgent.length+' overdue'+overdueFace()+'</h3>'+workGroup(urgent)+'</div>':'')+
 (current.length?workGroup(current):!urgent.length?note('Nothing due or in progress today.'):'')+'</section>'+
 (later.length?'<section>'+sectionHead('Upcoming tasks',later)+workGroup(later)+'</section>':''))+
 (closed.length?'<details class="pbd completed" '+(statusF===3?'open':'')+'><summary>Completed · '+closed.length+'</summary>'+workGroup(closed)+'</details>':''))+

 '<details class="pbd card stockDrawer" '+(stockExpanded?'open':'')+'><summary>My parts · '+myChecks().length+'</summary>'+partsBoard()+'<div class="actions">'+btn('newpart','Add part','Plus','tiny')+'</div></details>'
}
function weekbar(){return '<div class="weekbar">'+ico('week:-1','ChevronLeft','Previous week')+'<b>'+range(week,add(week,6))+'</b>'+ico('week:1','ChevronRight','Next week')+btn('thisweek','This week','','tiny')+'</div>'}
function summary(i){let ts=mine(i),ls=state.logs.filter(l=>l.actor===i),closed=ts.filter(t=>t.status===3),blocked=ts.filter(t=>t.status===2),over=ts.filter(late),current=ts.filter(t=>t.status===1),ontime=closed.filter(t=>t.done<=t.due).length;
return {ts,ls,closed,blocked,over,current,ontime}}
function feedback(i){if(isVol(i))return 'Shared volunteer tasks · '+state.tasks.filter(x=>x.g===3&&x.status!==3).length+' open';let {ts,ls,closed,blocked,over,current,ontime}=summary(i);let lines=[];
if(!ls.length)lines.push('No work logged yet. Check in before drawing a conclusion.');
else{lines.push(ls.length+(ls.length===1?' entry · ':' entries · ')+dur(sum(ls))+' recorded. '+(closed.length?ontime+' of '+closed.length+' owned tasks closed by their due date.':'No owned tasks closed yet.'));
if(!isVol(i)){let tests=ls.filter(x=>x.test).length;lines.push(tests?tests+' entries include results. Review the measurements before signing off.':'Add a result or measurement to the next engineering entry.')}else{let n=hours(i);lines.push(n>=300?'Weekly hours reached. Confirm the handoff.':dur(300-n)+' left for '+range(week,add(week,6))+'. Check the shift calendar.')}}
if(blocked.length)lines.push('Resolve '+blocked.length+' waiting task(s) with the team.');if(over.length)lines.push(over.length+' overdue. Review blockers and dates before assigning more.');if(current.length>1)lines.push('Finish one open item before starting another.');return lines.join(' ')}
function personcard(i){let {ts,ls,closed,blocked,over}=summary(i),next=ts.filter(t=>t.status!==3).sort(sorting)[0];return '<button class="card personcard" data-do="person:'+i+'"><div class="who">'+aicon(i,'big')+'<div><h3>'+N(i)+'</h3><small>'+esc(state.roles[i])+'</small></div>'+ic('ChevronRight',17)+'</div><div class="between"><b>'+closed.length+' / '+ts.length+' owned tasks</b><small>'+dur(sum(ls))+' logged</small></div>'+progress(closed.length,ts.length,i<4?'orange':i<6?'blue':'green')+'<div class="summary">'+(next?'<small>Next due · '+fmt(next.due)+'</small>'+esc(next.title):'No open assignments')+'</div><div class="foot">'+tokenBadge(i)+(over.length?tag(over.length+' overdue','late'):'')+(blocked.length?tag(blocked.length+' waiting','s2'):'')+tag(ls.length+' log entries')+'</div></button>'}
function team(){
 const column=(g,ids)=>'<section class="crew group">'+section(groups[g],tag(ids.length+' members','g'+g))+ids.map(personcard).join('')+'</section>';
 const pending=state.tasks.filter(t=>t.g===3&&t.status!==3).length;
 const available=dutyNames.filter((_,i)=>!dutyDone(i)).length;
 return '<div class="crews">'+column(0,[0,1,2,3])+column(1,[4,5])+'</div>'+
 '<details class="pbd volunteerDrawer" id="volunteerTasks" '+(teamExpanded?'open':'')+'><summary class="card">'+ic('HandHeart',21)+'<span><b>Volunteers</b><small>'+(available+pending)+' shared tasks open</small></span>'+ic('ChevronRight',20)+'</summary>'+
 (teamExpanded?'<div class="volBody">'+volunteers()+'</div>':'')+'</details>'+
 '<div class="group">'+section('Programming support')+personcard(9)+'</div>'+teamSummary()
}
document.addEventListener('toggle',e=>{
 const el=e.target;if(!el.isConnected)return;
 if(el.id==='volunteerTasks'){
  teamExpanded=el.open;
  if(el.open&&!el.querySelector('.volBody'))el.insertAdjacentHTML('beforeend','<div class="volBody">'+volunteers()+'</div>')
 }
 if(el.classList?.contains('stockDrawer'))stockExpanded=el.open
},true);
function profile(i){let a=summary(i),notes=state.notes.filter(n=>n.member===i),joint=state.tasks.filter(t=>t.partner===i);
openbox(N(i),'<div class="who">'+aicon(i,'big')+'<div><h3>'+esc(state.roles[i])+'</h3><small>'+a.closed.length+' of '+a.ts.length+' owned tasks done · '+dur(sum(a.ls))+' logged</small></div></div>'+progress(a.closed.length,a.ts.length)+(chosen&&i===me?btn('portrait','Profile photo','Camera','tiny'):'')+personalRecord(i)+'<h3>Feedback from the record</h3>'+note(esc(feedback(i)))+notice('<b>Suggested next step</b><br>'+esc(coach[i]))+(ownerAccess?'<div class="between"><h3>Private notes</h3>'+(me<6?btn('feedback:'+i,'Add note','Plus','tiny'):'')+'</div>'+notes.map(n=>'<p class="comment">'+esc(n.note)+'<small>'+N(n.actor)+' · '+stamp(n.at)+'</small></p>').join(''):'')+'<h3>Owned tasks</h3>'+mini(a.ts)+'<h3>Supporting</h3>'+mini(joint)+'<h3>Work history</h3>'+entries(sortedLogs().filter(l=>l.actor===i))+btn('history:'+i,'All updates','Activity','wide'))}
function mini(ts){return ts.length?ts.slice().sort(sorting).map(t=>'<button class="mini" data-do="task:'+t.id+'"><span>'+esc(t.title)+'</span>'+due(t)+stat(t)+'</button>').join(''):note('None assigned.')}
let dailyDate=today();
















function attachments(ids) {
 return '<div class="attachments">' + ids.map(id => {
  const f=file(id);if(!f)return '';
  const caption=f.caption?'<figcaption>'+esc(f.caption)+'</figcaption>':'';
  return '<figure class="evidenceFigure">'+(f.image
   ? '<button data-do="photo:'+id+'"><img loading="lazy" data-photo="'+id+'" alt="'+esc(f.caption||f.name)+'"></button>'
   : btn('download:'+id,esc(f.name),'Paperclip','tiny'))+caption+'</figure>';
 }).join('')+'</div>';
}
function entries(a){return a.length?a.map(l=>'<article class="entry"><div class="who">'+aicon(l.actor)+'<div><b>'+N(l.actor)+' · '+esc(l.category)+'</b><small>'+(l.date_unknown?'Work date unknown':fmt(l.date,{day:'numeric',month:'short',year:'numeric'}))+(l.mins?' · '+dur(l.mins):'')+'</small></div></div>'+(task(l.task)?btn('task:'+l.task,esc(task(l.task).title),'','link inline'):l.deletedTask?'<small>'+esc(l.deletedTask)+' · Deleted task</small>':'')+'<p>'+esc(l.note)+'</p>'+['why','test','next'].map((k,i)=>l[k]?'<p><b>'+['Decision & alternatives','Test & result','Next step'][i]+'</b> '+esc(l[k])+'</p>':'').join('')+(l.checks?.length?note('Shift duties · '+l.checks.map(esc).join(' · ')):'')+attachments(l.files)+'<small>Recorded '+stamp(l.at)+'</small>'+((ownerAccess||chosen&&me===l.actor)?btn('correctLog:'+l.id,'Correct entry','Pencil','tiny'):'')+'</article>').join(''):empty('No entries here yet','Log work in your own words, including failed tests and what you will try next.')}
function photoGrid(ls){let a=(tab==='oldest'?ls.slice().reverse():ls).flatMap(l=>l.files.filter(id=>file(id)?.image).map(id=>'<button class="card snap" data-do="photo:'+id+'"><img data-photo="'+id+'" alt="'+esc(file(id).name)+'"><b>'+N(l.actor)+' · '+fmt(l.date)+'</b><small>'+esc(l.note.slice(0,110))+'</small></button>'));return a.length?'<div class="people">'+a.join('')+'</div>':empty('No photos in these entries','Attach a photo to a work log to see it here.')}
function quickFinish(){
 if(isVol(me))return '';
 const open=state.tasks.filter(t=>owned(t,me)&&!t.confirmed&&t.status!==3).sort(sorting);
 if(!open.length)return '';
 return '<section class="card quickFinish"><label for="finishTask">Mark a task done</label>'+sel('Task to complete',opt('','Choose a task','')+open.map(t=>opt(t.id,(late(t)?'Urgent · ':'')+t.title,'')).join(''),'id="finishTask"')+btn('quickdone','Done','Check','primary')+'</section>'
}
function journal(){let ls=sortedLogs().filter(x=>(logperson<0||x.actor===logperson)&&(loggroup<0||(task(x.task)?.g??x.taskGroup??(isVol(x.actor)?3:2))===loggroup)&&(!dateFilter||x.date===dateFilter)&&(!logtype||x.category===logtype));return (chosen?quickFinish():'')+'<div class="toolbar">'+filter('logperson',state.names,logperson,'Everyone')+filter('loggroup',groups,loggroup,'All groups')+sel('category',opt('','All types',logtype)+[...categories,'Completion'].map(v=>opt(v,v,logtype)).join(''),'data-filter="logtype"')+inp('date',dateFilter,'date','data-filter="date" aria-label="Date"')+btn('clearlog','Clear','','link')+btn('order',tab==='oldest'?'Oldest first':'Newest first','ListFilter','tiny')+btn('gallery',gallery?'Entries':'Photos',gallery?'List':'Image','tiny')+'</div><div class="between caption"><span>'+ls.length+(ls.length===1?' entry · ':' entries · ')+dur(sum(ls))+' logged</span>'+btn('activity','Activity history','Activity','link')+'</div><div class="journal">'+(gallery?photoGrid(ls):entries(tab==='oldest'?ls.slice().reverse():ls))+'</div>'+notice('This is a working record. Students select and explain their own evidence in the official notebook. Volunteer support entries are separate from engineering decisions.')}
const fileTypes=['CAD','Build guide','Photo','Code','Test data','Other'],categories=['Design','Build','Programming','Test','Practice','Meeting','Notebook','Logistics'];
function uploadList(){let fs=state.files.filter(x=>!fileFilter||fileFilter===x.category||fileFilter==='Photo'&&x.image).slice().reverse();return '<div class="toolbar">'+sel('file type',opt('','All files',fileFilter)+[...new Set([...fileTypes,...categories])].map(v=>opt(v,v,fileFilter)).join(''),'data-filter="filetype"')+'</div>'+(fs.length?'<div class="people">'+fs.map(f=>'<section class="card file">'+(f.image?attachments([f.id]):'<div class="fileicon">'+ic('FileText',38)+'</div>')+'<h3>'+esc(f.name)+'</h3>'+note(esc(f.category)+' · '+N(f.actor)+' · '+fmt(f.date)+' · '+Math.ceil(f.size/1024)+' KB')+(task(f.task)?btn('task:'+f.task,esc(task(f.task).title),'','link inline'):f.deletedTask?'<small>'+esc(f.deletedTask)+' · Deleted task</small>':'')+btn('download:'+f.id,'Download','Download','tiny')+'</section>').join('')+'</div>':empty('No files in this view','Upload a CAD revision, build guide or photo and link it to a task.',btn('upload','Upload files','Upload','primary')))+notice('Keep original source files and use revision names, for example Small_Intake_v03. Add each revision as a new file.')}
















function openbox(title,html,submit='',handler=null){
stopCamera();
modal.innerHTML='<div class="modalhead"><h2>'+esc(title)+'</h2>'+ico('close','X','Close')+'</div><form id="dialogForm"><div class="inside">'+html+'<div id="err" role="alert"></div></div>'+(submit?'<footer>'+btn('close','Cancel')+'<button type="submit" class="primary">'+submit+'</button></footer>':'')+'</form>';if(!modal.open)modal.showModal();modal.scrollTop=0;
$('dialogForm').onsubmit=async e=>{e.preventDefault();if(busy||!handler)return;try{let form=e.currentTarget,d=new FormData(form);await handler(Object.fromEntries(d),d,form)}catch(e){writeError(e.message)}};hydrate()}
const can=(t)=>chosen&&(ownerAccess||owned(t,me));
function details(id){let t=task(id);if(!t)return tip('This task is no longer on the board.');let ls=sortedLogs().filter(x=>x.task===id),fs=state.files.filter(x=>x.task===id&&!ls.some(l=>l.files.includes(x.id)));
let change=can(t)&&(t.g===3||t.owner>=0)&&!t.confirmed,ready=t.status===3;
openbox(t.title,(late(t)?'<div class="lateNotice">'+overdueFace()+'Overdue since '+fmt(t.due)+'</div>':'')+'<div class="between">'+tag(groups[t.g],'g'+t.g)+stat(t)+'</div><div class="detail">'+[...(t.g===3?[['Shared by',volunteersList.map(N).join(', ')]]:[['Owner',N(t.owner)],['Partner',N(t.partner)==='Unassigned'?'—':N(t.partner)]]),['Work window',range(t.start,t.due)],['Estimated',dur(t.est)],['Logged',dur(sum(ls))],['Closed',t.done?fmt(t.done):'—']].map(([x,v])=>'<div><small>'+x+'</small><b>'+v+'</b></div>').join('')+'</div><h3>Completion check</h3>'+note(esc(t.proof))+(t.block?notice(esc(t.block)):'')+taskTools(t)+(change?field('Status',sel('status',options(statuses,t.status),'id="newstatus"'))+'<div id="reason" '+(t.status===2?'':'hidden')+'>'+field('What is missing, who can help and when will you check?',ta('block',t.block,'Part, helper, check-in time','maxlength="500"'))+'</div>':'')+(ls.length?'<h3>Evidence</h3>'+entries(ls):'')+attachments(fs.map(f=>f.id))+'<div class="between taskFoot">'+btn('taskhistory:'+id,'Update history','Activity','link')+(ownerAccess?btn('deleteTask:'+id,'Delete task','','tiny deleteTask'):'')+'</div>',change?'Save status':'',async d=>{await commit('status',{id,status:+d.status,block:d.block})});
if(change)$('newstatus').onchange=e=>{$('reason').hidden=e.target.value!=='2'}}
function editTask(id='',g=0){
let t=task(id)||{title:'',g,owner:g===3?-1:g===1?4:me<6?me:0,partner:-1,proof:'',start:g===3&&week>today()?week:today(),due:add(g===3&&week>today()?week:today(),1),est:60};
openbox(id?'Edit task':'New task',field('Task',inp('title',t.title,'text','required maxlength="160" placeholder="What will be delivered?"'))+field('Group',sel('g',options(groups,t.g),'id="tg"'))+'<div id="teamselect"></div>'+twos(field('Start',inp('start',t.start,'date','required')),field('Deadline',inp('due',t.due,'date','required')))+field('Estimated work in minutes',inp('est',t.est,'number','required min="1" max="6000"'))+field('How will you check it is done?',ta('proof',t.proof,'A concrete result or test','required maxlength="1300"')),id?'Save changes':'Create task',d=>commit('task',{...d,id:id||uid(),g:+d.g,owner:+d.owner,partner:+d.partner,est:+d.est}));
const assign=()=>{$('teamselect').innerHTML=$('tg').value==='3'?note('Shared by '+volunteersList.map(N).join(', '))+inp('owner',-1,'hidden')+inp('partner',-1,'hidden'):twos(field('Owner',sel('owner',profileOptions([0,1,2,3,4,5],t.owner))),field('Partner',sel('partner',opt(-1,'None',t.partner)+profileOptions([0,1,2,3,4,5],t.partner))))};$('tg').onchange=assign;assign()}
const profileOptions=(indices,val)=>indices.filter(i=>!state.activeProfiles||state.activeProfiles.includes(i)).map(i=>opt(i,state.names[i],val)).join('');
const voloptions=i=>profileOptions(volunteersList,i),actorField=(i,vol=false)=>field('Team member',sel('actor',seat===null?(vol?voloptions(i):profileOptions(state.names.map((_,k)=>k),i)):opt(seat,state.names[seat],seat),'id="actor"'));
function volunteerId(id){let i=id==null?(isVol(me)?me:6):+id;if(seat!==null&&seat!==i)throw Error('Volunteers book and log through their personal links.');return i}
function shift(id){let i=volunteerId(id);openbox('Book a shift',actorField(i,true)+field('Day',inp('date',today()>week?today():week,'date','required min="'+today()+'"'))+twos(field('Start · Kuwait',inp('time','16:00','time','required')),field('Minutes',inp('mins',150,'number','required min="15" max="600"')))+field('Plan for this shift',inp('job','','text','required maxlength="200" placeholder="Tool check and workspace reset"'))+notice('Check volunteer availability before booking. Log actual minutes after the shift. Booking does not count as attendance.'),'Book shift',d=>{let [h,m]=d.time.split(':').map(Number);week=sun(d.date);return commit('shift',{...d,id:uid(),time:h*60+m,mins:+d.mins},+d.actor)})}


async function addFiles(d,form,type){
let arr=collectPhotos(form),uploads=[],files=[];
ensure(arr.length<=6&&arr.every(f=>f.size>0&&f.size<=25000000),'Select up to six nonempty files, 25 MB each.');
for(let f of arr){let id=attachmentDetails(f).id,image=(notebookServer?/^image\/(png|jpeg|webp|gif|avif|heic|heif|tiff|bmp)$/:/^image\/(png|jpeg|webp|gif|avif)$/).test(f.type)||(notebookServer&&/\.(heic|heif|jpe?g|png|webp|avif|tiff?|bmp|gif)$/i.test(f.name));files.push({id,name:f.name,size:f.size,image,mime:f.type||'application/octet-stream',caption:attachmentDetails(f).caption});uploads.push([id,f])}
delete d.uploads;delete d.camera;let actor=+d.actor;return commit(type,{...d,files,id:form.dataset.entryId||(form.dataset.entryId=uid())},actor,uploads)}
function taskOptions(i,id){let list=state.tasks.filter(t=>i===-1||(isVol(i)?t.g===3:t.g!==3&&!t.confirmed)).sort((a,b)=>+owned(b,i)- +owned(a,i)||sorting(a,b));return opt('','General entry',id)+list.map(t=>opt(t.id,(t.g===3?'Shared · ':owned(t,i)?'My work · ':'')+esc(t.title),id)).join('')}
function upload(id=''){openbox('Upload files',actorField(me)+field('File type',sel('category',fileTypes.map(v=>opt(v,v,'CAD')).join('')))+field('Related task',sel('task',taskOptions(-1,id)))+fileInput()+notice('Add a revision number to the filename. Other board members can view and download uploads.'),'Upload',(d,fd,f)=>addFiles({...d,date:today()},f,'file'));wireFiles()}
function work(id='',i=me,close=false,selectedDuty=-1){
let t=task(id);if(seat!==null)i=me;
openbox('Log work',twos(actorField(i),field('Work date',inp('date',page===3&&teamExpanded&&isVol(i)&&dailyDate<=today()?dailyDate:today(),'date','required max="'+today()+'"')))+field('Related task',sel('task',taskOptions(i,id),'id="linked"'))+'<div id="workstatus"></div>'+twos(field('Minutes worked',inp('mins','','number','placeholder="60" min="1" max="1440"')),field('Activity',sel('category',categories.map(v=>opt(v,v,isVol(i)?'Logistics':me===9?'Programming':t?.title.includes('CAD')?'Design':'Build')).join(''),'id="cat"')))+'<div id="workcheck"></div>'+field('What did you personally do?',ta('note','','Describe your work, or enter Done.','maxlength="4000"'))+'<div id="engineering">'+field('What options did you consider and why?',ta('why','','Link the decision to a constraint.'))+field('How did you test it? What happened?',ta('test','','Conditions, trials, measured results, failures.'))+'</div>'+field('Next step',inp('next','','text','placeholder="Who takes it from here?"'))+fileInput(),'Save entry',(d,fd,f)=>addFiles({...d,mins:+d.mins,checks:fd.getAll('checks').map(Number),status:+(d.status??-1),duty:+(d.duty??-1),finish:d.finish==='yes'},f,'log'));
let refresh=()=>{let j=+$('actor').value,vol=isVol(j),x=task($('linked').value);$('engineering').hidden=vol;$('workcheck').innerHTML=vol&&!x?dutyFields(j,$('dialogForm').elements.date.value):'';if(vol&&!x)wireDutyFields();



$('workstatus').innerHTML=x&&owned(x,j)&&x.status!==3?field('Update this task',sel('status',opt(-1,'Keep current status',-1)+[1,2,3].map(k=>opt(k,statuses[k],-1)).join(''),'id="ws"'))+'<div id="wb" hidden>'+field('Blocker, helper & check-in',inp('block',x.block,'text','maxlength="500"'))+'</div>':'';
const fields=$('dialogForm').elements;
const requirements=()=>{
 const finish=$('ws')?.value==='3',simple=!x&&fields.note.value.trim().toLowerCase()==='done'&&Number(fields.duty?.value??-1)===-1;
 fields.note.required=!finish;
 fields.mins.required=!finish&&!simple;
 fields.mins.placeholder=finish||simple?'Optional':'60';
 fields.note.placeholder=finish?'Optional · leave blank for Done':'Describe your work, or enter Done.';
 if($('wb'))$('wb').hidden=$('ws').value!=='2';
};
if($('ws')){$('ws').value=close?'3':'-1';$('ws').onchange=requirements}
fields.note.oninput=requirements;fields.duty?.addEventListener('change',requirements);requirements()};
$('actor').onchange=()=>{let j=+$('actor').value;$('linked').innerHTML=taskOptions(j,$('linked').value);$('cat').value=isVol(j)?'Logistics':'Build';close=false;refresh()};$('linked').onchange=()=>{close=false;refresh()};$('dialogForm').elements.date.onchange=refresh;wireFiles();refresh();if(selectedDuty>=0&&$('whichDuty')){$('whichDuty').value=String(selectedDuty);$('whichDuty').onchange()}}
function shareBoard(){
 document.body.classList.remove('show');
 const url=location.origin+'/';
 openbox('Share Pitboard',
   note(notebookServer?'Teammates sign in with the team account and choose their name.':'Send this link in your team chat. Teammates can open it and choose their name without signing in.')+
   field('Board link','<input id="boardLink" type="url" readonly value="'+esc(url)+'" autocomplete="off">')+
   '<div class="actions">'+btn('copyBoard','Copy link','Link2','primary')+
   (typeof navigator.share==='function'?btn('sendBoard','Share via…','Share2'):'')+'</div>'+
   '<p id="shareStatus" role="status" aria-live="polite"></p>'+
   notice('Board members can select their name, view uploads, log work and update task progress. Only the site owner can edit team settings.'));
 $('boardLink').onclick=()=>{$('boardLink').select()};
}
async function shareAction(native){
 const input=$('boardLink'),status=$('shareStatus');
 if(!input||!status)return;
 const url=location.origin+'/';
 if(native){
   try{await navigator.share({title:'Pitboard',text:'Open Pitboard and choose your name to log work.',url});return}
   catch(e){if(e.name==='AbortError')return}
 }
 try{await navigator.clipboard.writeText(url);status.textContent='Link copied. Paste it in your team chat.'}
 catch{input.focus();input.select();input.setSelectionRange(0,input.value.length);status.textContent='Select Copy on the highlighted link, then paste it in your team chat.'}
}
function choose(){if(seat!==null)return profile(me);openbox('Who is working?',note(notebookServer?'Choose your own name. The signed-in team can see entries and uploads.':'No sign-in needed. Choose your name to log work. Everyone with the link can see entries and uploads.')+(notebookServer&&ownerAccess?'<p><a href="/notebook">Manage names in notebook admin</a></p>':'')+state.names.map((v,i)=>state.activeProfiles&&!state.activeProfiles.includes(i)?'':'<button class="who pick" data-do="as:'+i+'">'+aicon(i)+'<b>'+N(i)+'</b>'+tag(i<4?'Small robot':i<6?'Big robot':isVol(i)?'Volunteer':'Support')+(chosen&&me===i?ic('Check'):'')+'</button>').join('')+(!chosen?btn('close','Just view the board','','wide'):''))}
function showMilestone(i){let m=state.milestones[i];openbox(m[0],tag(when(m)+' · '+m[2],'g0')+note(esc(m[3]))+mini(state.tasks.filter(t=>t.due>=add(m[1],i===0?-8:i===4?0:-1)&&t.due<=(m[4]||m[1])))+'<p><a href="'+EVENT+'" target="_blank" rel="noopener">Official event listing '+ic('ExternalLink',14)+'</a></p>')}
function saveAs(url,name){let a=document.createElement('a');a.href=url;a.download=name;document.body.append(a);a.click();a.remove()}
function download(data,name,type='application/json'){let u=URL.createObjectURL(new Blob([data],{type}));saveAs(u,name);setTimeout(()=>URL.revokeObjectURL(u),60000)}
function csv(){let cells=[['Recorded (UTC)','Member','Change','Task ID'],...state.history.map(x=>[x.at,state.names[x.actor],x.label,x.task])];download('\ufeff'+cells.map(row=>row.map(s=>'"'+(/^[=+@-]/.test(s)?"'":'')+String(s).replaceAll('"','""')+'"').join(',')).join('\r\n'),'Pitboard-changes.csv','text/csv')}
function go(i){if(i!==page)rerollCats();if(modal.open)modal.close();document.body.classList.remove('show');page=routePage(i);render();window.scrollTo(0,0);if(page===1)remindOverdue();if(i===4)$('volunteerTasks')?.scrollIntoView({block:'start'});if(i===10)document.querySelector('.stockDrawer')?.scrollIntoView({block:'start'})}
function group(i){boardGroup=i;person=-1;statusF=-1;go(1)}
document.addEventListener('click',async e=>{
let el=e.target.closest('[data-do]');if(!el||busy)return;e.preventDefault();let [a,v]=el.dataset.do.split(':'),i=Number(v);
try{
if(!chosen&&'new edit deleteTask shift cancel work log logv upload feedback correctLog assign attachcad pickduty claimduty dropduty dutylog newbatch newpart editpart rate newrun addstep editstep checkstep teamplan stepPhoto'.split(' ').includes(a)){choose();return}
if(ownerAccess&&typeof recoveryAction==='function'&&await recoveryAction(a,v))return;
if(await extraAction(a,v)||await workshopAction(a,v,i))return;switch(a){
case 'close':modal.close();break;
case 'retry':await reload(true);break;
case 'menu':document.body.classList.toggle('show');break;
case 'nav':if(i===1){stockExpanded=false;group(-1);break}if(i===10){boardGroup=statusF=-1}if(i===4){week=sun(today());timeFilter=-1}go(i);break;
case 'mode':go(8);break;
case 'share':shareBoard();break;
case 'copyBoard':case 'sendBoard':await shareAction(a==='sendBoard');break;
case 'profile':choose();break;
case 'as':partGroup=-1;partMode='all';boardGroup=statusF=person=-1;stockExpanded=false;document.body.classList.remove('show');me=i;chosen=true;setLocal('me',i);modal.close();render();tip('Working as '+state.names[i]);if(page===1)remindOverdue();break;
case 'teamlist':{
 const items=state.tasks.filter(t=>i<0?t.g!==3:t.g===i);
 openbox(i<0?'All team tasks':groups[i]+' tasks',mini(items));
 break}
case 'group':group(i);break;
case 'robotFilter':boardGroup=i;render();break;
case 'all':group(-1);break;
case 'cards':case 'list':case 'kanban':view=a;render();break;
case 'person':profile(i);break;
case 'new':if(me>=6&&!ownerAccess)throw Error('Ask a participant to assign a job.');editTask('',v?i:boardGroup<0?0:boardGroup);break;
case 'edit':editTask(v);break;
case 'deleteTask':{
 const t=task(v);if(!ownerAccess||!t)break;
 openbox('Delete task?', '<h3>'+esc(t.title)+'</h3>'+note('This permanently removes the task from the board. Work logs, files and earned tokens will stay.'),'Delete task',()=>commit('deleteTask',{id:v}));
 $('dialogForm').querySelector('[type=submit]').classList.add('confirmDelete');
 break
}
case 'checkDuty':{
 const date=today(),done=!dutyDone(i);
 const save=()=>commit('sharedDuty',{date,i,done,confirmed:done&&i>=2});
 if(done&&i>=2)openbox(dutyNames[i],note(dutyInfo[i])+confirmDuty(i),'Mark done for today',save);
 else await save();
 break}
case 'toggleShared':{
 const t=task(v);if(t?.g===3)await commit('status',{id:v,status:t.status===3?0:3,block:''});break}
case 'quickdone':{
 const id=$('finishTask')?.value;
 if(!id){tip('Choose a task first.');break}
 await commit('status',{id,status:3,block:''});break
}
case 'task':details(v);break;
case 'milestone':showMilestone(i);break;
case 'week':week=add(week,7*i);render();break;
case 'thisweek':week=sun(today());render();break;



case 'shift':shift(v);break;
case 'cancel':openbox('Cancel this shift?',note('Actual work logs will be kept.'),'Cancel booking',()=>commit('cancel',{id:v}));break;
case 'work':work(v,me);break
case 'log':work();break;
case 'logv':work('',volunteerId(v));break;
case 'upload':upload(v);break;
case 'correctLog':correctLog(v);break;
case 'feedback':openbox('Feedback for '+state.names[i],notice('Only the site owner can view this note. Focus on a specific observation, its effect and one action.')+field('Private note',ta('note','','What did you observe?','maxlength="800" required')),'Save note',d=>commit('feedback',{member:i,note:d.note}));break;
case 'activity':case 'history':case 'taskhistory':openbox('Activity history',historyRows(state.history.filter(x=>a==='history'?x.actor===i:a==='taskhistory'?x.task===v:true)));break;
case 'photo':openbox(file(v).name,'<img class="largephoto" data-photo="'+v+'" alt="Team upload">'+btn('download:'+v,'Download','Download'));break;
case 'download':saveAs(notebookServer?'/api/file/'+v:await blob(v),file(v).name);break;
case 'order':tab=tab==='oldest'?'entries':'oldest';render();break;case 'gallery':gallery=!gallery;render();break;case 'clearlog':logperson=loggroup=-1;logtype=dateFilter='';render();break;
case 'backup':if(ownerAccess&&typeof backup==='function')await backup();break;

case 'csv':csv();break;
case 'print':window.print();break;
}}catch(err){writeError(err.message)}});
document.addEventListener('change',e=>{let k=e.target.dataset.filter,v=e.target.value;if(!k)return;switch(k){
case 'bookpage':bookPage=+v;break;case 'bookgroup':bookGroup=+v;bookPage=0;render();return;case 'partgroup':partGroup=+v;break;case 'dutydate':dailyDate=v;break;case 'group':boardGroup=+v;break;case 'person':person=+v;break;case 'status':statusF=+v;break;case 'timeline':timeFilter=+v;break;case 'logperson':logperson=+v;break;case 'loggroup':loggroup=+v;break;case 'logtype':logtype=v;break;case 'date':dateFilter=v;break;case 'filetype':fileFilter=v;break}render()});
document.addEventListener('submit',async e=>{if(e.target.id!=='prefs')return;e.preventDefault();let d=new FormData(e.target);await commit('settings',{names:state.names.map((x,i)=>d.get('n'+i)),roles:state.roles.map((x,i)=>d.get('r'+i)),habits:state.habits,milestones:state.milestones.map((m,i)=>d.get('m'+i)||m[1])})});
async function init(){chosen=/^[0-9]$/.test(getLocal('me'));me=chosen?Number(getLocal('me')):0;const params=new URLSearchParams(location.search);
const route=['overview','tasks','schedule','team','volunteers','log','files','judging','settings','manual','parts','practice','management'].indexOf(params.get('view'));
if(route!==-1)page=routePage(route);if(params.get('view')==='links')page=6;
if(params.get('settings')==='1')page=8;if(local){try{db=await idb()}catch{}}else{auth=location.hash.startsWith('#key=')?location.hash.slice(5):getLocal('key');if(auth){setLocal('key',auth);historyReplace()}}await reload(true);startClock();if(page===1)remindOverdue();if(online&&seat===null&&!chosen&&page!==8&&page!==12)choose();if(ownerAccess)await loadManager();let lastDay=today();setInterval(()=>{if(!document.hidden&&!catEdit&&page!==8){if(lastDay!==today()&&!busy&&!modal.open){lastDay=today();dailyDate=lastDay;week=sun(lastDay);if(ownerAccess&&!local)loadManager();render()}reload()}},15000)}
function historyReplace(){window.history.replaceState(null,'',location.pathname)}
init();
