const isVol=i=>[6,7,8].includes(i), participants=[0,1,2,3,4,5], volunteersList=[6,7,8];
const dutyNames=['Cleaning','Organizing','Disassembly','Channel cutting'];
const dutyInfo=['Check shared tools, clear the table and leave the area tidy.','Sort the supply trays, label the organizer box and return parts to their bins.','Work on released spare assemblies only. Sort and label recovered parts. Leave a handoff.','Only eligible, shop-authorized team members may cut to an approved list. Record what remains.'];
function initWorkshop(s){
 if(!s)return s;
 // Keep empty arrays for clients still running the previous board version.
 for(const t of s.tasks)t.deps=[];
 if(s.workshopVersion>=3)return s;
 s.workshopVersion=3;
 if(s.names.length===9){s.names.push('Programmer');s.roles.push('Primary programmer · support')}
 if(s.roles[2]==='Chassis & drivetrain')s.roles[2]='Driver 1 · chassis & drivetrain';
 s.tokens=[];s.claims=[];s.batches=[null,null,{number:1,start:base,finished:''},{number:1,start:base,finished:''}];
 s.ratings={};s.steps=[];s.runs=[];s.driver2=-1;s.lastAssign=[];s.bookLink='';
 s.milestones[0]=['Team registered',base,'Confirmed','Registration confirmed by the team. Keep the receipt private.'];
 const touched=id=>s.history.some(x=>x.task===id)||s.logs.some(l=>l.task===id)||s.files.some(x=>x.task===id);
 s.tasks=s.tasks.filter(t=>!(t.g===3&&t.owner<0&&t.status===0&&/^(v[1-4][0-2]|flex[0-4][0-5])$/.test(t.id)&&!touched(t.id)));
 let update=(id,p)=>{const t=s.tasks.find(t=>t.id===id);if(t&&t.status===0&&!s.logs.some(l=>l.task===id)&&!s.history.some(x=>x.task===id))Object.assign(t,p)};
 const reg=s.tasks.find(t=>t.id==='reg');
 if(reg)Object.assign(reg,{title:'Team registration confirmed',status:3,done:reg.done||base,block:'',proof:'Confirmed by the team on Dec 27. Keep receipts private.',confirmed:true});
 update('sw',{title:'Try out a second driver with Driver',proof:'Run the same course under equal conditions. Compare clean runs, faults and recovery. Ask the owner to record the second driver in Settings.',due:'2027-01-02'});
 update('drive',{title:'Verify controls with Programmer',proof:'Driver and Programmer check the port map and driver controls. Confirm participation eligibility and who can restore the program. Save a version and test on hardware.'});
 update('build',{owner:2,partner:1,proof:'Driver and Chassis lead use Controls lead’s Wednesday handoff. Verify the intake alignment and log a complete feed cycle.'});
 update('claw',{proof:'Record open and closed positions plus ten cycles. Before Wednesday ends, hand off the claw and odometry checks to Driver.'});
 update('auto',{proof:'With Programmer, repeat the same start ten times. Record endpoint errors, successful runs and a tested fallback.'});
 update('credits',{proof:'Each student checks source credits for outside ideas, CAD, code and AI help when used. Confirm what the team changed, understood and tested.'});
 update('book',{proof:'Each participant checks their own decisions, evidence, dates, iterations, failures and readability. Confirm how the organizer accepts the notebook.'});
 const addPlan=(id,title,g,owner,start,due,est,proof,partner=-1)=>{
  if(!s.tasks.some(t=>t.id===id))s.tasks.push({id,title,g,owner,partner,start:add(base,start),due:add(base,due),est,proof,deps:[],status:0,done:'',block:''})};
 addPlan('notebook','Start the engineering notebook today',2,0,0,0,35,'Create the shared student notebook and test access. Each student writes a dated entry about their own current work. Identify earlier evidence by its real source date. Never backdate an entry.',1);
 addPlan('vcheck','Check volunteer permissions and issue the first jobs',2,0,0,1,15,'Confirm who may handle released parts and use shop tools. Assign stock count, room booking and tray labels to different available volunteers.');
 addPlan('desk','Check program eligibility and name a backup',2,5,0,1,25,'Confirm Programmer’s eligibility for competition work with the organizer. Identify a rostered student who can explain, test and restore the program.');
 addPlan('recovery','Collect original CAD versions and dated photos',0,1,0,1,45,'Share the correct Fusion revision with Intake lead. Label any later reconstruction as a retrospective and link the original evidence.',0);
 addPlan('dtest','Compare drivers on the same timed route',2,2,1,5,45,'Give each candidate identical attempts and record successful runs, errors and recovery time.');
 addPlan('pairbook','Cross-check each robot’s evidence',2,5,5,7,30,'Ask a partner to find the drawing, program revision, trial result and next change for each robot.');
 addPlan('dryrun','Rehearse inspection and an interview',2,4,14,18,45,'Run through inspection on both robots. Have every student explain one failed test, what changed and why.',5);
 s.parts=[
 ['Frame rails and mounting hardware',0,'base',2],['Intake rollers, axles and spacers',0,'front',0],
 ['Claw hardware',0,'claw',3],['Odometry pod hardware and sensors',0,'odom',3],
 ['Motor cables and connectors',0,'drive',2],['Big robot spares',1,'big1',4],['Controller and battery spares',2,'kit',5]
 ].map(([name,g,task,owner],i)=>({id:'stock'+i,name,g,task,owner,size:'',need:null,have:null,due:'2026-12-29',stage:0,note:'',at:''}));
 for(const t of s.tasks)if(t.status===3&&t.id!=='reg'&&s.logs.some(l=>l.task===t.id&&l.actor===t.owner))award(s,'task-'+t.id,t.owner,t.title,t.done);
 return s
}
function award(s,id,actor,title,date){
 if(isVol(actor)||actor<0)return;
 if(!s.tokens.some(x=>x.id===id&&x.actor===actor))s.tokens.push({id,actor,title,date});
}
function safeLink(url){
 if(!url)return '';
 ensure(typeof url==='string'&&url.length<=1200,'Enter a shorter HTTPS link.');
 let u;try{u=new URL(url)}catch{throw Error('Paste the full https:// link.')}
 ensure(u.protocol==='https:'&&!u.username&&!u.password,'Use a secure https:// link without credentials.');
 return u.href
}
const fixedIndex=(s,i,d)=>s.claims.find(c=>c.i===i&&c.date===d&&c.batch===(s.batches[i]?.number||0));
function recordDuty(s,p,actor,now,text){
 const i=p.duty;if(i==null||i===-1)return [];
 const c=fixedIndex(s,i,p.date);
 ensure(isVol(actor)&&c&&c.actor===actor&&!c.finished&&!p.task,'Choose your claimed duty for this date or log the one-off job separately.');
 const batch=s.batches[i];ensure(!batch?.finished,'This batch has already closed.');
 ensure(i!==3||p.cutOK==='yes','Confirm your eligibility, shop training and cut list before logging a cut.');
 ensure(i!==2||p.releaseOK==='yes','Confirm the spare parts have been released.');
 if(!p.finish)ensure(text(p.next),'Leave a handoff describing what remains.');
 c.note=text(p.note);c.next=text(p.next);c.mins+=p.mins;c.finished=!!p.finish;c.last=now;
 if(p.finish){
  if(batch){
   batch.finished=p.date;
   for(const record of s.claims.filter(x=>x.i===i&&x.batch===batch.number&&x.mins>0))award(s,'batch-'+i+'-'+batch.number,record.actor,dutyNames[i]+' · batch '+batch.number,p.date)
  }else award(s,'duty-'+i+'-'+p.date,actor,dutyNames[i],p.date)
 }
 return [dutyNames[i]+(p.finish?' · complete':' · in progress')];
}
function updateWork(s,a,lead,now,text,key){
 const {actor,p,type}=a,core=actor<6||lead,t=s.tasks.find(t=>t.id===p.id);
 const req=(x,n=160)=>{let r=text(x,n);ensure(r,'Fill in the required fields.');return r};
 const count=x=>{ensure(Number.isInteger(x)&&x>=0&&x<1000000,'Use a positive whole number or zero.');return x};
 const linkTask=()=>{ensure(typeof p.task==='string'&&(!p.task||s.tasks.some(t=>t.id===p.task)));return p.task};
 const category=()=>{ensure([0,1,2].includes(p.g));return p.g};
 if(type==='sharedDuty'){
  ensure((isVol(actor)||lead)&&Number.isInteger(p.i)&&dutyNames[p.i]&&typeof p.done==='boolean');
  ensure(p.date===today(),'The day has changed. Refresh to see today’s tasks.');
  if(p.done&&p.i>=2)ensure(p.confirmed===true,'Confirm the workshop requirements first.');
  s.dutyChecks??={};s.dutyChecks[p.date]??={};
  s.dutyChecks[p.date][p.i]=p.done;
  return (p.done?'Done':'Reopened')+' · '+dutyNames[p.i]+' · '+p.date
 }
 if(type==='portrait'){
  const data=p.photo;
  ensure(typeof data==='string'&&data.length<=54000&&(data===''||/^data:image\/jpeg;base64,\/9j\/[a-zA-Z0-9+/]+={0,2}$/.test(data)),'Choose a smaller image.');
  s.portraits??={};if(data)s.portraits[actor]=data;else delete s.portraits[actor];
  return data?'Updated profile photo':'Removed profile photo'
 }
 if(type==='resource'){
  const id=key(p.id),items=s.resources??=[],existing=items.find(x=>x.id===id);
  ensure(!existing||lead||existing.actor===actor,'Ask the uploader or the board owner to edit this link.');
  if(p.remove){ensure(existing);s.resources=items.filter(x=>x.id!==id);return 'Removed link · '+existing.title}
  const url=safeLink(p.url),title=req(p.title,90);
  ensure(url&&url.length<=1200&&!items.some(x=>x.id!==id&&x.url===url),'Enter a new HTTPS link.');
  const data={id,title,url,actor:existing?.actor??actor};
  if(existing)Object.assign(existing,data);else items.unshift(data);
  return (existing?'Updated link · ':'Added link · ')+title
 }
 if(type==='robotName'){
  ensure(lead,'Only the owner can rename the robot.');
  s.smallName=req(p.name,56);
  return 'Renamed the small robot';
 }
 if(type==='assign'){
  ensure(t&&t.status!==3,'Reopen this task first.');
  ensure(lead&&t.g!==3,'Volunteer tasks are shared. Only the owner can transfer other tasks.');
  ensure(participants.includes(p.owner)&&p.owner!==t.owner,'Choose another participant.');
  const old=t.owner;
  if(t.partner===p.owner)t.partner=old;
  t.owner=p.owner;t.reopened=now;
  return 'Reassigned · '+t.title+' · '+(s.names[old]||'Unassigned')+' to '+s.names[p.owner]
 }
 if(type==='cad'){
  ensure(t&&(lead||actor<6&&(actor===t.owner||actor===t.partner)),'The task owner, partner or board owner can attach CAD.');
  t.cad=safeLink(p.url);t.revision=text(p.revision,80);
  return (t.cad?'Linked CAD · ':'Removed CAD link · ')+t.title
 }
 if(type==='claimDuty'){
  ensure(isVol(actor)&&Number.isInteger(p.i)&&p.i>=0&&p.i<4&&dateOk(p.date)&&p.date>=today(),'Choose today or a future volunteer shift.');
  ensure(actor!==7||p.date<='2026-12-28','Volunteer B has no confirmed dates after Dec 28.');
  ensure(actor!==6||new Date(p.date+'T12:00Z').getUTCDay()!==4,'Volunteer A is unavailable on Thursdays.');
  const batch=s.batches[p.i];ensure(!batch?.finished,'This batch is finished.');
  const c=fixedIndex(s,p.i,p.date);
  if(c){
   ensure((actor===c.actor||lead)&&!c.mins&&p.release,'This duty has already been claimed. Pick a different one.');
   s.claims=s.claims.filter(x=>x!==c);return 'Released · '+dutyNames[p.i]+' · '+p.date
  }
  ensure(!p.release);
  ensure(p.i!==3||p.cutOK==='yes','Confirm eligibility, training, shop permission and an approved cut list.');
  ensure(p.i!==2||p.releaseOK==='yes','Confirm the builders released these spare parts.');
  s.claims.push({i:p.i,actor,date:p.date,batch:batch?.number||0,mins:0,finished:false,note:'',next:''});
  return 'Claimed · '+dutyNames[p.i]+' · '+p.date
 }
 if(type==='batch'){
  ensure(core&&[2,3].includes(p.i)&&s.batches[p.i].finished);
  s.batches[p.i]={number:s.batches[p.i].number+1,start:today(),finished:''};return 'Started another batch · '+dutyNames[p.i]
 }
 if(type==='part'){
  const part=s.parts.find(x=>x.id===p.id);
  ensure(Number.isInteger(p.owner)&&p.owner>=0&&p.owner<s.names.length&&dateOk(p.due)&&[0,1,2,3].includes(p.stage));
  const data={id:key(p.id),name:req(p.name),owner:p.owner,g:category(),task:linkTask(),size:text(p.size,120),need:p.need===null?null:count(p.need),have:p.have===null?null:count(p.have),stage:p.stage,due:p.due,note:text(p.note,500),at:now,actor};
  ensure(core||p.owner===actor&&(!part||part.owner===actor),'Choose a part assigned to you.');
  if(part)Object.assign(part,data);else s.parts.push(data);
  return 'Stock check · '+data.name
 }
 if(type==='rate'){
  ensure(core&&Number.isInteger(p.i)&&p.i>=0&&p.i<22);
  ensure(p.score===null||Number.isInteger(p.score)&&(p.i<16?p.score>=1&&p.score<=4:p.score>=0&&p.score<=2));
  const evidence=text(p.evidence,350);if(p.score!==null)ensure(evidence,'Point to a page or give a practice example for this score.');
  s.ratings[p.i]={score:p.score,evidence,next:text(p.next,350),actor,at:now};
  return 'Reviewed '+(p.i<16?'notebook':'interview')+' evidence · '+(p.i<16?p.i+1:p.i-15)
 }
 if(type==='run'){
  ensure(core&&dateOk(p.date)&&p.date<=today()&&[0,1,2,3].includes(p.kind));
  ensure(count(p.trials)>0&&count(p.success)<=p.trials,'Successes cannot exceed attempts.');
  ensure(p.seconds===null||Number.isFinite(p.seconds)&&p.seconds>=0&&p.seconds<100000);
  const r={id:key(p.id),g:category(),kind:p.kind,actor,at:now,date:p.date,trials:p.trials,success:p.success,seconds:p.seconds,version:req(p.version,100),conditions:req(p.conditions,300),result:req(p.result,600)};
  s.runs.unshift(r);return 'Test · '+r.version+' · '+r.success+'/'+r.trials
 }
 if(type==='plan'){
  ensure(lead&&[-1,0,1,3,4,5].includes(p.driver2));
  s.driver2=p.driver2;s.bookLink=safeLink(p.bookLink);return 'Updated driver and notebook access'
 }
 if(type==='step'){
  ensure(core&&[0,1].includes(p.g));const existing=s.steps.find(x=>x.id===p.id);
  ensure(!existing||lead||actor===existing.actor&&!existing.published,'Only the owner can revise a published step.');
  ensure(!p.published||lead,'The owner reviews each step before publishing.');
  ensure(Array.isArray(p.parts)&&p.parts.length>0&&p.parts.length<=35,'Enter at least one part with size and quantity.');
  ensure(!p.image||s.files.some(f=>f.id===p.image&&f.image),'Select a photo from Files.');
  const data={id:key(p.id),g:p.g,task:linkTask(),order:count(p.order),title:req(p.title),revision:req(p.revision,90),instruction:req(p.instruction,1800),check:req(p.check,650),image:p.image||'',cad:safeLink(p.cad),actor:existing?.actor??actor,at:now,published:!!p.published,done:null,parts:p.parts.map(x=>{ensure(count(x.qty)>0);return {name:req(x.name),size:req(x.size,120),qty:x.qty}})};
  ensure(!p.published||data.image&&(data.cad||s.tasks.some(t=>t.id===data.task&&t.cad)),'Publishing requires the actual build image and a CAD link.');
  ensure(data.order>0&&!s.steps.some(v=>v.g===p.g&&v.id!==data.id&&v.order===data.order),'Pick an unused page number.');
  if(existing)Object.assign(existing,data);else s.steps.push(data);
  return (data.published?'Published step · ':'Saved draft · ')+data.title
 }
 if(type==='stepDone'){
  const item=s.steps.find(x=>x.id===p.id);
  ensure(core&&item?.published,'This step needs approval.');
  item.done=item.done?null:{actor,at:now};return (item.done?'Checked · ':'Reopened · ')+item.title
 }
 throw Error('Unsupported update.')
}
