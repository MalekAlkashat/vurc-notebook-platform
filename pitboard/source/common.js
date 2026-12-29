const EVENT='https://events.vex.com/robot-competitions/college-competition/VE-U-27-67123.html';
const statuses=['To do','In progress','Waiting','Done'],groups=['Small robot','Big robot','Team','Volunteers'];
const base='2026-12-27', add=(d,n)=>new Date(Date.parse(d+'T12:00Z')+n*86400000).toISOString().slice(0,10),today=()=>new Date(Date.now()+10800000).toISOString().slice(0,10),sun=d=>add(d,-new Date(d+'T12:00Z').getUTCDay());
const milestones=[
['Registration closes','2027-01-03','Official','Confirm the team is registered before 23:59 Kuwait time. Save the confirmation privately.'],
['First paired run','2027-01-09','Team','Both robots drive on the same field. Save the settings and record failures.'],
['Feature freeze','2027-01-16','Team','Choose a reliable configuration. Defer unproven upgrades.'],
['Practice ready','2027-01-19','Team','Both robots checked, drivers briefed and backups verified.'],
['Practice competition','2027-01-20','Practice','Run the baseline on Jan 20, compare a single change on Jan 21 and retest on Jan 22.','2027-01-22'],
['Final readiness & submission target','2027-01-23','Team','Lock the tested build, check the notebook as a viewer and save proof of submission.'],
['Digital notebook due','2027-01-24','Official','Use the organizer’s submission instructions. Do not assume a midnight cut-off.'],
['Kuwait VEX U · Override','2027-01-31','Official','Kuwait University Cultural Center · 4–8 pm both days. Check the organizer’s latest agenda.','2027-02-01']];
const roles=['Intake design & build','Chassis CAD & integration','Chassis & drivetrain','Claw & odometry','Big robot mechanics','Big robot controls','Workshop volunteer','Workshop volunteer','Workshop volunteer'];
const fixedDuties=['Clear the work area and check shared tools','Organize supply trays and reset the workspace','Sort the organizer box by part type','Leave the worktable completely empty','Clean and tidy the whole work area','Disassemble designated spare assemblies and return parts to their labeled bins','Cut long channels to the approved lengths'];
const habits=Array.from({length:3},()=>fixedDuties.slice());
function updateRoster(s){
 if(!s||s.workshopVersion>=2)return initWorkshop(s);
 for(let j=0;j<3;j++){
  s.names[6+j]=['Volunteer A','Volunteer B','Volunteer C'][j];
  s.roles[6+j]=roles[6+j];
  s.habits[j]=habits[j].slice()
 }
 s.workshopVersion=2;return initWorkshop(s)
}
const coach=['Own the intake CAD file and drawing. Bring one fit question to the chassis lead and save the revised part yourself.','Own the frame and mating dimensions. Let the intake lead make intake changes. Review the interface together before merging.','Publish measured dimensions before the CAD session. Bring a fit checklist to the next build.','Record odometry drift and claw reliability over repeated trials. Flag parts that may delay integration.','Keep a separate big-robot defect list. Protect one joint field session with the small team every week.','Version the working code and track paired-run failures. Confirm a second person can restore it.',...Array(3).fill('Pick a fixed duty or an assigned one-off job. Record your own minutes and leave a clear handoff.'),'Show the control version, test results and a restore procedure to the rostered students.'];
function initial(){
const s={workshopVersion:2,rev:0,names:['Intake lead','Chassis lead','Driver','Controls lead','Mechanics lead','Software lead','Volunteer A','Volunteer B','Volunteer C'],roles:[...roles],habits:habits.map(a=>a.slice()),goal:300,tasks:[],logs:[],shifts:[],files:[],history:[],milestones:milestones.map(a=>a.slice()),notes:[]};
function t(id,title,g,owner,start,due,est,proof,partner=-1){s.tasks.push({id,title,g,owner,start:add(base,start),due:add(base,due),est,proof,deps:[],partner,status:0,block:'',done:''})}
t('base','Finalize the small robot base',0,2,0,0,45,'Photograph the square frame and post the measured mounting points. Confirm wheels turn freely.');
t('fit','Map the intake mounting points',0,0,0,0,30,'With Chassis lead, agree on reference planes, hole spacing and the intake envelope. Save one dimensioned sketch.',1);
t('frame','Model the chassis in CAD',0,1,0,1,180,'Save a versioned frame with the agreed intake mounts. Share the reference file with Intake lead.',0);
t('front','Design the front intake in CAD',0,0,0,1,180,'Own the intake subassembly. Check roller clearance and export a drawing. Chassis lead checks the interface.',1);
t('claw','Build and bench-test the claw',0,3,0,1,90,'Record open and closed positions and results from ten cycles. Note failures.');
t('reg','Verify event registration',2,0,0,1,15,'Check team registration, roster and notebook submission contact. Keep private receipts out of the shared log.');
t('sw','Confirm programmers and drivers',2,2,0,1,20,'Name primary and backup programmers and drivers for both robots. Reassign the proposed code tasks to confirmed owners.');
t('big1','Audit the big robot',1,4,0,1,60,'List what drives, what is missing and the top three defects. Create a task for each gap.');
t('big2','Map big robot controls',1,5,0,1,60,'Record ports, motor directions, code version and controller assignments.');
t('parts','Check small robot parts stock',3,-1,0,1,45,'Count requested parts against the team’s list and send shortages to Intake lead.');
t('slot','Reserve the next build space',3,-1,0,2,20,'Confirm room access and post the session window.');
t('bench','Prepare labeled storage trays',3,-1,0,2,40,'Label separate trays for the front intake, claw and odometry, using the builders’ lists.');
t('merge','Review and merge both CAD files',0,1,1,1,30,'Intake lead and Chassis lead open the same revision. Sign off fit, clearances, fasteners and a cut list before fabrication.',0);
t('intake','Build the front intake',0,0,2,2,90,'Post the installed intake and tally successful pickups, jams and misses over ten trials.');
t('mainplan','Plan the main intake together',0,0,2,2,150,'Compare two layouts with Chassis lead. Record the tradeoff, selected dimensions and whether a custom piece is needed.',1);
t('odom','Repair odometry pods',0,3,1,2,60,'Verify free travel and repeatable wheel contact. Photograph the mounts.');
t('mount','Attach and check the pods',0,3,2,3,45,'Check clearance through full travel and confirm each sensor changes in the expected direction.');
t('fab','Verify and fit the custom piece',0,2,3,3,120,'Confirm the piece is required and permitted before work. Use approved workshop procedures. Document the fit or why it was unnecessary.');
t('drive','Prepare small robot controls',0,2,1,3,120,'With the confirmed programmer, save the port map and a versioned driver-control build. Validate on hardware after integration.');
t('big3','Restore drive and main mechanism',1,4,2,5,180,'Close the blocking mechanical issues. Repeat a full drive and mechanism cycle.');
t('build','Assemble the main intake',0,3,4,4,240,'Work with Driver. Verify alignment, feed path and clearances and log a complete feed cycle.',2);
t('mech','Check the mechanical assembly',0,2,5,6,60,'Check fasteners, movement, wire routing and service access. Open a repair task for every unresolved fault.',1);
t('code','Test driver control on hardware',0,2,6,7,150,'Check every input in a clear test area. Save the known-good build and annotate port changes.');
t('bc','Test big robot driver control',1,5,5,7,120,'Confirm every control and save the tested version. Record the remaining failure modes.');
t('cal','Calibrate odometry',0,3,7,8,120,'Measure endpoint error across repeated straight and turn trials. Save the settings and range of errors.');
t('auto','Tune a reliable autonomous route',0,2,9,11,240,'Record starts, endpoints and successes over ten consistent attempts. Save a fallback.',3);
t('bauto','Test the big robot route',1,5,8,11,180,'Record repeatability and identify shared-field conflict zones.');
t('joint','Run both robots on one field',2,4,12,13,90,'Compare planned and actual paths. Measure collisions, interference and time lost. Agree on a fallback.',2);
t('review','Index the first design iterations',2,1,5,6,45,'Each student checks their own dates, drawings and test evidence. Add page references for both robots.',0);
t('improve','Compare intake revisions',0,0,14,16,120,'Keep start conditions constant. Compare two versions for pickup success, jams and median cycle time.',1);
t('reli','Run a drivetrain endurance test',0,3,14,17,90,'Repeat realistic match cycles. Record error, stoppages and recovery steps.');
t('big4','Resolve the main paired-run fault',1,4,14,17,120,'Retest the issue with the small robot and attach before and after results.',5);
t('freeze','Freeze the tested configuration',2,1,18,20,60,'Confirm both teams have a working setup and saved versions. Hold new features unless required for reliability or compliance.',0);
t('insp','Check both robots against current rules',2,4,20,22,90,'Use the current VEX U inspection material. Record each check and resolve failures before practice.',2);
t('back','Verify code backups and driver roles',2,5,21,23,60,'Restore a known-good version, confirm controllers and rehearse each driver handoff.',2);
t('credits','Check sources and credit outside ideas',2,3,10,18,40,'Each person checks where outside CAD, code, videos, advice or AI tools influenced their work. Credit them where used and compile a source list. Verify event requirements.');
t('codesum','Map the code for a non-programmer',2,5,15,19,45,'With both programmers, prepare a one-page student explanation of control flow and recovery logic. Point to the matching tests. Check event instructions.');
t('season','Trace each design change to its test',2,1,16,21,45,'Prepare a one-page season overview with notebook page links. Include an abandoned idea, controlled comparison and the evidence behind the selected version. Check event instructions.');
t('book','Review the digital notebook draft',2,0,16,22,90,'All six students verify their own contributions. Check dates, iterations, photos, failed tests, design choices and readability.',1);
t('p1','Practice 1 · establish the baseline',2,3,24,24,60,'Confirm attendance. Log match IDs, autonomous successes, cycle times, jams and robot conflicts. Each student records their own work.',4);
t('p2','Practice 2 · test one change',2,0,25,25,60,'Compare one fix to the baseline under the same conditions. Keep or revert it with evidence. Review notebook gaps.',1);
t('p3','Practice 3 · full dress rehearsal',2,5,26,26,60,'Run both robots under match conditions. Record repeat failures, driver recovery and the final software versions.',2);
t('final','Sign off both competition builds',2,2,27,27,45,'Confirm no critical defects remain, test backups and identify the approved spare parts.',4);
t('submit','Submit the student notebook',2,0,26,27,60,'Add the students’ practice analysis, check viewing permissions and submit through the organizer’s instructions. Confirm receipt before Jan 24.',1);
t('interview','Practice the team interview',2,1,28,30,45,'Each person explains one design decision and a failed test using evidence. Practice follow-up questions without a script.',5);
t('skill','Rehearse skills and recovery',2,5,29,32,90,'Run both robots with assigned drivers. Test the fallback and record successful recoveries.',3);
t('kit','Pack and check equipment',2,4,32,34,60,'Confirm both robots, controllers, approved power equipment, tools, spare parts, transport and check-in details.',3);
return initWorkshop(s)}
const dateOk=d=>typeof d==='string'&&/^20\d\d-\d\d-\d\d$/.test(d)&&Number.isFinite(Date.parse(d))&&add(d,0)===d;
function ensure(v,msg='Check the fields and try again.'){if(!v)throw Error(msg)}
function apply(s,a,seat=null,ownerAccess=false){
let {type,p}=a,actor=a.actor,now=new Date().toISOString(),valid=i=>Number.isInteger(i)&&i>=0&&i<10,lead=ownerAccess;
ensure(valid(actor)&&(!s.activeProfiles||s.activeProfiles.includes(actor))&&(seat===null||actor===seat),'Select your own profile.');
if(['catAdd','catLayout','catDelete','catRestore','catRule'].includes(type)){ensure(lead);return changeCats(s,type,p)}
const text=(v,n=4000)=>{ensure(typeof v==='string'&&v.length<=n);return v.trim()},key=id=>{ensure(/^[a-zA-Z0-9_-]{1,70}$/.test(id)&&typeof id==='string');return id};
let label='',task=id=>s.tasks.find(x=>x.id===id),t=task(p.id),who=idx=>lead||idx===actor;
function transition(t,v,b){
ensure([0,1,2,3].includes(v));b=text(b||'',500);ensure(v!==2||b,'Name the blocker and who can resolve it.');
if(v===3||v===1){ensure(t.g===3||t.owner>=0,'A participant needs to assign this job first.')}
if(type==='status'&&v===3&&t.status!==3){
 // A completion is a dated activity. It adds neither hours nor fabricated evidence.
 ensure(!s.logs.some(log=>log.id==='done-'+s.rev),'Duplicate completion ID.');
 s.logs.push({id:'done-'+s.rev,at:now,date:today(),actor,task:t.id,mins:0,note:'Done',category:'Completion',why:'',test:'',next:'',checks:[],files:[]});
}
const before=t.status;
if(t.g!==3&&v===3&&before!==3&&!t.confirmed&&!s.tokens.some(x=>x.id==='task-'+t.id)){
 award(s,'task-'+t.id,t.owner,t.title,today());
 if(t.partner>=0&&s.logs.some(l=>l.actor===t.partner&&l.task===t.id))award(s,'task-'+t.id,t.partner,t.title,today())
}
if(before===3&&v!==3)t.reopened=now;t.status=v;t.block=v===2?b:'';t.done=v===3?(t.done||today()):'';return (before!==v?statuses[before]+' → ':'')+statuses[v]+' · '+t.title+(t.block?' · '+t.block:'')
}
if(type==='deleteTask'){
 ensure(lead,'Only the board owner can delete tasks.');
 ensure(t,'This task is no longer on the board.');
 s.tasks=s.tasks.filter(x=>x!==t);
 for(const x of [...s.logs,...s.files])if(x.task===t.id){
  x.task='';x.deletedTask=t.title;x.taskGroup=t.g
 }
 for(const part of s.parts)if(part.task===t.id)part.task='';
 for(const step of s.steps)if(step.task===t.id){
  step.task='';if(!step.cad&&t.cad)step.cad=t.cad
 }
 label='Deleted · '+t.title
}else if(type==='task'){
ensure(lead||actor<6,'Participants assign tasks.');
let {title,g,owner,partner,start,due,est,proof}=p;
if(g===3)owner=partner=-1;
if(s.activeProfiles&&g!==3)ensure(s.activeProfiles.includes(owner)&&(partner===-1||s.activeProfiles.includes(partner)),'Choose an active team member.');
ensure(text(title,160)&&text(proof,1300)&&dateOk(start)&&dateOk(due)&&start<=due,'Provide a title, completion test and valid dates.');
ensure([0,1,2,3].includes(g)&&(g===3?(owner===-1||valid(owner)&&isVol(owner)):valid(owner)&&owner<6)&&(partner===-1||g!==3&&valid(partner)&&partner<6&&partner!==owner),'Check the owner and partner.');

ensure(Number.isInteger(est)&&est>0&&est<=6000);
let fields={deadline_known:true,id:key(p.id),title:title.trim(),g,owner,partner,start,due,est,proof:proof.trim(),deps:[]};
if(t){ensure(lead,'Only the board owner can edit existing task details.');if(t.owner!==owner)t.reopened=now;ensure(t.status!==3,'Reopen the task before editing.');const changes=['title','start','due','g','owner','partner','est','proof'].filter(k=>JSON.stringify(t[k])!==JSON.stringify(fields[k])).map(k=>{let display=v=>['owner','partner'].includes(k)?s.names[v]||'None':k==='g'?groups[v]:v;return k+' '+display(t[k])+' → '+display(fields[k])});Object.assign(t,fields);label='Edited · '+t.title+' · '+changes.join(' · ')}
else{ensure(!s.history.some(h=>h.task===p.id),'Choose a new task ID.');s.tasks.push({...fields,status:0,done:'',block:''});label='Added · '+title}
}else if(type==='status'){ensure(t&&!t.confirmed&&(who(t.owner)||t.partner===actor||t.g===3&&isVol(actor)),'Only the owner, partner or lead can update this task.');label=transition(t,p.status,p.block)}
else if(type==='shift'){
ensure(p.date>=today(),'Choose today or a future shift.');ensure(isVol(actor)&&dateOk(p.date)&&Number.isInteger(p.mins)&&p.mins>=15&&p.mins<=600&&Number.isInteger(p.time)&&p.time>=0&&p.time+p.mins<=1440,'Select a volunteer and a shift within one day.');
if(actor===6){
 ensure(p.time>=840&&new Date(p.date+'T12:00Z').getUTCDay()!==4,'Volunteer A can book from 2 pm except on Thursdays.');
 ensure(new Set(s.shifts.filter(x=>x.actor===6&&sun(x.date)===sun(p.date)).map(x=>x.date).concat(p.date)).size<=2,'Volunteer A can attend two days per week.');
}
ensure(actor!==7||p.date<='2026-12-28','Volunteer B has only confirmed Dec 27 and 28.');
ensure(!s.shifts.some(x=>x.actor===actor&&x.date===p.date&&x.time<p.time+p.mins&&p.time<x.time+x.mins),'This shift overlaps an existing booking.');
ensure(!s.shifts.some(v=>v.id===p.id),'This shift has already been saved.');s.shifts.push({id:key(p.id),date:p.date,time:p.time,mins:p.mins,actor,job:text(p.job,200)});label='Booked '+p.date+' · '+p.job
}else if(type==='cancel'){
let x=s.shifts.find(x=>x.id===p.id);ensure(lead&&x,'Only the board owner can cancel a booking.');s.shifts=s.shifts.filter(y=>y!==x);label='Canceled shift · '+x.date
}else if(type==='log'||type==='file'){
let files=p.files;ensure(typeof p.task==='string'&&p.task.length<=70&&Array.isArray(files)&&files.length<=6);
for(let f of files){ensure(f&&key(f.id)&&text(f.name,200)&&Number.isInteger(f.size)&&f.size>=0&&f.size<=25000000&&typeof f.image==='boolean');ensure(!s.files.some(x=>x.id===f.id));s.files.push({id:f.id,name:f.name,size:f.size,image:f.image,mime:text(f.mime||'application/octet-stream',120),caption:text(f.caption||'',1000),actor,date:p.date,task:p.task,category:text(p.category,60),at:now})}
ensure(dateOk(p.date)&&p.date<=today(),'Log completed work using today or an earlier date.');let item=task(p.task);ensure(item||!p.task);
if(type==='log'){

ensure(!item?.confirmed,'Registration is already confirmed.');const quick=!!item&&p.status===3||!item&&p.duty===-1&&text(p.note).toLowerCase()==='done';
ensure((text(p.note)||quick)&&Number.isInteger(p.mins)&&p.mins>=(quick?0:1)&&p.mins<=1440,'Enter actual time and what you did, or choose Done.');ensure(!item||(isVol(actor))===(item.g===3),'Check your profile and task.');
ensure(s.logs.filter(l=>l.date===p.date&&l.actor===actor).reduce((n,l)=>n+l.mins,0)+p.mins<=1440,'Logged time exceeds one day.');
ensure(Array.isArray(p.checks)&&p.checks.every(x=>Number.isInteger(x)&&x>=0&&x<fixedDuties.length));
if(isVol(actor)&&p.checks.includes(6))ensure(p.cutOK==='yes','Confirm your team eligibility, shop training and approved cut list before recording a cut.');
ensure(!s.logs.some(v=>v.id===p.id),'This entry has already been saved.');s.logs.push({id:key(p.id),at:now,date:p.date,actor,task:p.task,mins:p.mins,note:text(p.note)||'Done',why:text(p.why),test:text(p.test),next:text(p.next),category:quick&&!p.mins&&!text(p.why)&&!text(p.test)&&!text(p.next)&&!files.length?'Completion':text(p.category,60),files:files.map(x=>x.id),checks:recordDuty(s,p,actor,now,text)});
label=(p.mins?'Logged '+p.mins+' min':'Recorded completion')+' · '+(item?.title||p.category);
if(item&&p.status!==-1){ensure(who(item.owner)||actor===item.partner||item.g===3&&isVol(actor),'Only the owner, partner or lead can change this status.');label+=' · '+transition(item,p.status,p.block)}
}else{ensure(files.length>0);label='Uploaded · '+files.map(x=>x.name).join(', ')}
}else if(type==='correctLog'){
 const entry=s.logs.find(log=>log.id===p.id);
 ensure(entry&&(lead||entry.actor===actor),'Choose your own log or ask the owner to correct it.');
 ensure(text(p.reason,600),'Explain the correction.');
 ensure(dateOk(p.date)&&p.date<=today(),'Use the actual work date.');
 ensure(text(p.note),'Describe the work.');
 entry.date=p.date;entry.date_unknown=false;entry.note=text(p.note);entry.why=text(p.why);entry.test=text(p.test);entry.next=text(p.next);
 entry.correction={at:now,actor,reason:text(p.reason,600)};
 label='Corrected entry · '+p.reason
}else if(type==='settings'){
ensure(lead,'Only the team lead can edit settings.');
ensure(p.names.length===10&&p.roles.length===10&&p.habits.length===3&&p.milestones.length===8);
if(s.activeProfiles)ensure(p.names.every((name,i)=>s.activeProfiles.includes(i)||name===s.names[i]),'Add new writers in notebook admin.');
s.names=p.names.map(x=>text(x,200));s.roles=p.roles.map(x=>text(x,90));s.habits=p.habits.map(row=>{ensure(row.length===fixedDuties.length);return row.map(x=>text(x,160))});
ensure(s.names.every(Boolean)&&new Set(s.names.map(x=>x.toLowerCase())).size===10&&s.roles.every(Boolean)&&s.habits.flat().every(Boolean),'Use distinct names and fill each role and routine.');
s.milestones=s.milestones.map((m,i)=>{let d=p.milestones[i];ensure(dateOk(d)&&(!m[4]||dateOk(d)&&d<=m[4]));return m[2]==='Team'?[m[0],d,m[2],m[3]]:m});
label='Updated roster, duties or team deadlines'
}else if(type==='feedback'){ensure(lead&&actor<6&&valid(p.member)&&text(p.note,800));s.notes.push({actor,at:now,member:p.member,note:p.note.trim()});label='Added feedback for '+s.names[p.member]}
else label=updateWork(s,a,lead,now,text,key);
s.rev++;s.history.unshift({at:now,actor,label,...(type==='feedback'?{private:true}:{}),task:['task','status','assign','cad','deleteTask'].includes(type)?p.id:typeof p.task==='string'?p.task.slice(0,70):''});return s}
