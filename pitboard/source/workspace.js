const cat=(cls='')=>pet(Math.floor(Math.random()*3),cls),out=(url,label,icon='ExternalLink',cls='')=>!url?'':'<a class="out '+cls+'" href="'+esc(safeLink(url))+'" target="_blank" rel="noopener noreferrer">'+ic(icon,17)+esc(label)+'</a>';
const isCore=()=>ownerAccess||chosen&&me<6;
const coreOptions=(i)=>options(state.names.slice(0,6),i);
let managementData=null,bookGroup=0,bookPage=0,partGroup=-1,partMode='all',judgeMode=0,practiceGroup=-1;
function prepareHeaders(intro,b){
 b[6]=btn('addLink','Add link','Link2','tiny')+btn('upload','Upload','Upload','primary');
 intro[7]='Review your evidence against the VEX rubrics';
 intro.push('Follow the latest checked assembly pages','Compare required quantities with stock','Track reliability before and after a change','Owner only · Kuwait time');
 b.push(isCore()?btn('addstep','Add step','Plus','primary'):'',btn('newpart','Add part','Plus','primary'),isCore()?btn('newrun','Log test','Plus','primary'):'','');
 if(me===9)b[0]=b[1]=b[2]=btn('log','Log work','Camera','primary');

}
function tokenBadge(i){if(isVol(i))return '';const n=state.tokens.filter(t=>t.actor===i).length;return tag(ic('Star',14)+n+' token'+(n===1?'':'s'),'gold')}
function tokenToast(wins,reaction){
 tip('Token earned');$('toast').innerHTML=(reaction?'':cat('miniCat'))+'<span>'+wins.map(t=>N(t.actor)+' +1').join(' · ')+' <b>paw token</b></span>'
}
function personalRecord(i){
 if(isVol(i))return '';
 const wins=state.tokens.filter(t=>t.actor===i);
 return '<div class="kittyline">'+cat()+'<div>'+tokenBadge(i)+'<small>One token per completed task. Reopening a task keeps the original reward.</small></div></div>'+(wins.length?'<details class="pbd"><summary>Token history</summary>'+wins.slice().reverse().map(t=>'<p>'+esc(t.title)+' · '+fmt(t.date)+'</p>').join('')+'</details>':'')
}
function numbered(items){return '<ol class="ordered">'+items.map(([t,v])=>'<li><b>'+esc(t)+'</b><p>'+esc(v)+'</p></li>').join('')+'</ol>'}
function teamSummary(){
 return panel('Drive team & support','<div class="pblist">'+[['Driver 1',N(2)],['Driver 2',state.driver2<0?'Tryout needed':N(state.driver2)],['Primary programmer',N(9)+' · support']].map(([l,v])=>'<div><small>'+l+'</small><b>'+v+'</b></div>').join('')+'</div>'+note('Six participants · three volunteers · one support profile. Confirm competition eligibility for programming and fabrication.'),ownerAccess?btn('teamplan','Edit','Pencil','tiny'):btn('task:sw','Driver tryout','Timer','tiny'))
}
const scheduleRows=[
 ['Sunday','15:00–19:00','Measure mounts, agree interfaces, hand off the claw check.'],
 ['Monday','16:00–19:00','Merge intake and chassis revisions. Check stock against the parts list.'],
 ['Tuesday','15:00–19:00','Bench test the assemblies with the controls team. Record failures.'],
 ['Wednesday','14:00–18:00','Integration, odometry and a documented handoff.'],
 ['Thursday','14:00–17:00','CAD partners · review fit and clear outstanding drawing issues.'],
 ['Friday','Time to confirm','Individual evidence review. Confirm workshop access before booking.'],
 ['Saturday','14:00–17:00','CAD partners · compare revisions and prepare the next release.']
];
function schedulePlan(){
 const plans=weeklyPlan().map(([day,time,job],i)=>'<div class="sline"><b>'+fmt(add(week,i),{weekday:'short',day:'numeric',month:'short'})+'</b><span>'+time+'</span><span>'+esc(job)+'</span></div>').join('');
 return '<details class="card pbd" '+(week===sun(today())?'open':'')+'><summary>Suggested workshop sessions · '+range(week,add(week,6))+'</summary>'+note('Kuwait time. Proposed overlaps for the small robot team. Confirm attendance and room access. Practice and event dates take priority.')+plans+'<div class="actions">'+btn('nav:4','Volunteer shifts','CalendarDays','tiny')+(ownerAccess?btn('nav:12','Full availability','Lock','tiny'):'')+'</div></details>'
}
const teamLinks={};
const smallName=()=>state.smallName||'Smol Robo';
function taskTools(t){
 let canEdit=ownerAccess||chosen&&me<6&&owned(t,me),canAssign=t.status!==3&&ownerAccess&&t.g!==3;
 const docs=state.files.filter(f=>f.task===t.id&&f.category==='CAD');
 const rel=state.steps.filter(s=>s.task===t.id&&s.published);
 return (t.confirmed?'':('<div class="actions">'+((t.g===3?isVol(me):t.owner>=0)?btn('work:'+t.id,'Log work','Camera','primary'):'')+(canAssign?btn('assign:'+t.id,t.owner<0?'Assign':'Reassign','Users'):'')+(ownerAccess&&t.status!==3?btn('edit:'+t.id,'Edit','Pencil'):'')+btn('upload:'+t.id,'Upload','Upload')+'</div>'))+
 (t.g!==3&&!t.confirmed?'<div class="linkedpanel"><div class="between"><b>CAD & build</b>'+(canEdit?btn('attachcad:'+t.id,t.cad?'Edit link':'Link CAD','Link2','tiny'):'')+'</div><div class="actions">'+(t.cad?out(t.cad,'Open CAD'+(t.revision?' · '+t.revision:''),'Box'):'')+docs.map(f=>btn('download:'+f.id,esc(f.name),'Download','tiny')).join('')+(!t.cad&&!docs.length?(t.g===0?out(teamLinks.base,'Open base','Box')+out(teamLinks.folder,'Robot modules','Folder'):'<small>Awaiting a design from the task owner.</small>'):'')+(rel.length?btn('stepfor:'+t.id,'View step','BookOpen','tiny'):'')+'</div></div>':'')+
 (['notebook','book','review','interview','submit'].includes(t.id)?btn('nav:7','Judging evidence','Trophy','link'):'')+
 (state.parts.filter(p=>p.task===t.id&&(p.owner===me||ownerAccess)).map(p=>btn('editpart:'+p.id,'Check '+esc(p.name),'Package','link')).join(''))
}
function cadDialog(id){
 const t=task(id);
 openbox('Link CAD to task',note(esc(t.title))+field('Design or assembly link',inp('url',t.cad||'','url','placeholder="https://…" maxlength="1200"'))+field('Revision',inp('revision',t.revision||'','text','placeholder="Fusion v12" maxlength="80"'))+notice('In Fusion, right-click this design in the Data Panel and choose Share Link. Other board members can see this URL. Use team-restricted permissions for private CAD. Clear the field to unlink.'),'Save CAD',d=>commit('cad',{...d,id}))
}
function rotation(t){
 const history=state.lastAssign;let list=volunteersList.filter(i=>i!==t.owner&&!(i===6&&t.start===t.due&&new Date(t.start+'T12:00Z').getUTCDay()===4)&&(i!==7||today()<='2026-12-28'&&t.start<='2026-12-28'));
 const weight=i=>(history[0]?.actor===i?12:0)+(history.find(h=>h.title===t.title)?.actor===i?24:0)+state.tasks.filter(x=>x.owner===i&&x.status!==3).length*3+history.filter(h=>h.actor===i).length+hours(i)/300;
 return list.sort((a,b)=>weight(a)-weight(b))[0]??-1
}
function reassign(id){
 const t=task(id),v=t.g===3,pick=v?rotation(t):undefined;
 openbox(t.owner<0?'Assign a job':'Reassign task','<h3>'+esc(t.title)+'</h3>'+note('Current owner · '+N(t.owner))+
 field('New owner',sel('owner',(v?volunteersList:participants).filter(i=>i!==t.owner).map(i=>opt(i,state.names[i]+(v?' · '+state.tasks.filter(x=>x.owner===i&&x.status!==3).length+' open':''),pick)).join('')))+
 (v?notice('Suggested rotation · '+N(pick)+'. Based on recent assignments, open jobs and availability. Confirm the shift before assigning.'):'')+
 note('Previous entries stay with their authors. The new owner can mark it done or add a work entry.'),'Save assignment',d=>commit('assign',{id,owner:+d.owner}))
}
function fileInput(){return '<div class="photochoice"><b>Evidence</b><div class="actions"><label class="uploadbutton">'+ic('Camera')+'Take photo<input type="file" id="camera" name="camera" accept="image/*" capture="environment"></label><label class="uploadbutton">'+ic('Paperclip')+'Choose files<input type="file" multiple name="uploads" id="uploads"></label></div><small>Visible to the team · 6 files maximum, 25 MB each</small><div id="chosen"></div><div id="camPanel"></div></div>'}
let photoList=[];
const attachmentInfo = new WeakMap();
const attachmentPreviews = new Set();
function attachmentDetails(file) {
 if(!attachmentInfo.has(file))attachmentInfo.set(file,{id:uid(),caption:'',url:/^image\/(jpeg|png|webp|gif|avif)$/.test(file.type)?URL.createObjectURL(file):''});
 const value=attachmentInfo.get(file);if(value.url)attachmentPreviews.add(value.url);return value;
}
function releaseAttachmentPreviews() {
 for(const url of attachmentPreviews)URL.revokeObjectURL(url);
 attachmentPreviews.clear();
}
modal.addEventListener('close',releaseAttachmentPreviews);
function collectPhotos(){return photoList}
function wireFiles(){
 photoList=[];
 function show(){
  $('chosen').innerHTML=photoList.map((f,i)=>{
   const info=attachmentDetails(f);
   return '<div class="evidenceUpload">'+(info.url?'<img src="'+info.url+'" alt="'+esc(f.name)+'">':'')+
    '<label><b>'+esc(f.name)+'</b><small>'+Math.ceil(f.size/1024)+' KB</small>'+
    '<input data-caption="'+i+'" value="'+esc(info.caption)+'" placeholder="What does this file show?" aria-label="Caption for '+esc(f.name)+'" maxlength="1000"></label>'+
    ico('unpick:'+i,'X','Remove attachment')+'</div>'
  }).join('')
 }
 $('chosen').oninput=e=>{
  if(e.target.dataset.caption!==undefined)attachmentDetails(photoList[+e.target.dataset.caption]).caption=e.target.value;
 };
 for(const k of ['camera','uploads'])$(k).onchange=e=>{
  const incoming=Array.from(e.target.files);e.target.value='';
  if(incoming.length+photoList.length>6||incoming.some(f=>!f.size||f.size>25000000))return writeError('Choose up to six files of up to 25 MB each.');
  photoList.push(...incoming);show()
 };
 enableCamera(show);
 $('chosen').onclick=e=>{const b=e.target.closest('[data-do^="unpick:"]');if(!b)return;e.preventDefault();e.stopPropagation();photoList.splice(+b.dataset.do.split(':')[1],1);show()}
}
function dutyFields(i,date){
 const list=[0,1,2,3].filter(n=>{const c=fixedIndex(state,n,date);return c?.actor===i&&!c.finished&&!state.batches[n]?.finished});
 return field('Claimed duty',sel('duty',opt(-1,'General volunteer work',-1)+list.map(n=>opt(n,dutyNames[n],-1)).join(''),'id="whichDuty"'))+'<div id="dutyMore"></div>'
}
const confirmDuty=i=>i<2?'':'<label class="checkline">'+inp(i===3?'cutOK':'releaseOK','yes','checkbox','required')+esc(i===3?'I am eligible, shop-trained and authorized. I have the approved cut list.':'The builders released these spare assemblies for disassembly.')+'</label>';
function wireDutyFields(){
 let el=$('whichDuty');el.onchange=()=>{let n=+el.value;$('dutyMore').innerHTML=n<0?'':confirmDuty(n)+'<label class="checkline">'+inp('finish','yes','checkbox')+(n>=2?'The entire batch is finished':'This duty is finished for this date')+'</label>'+note('For partial work, leave this unchecked and write what remains in Next step.')}
}
function dutyDone(i){
 return state.dutyChecks?.[today()]?.[i]??!!(fixedIndex(state,i,today())?.finished||state.batches[i]?.finished)
}
function sharedRow(i,t){
 const done=t?t.status===3:dutyDone(i),name=t?t.title:dutyNames[i];
 const action=t?'toggleShared:'+t.id:'checkDuty:'+i,canCheck=chosen&&(ownerAccess||isVol(me));
 const details=t?(t.block||t.proof):dutyInfo[i];
 const text='<b>'+esc(name)+'</b><small>'+esc(details)+'</small>';
 return '<div class="sharedRow '+(done?'checked':'')+'">'+
 (canCheck?ico(action,done?'CircleCheck':'Circle',(done?'Reopen ':'Complete ')+name,'ghost square'):ic(done?'CircleCheck':'Circle',19))+
 (t?btn('task:'+t.id,text,'','ghost sharedTitle'):'<div class="sharedTitle">'+text+'</div>')+
 (t&&!done?due(t):'')+'</div>'
}
function volunteers(){
 const tasks=state.tasks.filter(t=>t.g===3).sort(sorting);
 const names=volunteersList.map(i=>'<span class="who">'+aicon(i)+'<b>'+N(i)+'</b></span>').join('');
 return '<section class="card sharedTasks"><div class="volNames">'+names+'</div>'+
 section('Today · '+fmt(today()))+dutyNames.map((_,i)=>sharedRow(i)).join('')+
 section('Shared tasks'+(tasks.some(late)?overdueFace():''),isCore()?btn('new:3','Add task','Plus','tiny'):'')+
 tasks.filter(t=>t.status!==3).map(t=>sharedRow(null,t)).join('')+
 (done(tasks)?'<details class="pbd"><summary>Completed · '+done(tasks)+'</summary>'+tasks.filter(t=>t.status===3).map(t=>sharedRow(null,t)).join('')+'</details>':'')+'</section>'
}
function weeklyPlan(){
 const phases=[
  [],
  ['Check the drive controls and record the small robot baseline.','Run odometry measurements and prepare the programming handoff.','Test the autonomous start and record failures.','Compare the same start on both robots.','Review interference, recovery time and spare parts.','Confirm the field booking and finish the student records.','Run the two robots together. Save the working versions.'],
  ['Identify the most frequent failure from paired driving.','Compare intake revisions using the same test.','Run an endurance test and record stoppages.','Recheck the main paired-run fault.','Rehearse inspection and demonstrate the fixes.','Each student locates evidence of one failed idea and its retest.','Freeze the checked configuration. Hold upgrades until after practice.'],
  ['Inspect both robots and label spares.','Restore the working code and confirm driver assignments.','Practice readiness check. Verify the notebook can be opened.','Practice day 1 · baseline runs and match IDs.','Practice day 2 · compare one change.','Practice day 3 · both robots and recovery.','Internal deadline · submit the digital notebook and verify receipt.'],
  ['Official notebook deadline. Verify submission with the organizer.','Rehearse team interviews with actual test evidence.','Rotate who explains mechanisms, code and decisions.','Repeat skills runs and practice recovery.','Pack charged equipment, spares and approved tools.','Check travel arrangements, contacts and event instructions.','Final pit check and a short driver warm-up. Keep the working setup.']
 ];
 const index=Math.round((Date.parse(week)-Date.parse(base))/604800000);
 return scheduleRows.map(([day,time,task],i)=>{
  const d=add(week,i);
  if(['2027-01-31','2027-02-01'].includes(d))return [day,'16:00–20:00','Kuwait VEX U · venue schedule subject to organizer updates.'];
  if(index<0||index>4)return [day,'Unconfirmed','Check the team calendar.'];
  if(index===3&&i>=3&&i<=5)time='Confirm time';
  return [day,time,phases[index][i]||task]
 })
}
let activeStream=null;
function stopCamera(){
 if(activeStream)activeStream.getTracks().forEach(t=>t.stop());activeStream=null
}
modal.addEventListener('close',stopCamera);
if(typeof window.addEventListener==='function')window.addEventListener('pagehide',stopCamera);
function enableCamera(refresh){
 const panel=$('camPanel'),capture=$('camera');
 if(!panel||!navigator.mediaDevices?.getUserMedia||window.matchMedia?.('(pointer: coarse)').matches)return;
 capture.addEventListener('click',async e=>{
  e.preventDefault();if(activeStream)return;
  if(photoList.length>=6){writeError('Remove an attachment before taking another photo.');return}
  panel.innerHTML=note('Allow camera access to take a photo. Nothing is uploaded until you save.');
  try{
   const stream=await navigator.mediaDevices.getUserMedia({video:{facingMode:{ideal:'environment'}},audio:false});
   if(!panel.isConnected||!modal.open){stream.getTracks().forEach(t=>t.stop());return}
   activeStream=stream;
   panel.innerHTML='<video autoplay muted playsinline></video><div class="actions"><button type="button" class="primary">Capture photo</button><button type="button">Stop camera</button></div>';
   const video=panel.querySelector('video');video.srcObject=stream;
   const [snap,stop]=panel.querySelectorAll('button');
   stop.onclick=()=>{stopCamera();panel.innerHTML=''};
   snap.onclick=()=>{
    if(!video.videoWidth||!video.videoHeight)return;
    const canvas=document.createElement('canvas');canvas.width=video.videoWidth;canvas.height=video.videoHeight;
    canvas.getContext('2d').drawImage(video,0,0);snap.disabled=true;
    canvas.toBlob(blob=>{
     if(blob&&panel.isConnected&&modal.open&&photoList.length<6){photoList.push(new File([blob],'workshop-'+Date.now()+'.jpg',{type:'image/jpeg'}));refresh()}
     stop.click()
    },'image/jpeg',.92)
   }
  }catch{stopCamera();panel.innerHTML=notice('Camera unavailable. Allow camera access in this browser, or use Choose files.')}
 })
}

