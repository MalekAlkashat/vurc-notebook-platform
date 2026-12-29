// Both events count down to the start of the first day in Kuwait (UTC+3).
function remaining(now=Date.now(),index=4){
 const start=Date.parse(state.milestones[index][1]+'T00:00:00+03:00');
 const mins=Math.max(0,Math.floor((start-now)/60000),now<start?1:0);
 return [Math.floor(mins/1440),Math.floor(mins/60)%24,mins%60]
}
function eventClock(index=4){
 const event=state.milestones[index],compact=index===7,date=today();
 if(date>=event[1])return '<span class="eventStatus">'+(date<=event[4]?'In progress':'Complete')+'</span>';
 const labels=compact?['d','h','m']:['Days','Hours','Minutes'];
 return '<span class="'+(compact?'smallTime':'fliptime')+'">'+remaining(Date.now(),index).map((n,i)=>'<span><b>'+String(n).padStart(2,'0')+'</b>'+labels[i]+'</span>').join('')+'</span>'
}
function startClock(){
 if(document.documentElement?.style)document.documentElement.style.setProperty('--portrait','url("'+profileCat+'")');
 const tick=()=>{
  if(page!==0||document.hidden)return;
  for(const [id,index] of [['eventTime',4],['competitionTime',7]]){
   const timer=$(id);if(!timer)continue;
   const clock=eventClock(index);if(timer.innerHTML!==clock)timer.innerHTML=clock
  }
 };
 setInterval(tick,1000);document.addEventListener('visibilitychange',tick)
}
function defaultPhoto(){return '<img class="mascot tabby" alt="" src="'+profileCat+'">'}
function avatarImage(i){
 const src=state.portraits?.[i];
 return src?'<img class="userPhoto" alt="" src="'+esc(src)+'">':''
}
function overviewStrip(pct){
 return '<section class="card overviewStrip"><div class="myBadge paws">'+
 '<button class="photoEdit" data-do="'+(chosen?'portrait':'profile')+'" aria-label="'+(chosen?'Edit profile photo':'Choose your name')+'">'+
 (chosen&&avatarImage(me)||defaultPhoto())+'<i>'+ic('Camera',12)+'</i></button>'+
 btn('profile',chosen?N(me):'Choose your name','','ghost switchPerson')+(chosen?tokenBadge(me):'')+'</div>'+
 '<button class="overallBar" data-do="teamlist:-1"><span class="between"><b>Overall progress</b><strong>'+pct+'%</strong></span>'+progress(pct,100,'orange')+'</button></section>'
}
async function cropPortrait(file){
 ensure(file&&/^image\/(jpeg|png|webp|gif|avif)$/.test(file.type)&&file.size<=25000000,'Choose a JPG, PNG, WebP, GIF or AVIF up to 25 MB.');
 const url=URL.createObjectURL(file);
 try{
  const photo=new Image();photo.src=url;await photo.decode();
  const w=photo.naturalWidth,h=photo.naturalHeight,n=Math.min(w,h);
  ensure(n>0,'Choose another photo.');
  const canvas=document.createElement('canvas');canvas.width=canvas.height=240;
  const cx=canvas.getContext('2d');cx.fillStyle='white';cx.fillRect(0,0,240,240);
  cx.drawImage(photo,(w-n)/2,(h-n)/2,n,n,0,0,240,240);
  for(const q of [.86,.74,.6,.46]){const src=canvas.toDataURL('image/jpeg',q);if(src.length<54000)return src}
  throw Error('Choose another photo.')
 }finally{URL.revokeObjectURL(url)}
}
function photoEditor(){
 const person=me;let photo='',serial=0;
 openbox('Profile photo · '+state.names[person],'<div class="portraitForm"><img id="pfp" src="'+esc(state.portraits?.[person]||profileCat)+'" alt="Photo preview">'+
 '<label class="uploadFace">'+ic('Upload')+'Choose photo<input type="file" id="pickPhoto" accept="image/png,image/jpeg,image/webp,image/avif,image/gif"></label></div>'+
 notice('Other board members can see this photo. People choose their own names, so use a picture you’re comfortable sharing.')+
 (avatarImage(person)?btn('clearPortrait','Remove photo','','link'):''),
 'Save photo',()=>{ensure(photo&&person===me,'Choose a photo first.');return commit('portrait',{photo},person)});
 const save=modal.querySelector('[type=submit]'),img=$('pfp');save.disabled=true;
 $('pickPhoto').onchange=async e=>{
  const file=e.target.files[0];if(!file)return;
  const id=++serial;save.disabled=true;photo='';$('err').textContent='';
  try{const src=await cropPortrait(file);if(serial!==id||!img.isConnected)return;photo=src;img.src=src;save.disabled=false}
  catch(err){if(serial===id&&img.isConnected)writeError(err.message||'Cannot read this picture.')}
 }
}
function linkDialog(id){
 const r=state.resources?.find(x=>x.id===id);
 openbox(r?'Edit link':'Add link',field('Title',inp('title',r?.title||'','text','required maxlength="90" placeholder="Team drive"'))+field('Original URL',inp('url',r?.url||'','url','required maxlength="1200" placeholder="https://…"'))+
 notice('Other board members can see this address. The original site controls access.')+
 (r?btn('dropLink:'+id,'Remove link','','link'):''),
 'Save link',d=>commit('resource',{...d,id:r?.id||uid()}))
}
function filesPage(){
 const cad=new Map([[teamLinks.base,'Small robot base'],[teamLinks.folder,'Robot modules']].filter(([url])=>url));
 for(const item of [...state.tasks,...state.steps.filter(x=>x.published)])if(item.cad&&!cad.has(item.cad))cad.set(item.cad,item.title+(item.revision?' · '+item.revision:''));
 const extra=(state.resources||[]).map(x=>'<div class="savedLink">'+out(x.url,x.title)+((ownerAccess||x.actor===me)&&chosen?ico('editLink:'+x.id,'Pencil','Edit '+x.title):'')+'</div>').join('');
 const team=out(teamLinks.discord,'Team Discord','MessageSquare','discord')+(state.bookLink?out(state.bookLink,'Team notebook','NotebookPen'):'')+extra;
 return '<div class="linkShelf">'+panel('Team links',team)+panel('Fusion CAD',[...cad].map(([u,n])=>out(u,n,'Box')).join('')+btn('fusion','How to share CAD','Link2','link'))+'</div>'+
 panel('Official references',official(),'','officialShelf')+'<div class="uploadShelf">'+section('Uploads',tag(state.files.length+' files'))+uploadList()+'</div>'
}
async function extraAction(a,v){
 if(ownerAccess&&typeof catAction==='function'&&catAction(a,v))return true;
 if(['addLink','editLink','portrait','clearPortrait','dropLink'].includes(a)&&!chosen){choose();return true}
 switch(a){
 case 'addLink':linkDialog();break;
 case 'editLink':linkDialog(v);break;
 case 'dropLink':openbox('Remove link?',note('This removes the shortcut from Links. The original file stays in place.'),'Remove link',()=>commit('resource',{id:v,remove:true}));break;
 case 'portrait':photoEditor();break;
 case 'clearPortrait':await commit('portrait',{photo:''});break;

 default:return false
 }
 return true
}