function taskOverview(tasks){
 const complete=done(tasks),pct=percent(complete,tasks.length);
 const counts=statuses.map((_,i)=>tasks.filter(t=>t.status===i).length);
 const behind=tasks.filter(late).length;
 return '<section class="card boardProgress" aria-label="Progress for matching tasks"><div class="between"><div><strong>'+complete+' of '+tasks.length+' complete</strong>'+(behind?' <span class="behind">'+behind+' overdue</span>':'')+'</div><b>'+pct+'%</b></div>'+
 '<div class="statusTrack" aria-hidden="true">'+[3,1,2,0].map(i=>'<i class="tone'+i+'" style="flex:'+counts[i]+'"></i>').join('')+'</div>'+
 '<div class="statusKey">'+statuses.map((label,i)=>'<span><i class="tone'+i+'"></i>'+label+' <b>'+counts[i]+'</b></span>').join('')+'</div></section>'
}
function jobCard(t){
 const info=t.block?'Waiting · '+t.block:'';
 const label=['Small robot','Big robot','Shared','Volunteer job'][t.g];
 const symbol=['Box','Boxes','Users','HandHeart'][t.g];
 return '<article class="card jobcard"><button class="jobmain" data-do="task:'+t.id+'">'+
 '<span class="jobtags">'+tag(ic(symbol,14)+label,'g'+t.g)+stat(t)+'</span>'+
 '<b>'+esc(t.title)+'</b>'+
 (info?'<span class="jobdep">'+ic('Link2',14)+esc(info)+'</span>':'')+
 '<span class="jobtime">'+ic('CalendarDays',15)+due(t)+'<span>'+ic('Clock',14)+dur(t.est)+'</span></span></button>'+
 '<div class="jobfoot"><button data-do="'+(t.owner<0?'task:'+t.id:'person:'+t.owner)+'">'+aicon(t.owner)+N(t.owner)+'</button>'+
 (t.partner>=0?'<button data-do="person:'+t.partner+'">'+aicon(t.partner)+N(t.partner)+'</button>':'')+
 ico('task:'+t.id,'ChevronRight','Open '+t.title,'ghost square')+'</div></article>'
}