// Frame-by-frame photo sequences. Keep the same cats during edits or sync.
let petSeed=Math.floor(Math.random()*600);
function rerollCats(){petSeed=(petSeed+1+3*Math.floor(Math.random()*200))%600}
function catRows(includeReactions=false){
 return [...(state.cats?.uploads||[]).filter(c=>includeReactions||!c.reactionOnly).map(c=>c.id),...[0,1,2].filter(i=>!state.cats?.hidden.includes(i))]
}
function petsOn(){return catRows().length>0}
function pet(row,cls=''){
 const rows=catRows(true);if(!rows.length)return '';
 if(!rows.includes(row))row=rows[0];
 const custom=typeof row==='string',src=custom&&(state.cats.uploads.find(c=>c.id===row)?.url||(local?offlineCats.get(row):'/api/cats/'+row));
 return '<span aria-hidden="true" data-row="'+row+'" class="pet '+(custom?'customPet':'pet'+row)+' '+cls+'">'+(custom?'<img src="'+esc(src)+'" referrerpolicy="no-referrer" draggable="false" alt="">':'<i></i>')+'</span>'
}
function placeCats(){
 if(!petsOn()||!app.querySelector)return;
 const rows=catRows(),n=rows.length,start=petSeed%n,first=rows[start],second=rows[(start+1)%n];
 const hero=app.querySelector('.hero');
 const header=app.querySelector('header');
 if(hero)hero.insertAdjacentHTML('beforeend',pet(first,'heroPet '+(petSeed%2?'flipped':'')));
 else if(header){
  const gap=header.lastElementChild.getBoundingClientRect().left-header.firstElementChild.getBoundingClientRect().right;
  if(gap>90&&window.innerWidth>740)header.firstElementChild.insertAdjacentHTML('beforeend',pet(first,'headerPet'));
 }
 const footer=app.querySelector('aside .bottom');
 if(footer)footer.insertAdjacentHTML('afterbegin',pet(second,'sidePet '+(petSeed%2?'flipped':'')));
 const wrap=app.querySelector('main .wrap');
 if(wrap)wrap.insertAdjacentHTML('beforeend',pet(rows[(start+2)%n],'endPet '+(petSeed%2?'flipped':'')))
 mountSavedCats()
}

// Only the authenticated Management response contains this summary.
function attentionPanel(){
 if(!ownerAccess||!managementData?.attention)return '';
 const {buckets,byGroup,date}=managementData.attention;
 const labels=['Overdue','Blocked','No update in 3 days','Unassigned jobs','Parts to resolve'];
 const groupCards=byGroup.map((g,i)=>'<div><small>'+groups[i]+'</small><strong>'+g.flagged+' of '+g.open+' open</strong>'+progress(g.flagged,g.open,'orange')+'</div>').join('');
 const detail=buckets.map((rows,i)=>'<details class="riskList" '+(i===buckets.findIndex(x=>x.length)?'open':'')+'><summary><b>'+labels[i]+'</b>'+tag(rows.length,rows.length?i===0?'late':'g0':'s3')+ic('ChevronRight',16)+'</summary>'+
 (rows.map(({id,reason})=>{
  const item=i===4?state.parts.find(x=>x.id===id):task(id);if(!item)return '';
  return '<button class="judgeitem" data-do="'+(i===4?'editpart:':'task:')+id+'"><span><b>'+esc(item.title||item.name)+'</b><small>'+(item.g===3?'Shared':N(item.owner))+' · '+groups[item.g]+' · Due '+fmt(item.due)+'</small><small class="whyRisk">'+esc(reason)+'</small></span>'+ic('ChevronRight',16)+'</button>'
 }).join('')||note('No items here today.'))+'</details>').join('');
 return panel('Where we’re falling behind',note('Flagged tasks in each group count once. A task can appear under several issues. Open a row to follow up.')+
 '<div class="riskGroups">'+groupCards+'</div>'+detail,tag(fmt(date)+' · Kuwait','g0'),'watchPanel')
}
