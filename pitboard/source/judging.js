const notebookURL='https://library.globalrobotics.org/hc/en-us/articles/51134310278804-Engineering-Notebook-Rubrics';
const interviewURL='https://library.globalrobotics.org/hc/en-us/articles/50475276523668-Team-Interview-Rubrics';
const studentURL='https://library.globalrobotics.org/hc/en-us/articles/51372675292820';
const rubrics=[
 ['Find the evidence','Can someone locate a decision quickly using an index, headings and page references?'],
 ['Credit the author','Can we tell which student wrote each entry or made each drawing?'],
 ['Show the timeline','Are dates and versions traceable across the season, including honest gaps?'],
 ['Credit outside ideas','Where did the idea, code or assistance come from, and what did the team change?'],
 ['Define the problem','What job needs to be done, and how do rules and physical limits constrain success?'],
 ['Connect to scoring','Which scoring objective does the team’s design serve? Explain the team’s own reasoning.'],
 ['Compare ideas','Show at least two options considered, with sketches and a reason for the choice.'],
 ['Prototype','What did you model or build to test an assumption? Identify the revision.'],
 ['Make the test repeatable','Identify the setup, conditions, measurement method and trial count.'],
 ['Capture actual results','Include comparable measurements, failures and observations.'],
 ['Explain decisions','What did those results tell you to keep, change or reject?'],
 ['Explain the mechanism','Show how the parts work together using an annotated view and dimensions.'],
 ['Explain the program','Show the control logic and what changed between tested versions.'],
 ['Trace changes to tests','Connect a measurement to a revision, then show its retest.'],
 ['Reflect as you go','What surprised you, and how did it affect the next session?'],
 ['Show repeated cycles','Where did the team revisit the same problem and compare the outcomes?'],
 ['Own the work','Can you demonstrate a particular decision or contribution you made?'],
 ['Tell the story','Which idea failed, and how did you arrive at the current solution?'],
 ['Show how you know','Explain an actual test and the result without reading a script.'],
 ['Learn together','Describe something you taught a teammate or learned from them.'],
 ['Decide together','Explain a disagreement, the alternatives and how the team resolved it.'],
 ['Make outside ideas your own','What was borrowed, credited, adapted and tested? Can you explain it?']
];
const sections=[['Organization',0,4],['Define',4,7],['Develop solutions',7,11],['Optimize',11,14],['Reflection & iteration',14,16],['Explain your learning',16,19],['Working with others',19,22]];
const official=()=>'<div class="references">'+[[EVENT,'Kuwait VEX U event'],['https://manuals.vex.com/','Override manual · section 6'],[notebookURL,'Notebook rubric'],[interviewURL,'Interview rubric'],[studentURL,'Student-centered policy'],['https://pd.vex.com/training/competition/judges-certification-course/lesson-1-what-teams-submit','What teams submit']].map(([url,label])=>out(url,label)).join('')+'</div>';
function judging(){
 const interview=judgeMode===1,max=interview?2:4,start=interview?16:0,n=interview?6:16,ratings=Array.from({length:n},(_,i)=>state.ratings[i+start]?.score).filter(Number.isInteger),sum=ratings.reduce((a,b)=>a+b,0);
 return '<div class="toolbar">'+viewTabs(['Notebook · 64','Interview · 12'],judgeMode,'judge')+out(interview?interviewURL:notebookURL,'Official rubric')+'</div>'+
 '<div class="card scorehead">'+cat()+'<div><h2>'+ratings.length+' / '+n+' reviewed</h2>'+progress(ratings.length,n,'orange')+note(ratings.length===n?'Practice total · '+sum+' / '+(n*max):ratings.length?'Reviewed rows · '+sum+' / '+(ratings.length*max)+' possible. Finish all rows for a total.':'Start with one real example. Unreviewed rows have no score.')+'</div>'+tag('Self-review','g0')+'</div>'+
 note('Internal practice prompts based on the VEX rubric. Use the linked rubric for the exact descriptors. '+(interview?'Score each response from 0 to 2. Encourage a natural conversation with examples.':'Rate each criterion from 1 to 4. Keep the official notebook in the students’ own words.'))+
 sections.filter(([,a])=>interview?a>=16:a<16).map(([name,a,b])=>{
   const items=rubrics.slice(a,b);
   return panel(esc(name),items.map(([label,h],j)=>{
    const i=a+j,r=state.ratings[i];
    return '<button class="judgeitem" data-do="rate:'+i+'"><span><b>'+esc(label)+'</b><small>'+esc(h)+'</small>'+(r?'<small class="evidence">'+N(r.actor)+' · '+esc(r.evidence)+(r.next?' · Next — '+esc(r.next):'')+'</small>':'')+'</span>'+tag(r?.score!=null?r.score+' / '+max:'Review',r?.score===max?'s3':r?.score!=null?'g0':'')+'</button>'
   }).join(''),tag(((b-a)*max)+' points'))
 }).join('')+panel('Official references',official())
}
function rateDialog(i){
 const [title,question]=rubrics[i],r=state.ratings[i],interview=i>=16;
 if(!isCore())return openbox(title,note(esc(question))+note(esc(r?.evidence||'No evidence reviewed yet.'))+note(esc(r?.next||'Ask a participant to record a self-review.')));
 openbox(title,note(esc(question))+field('Team practice score',sel('score',opt('','Needs review',r?.score??'')+(interview?['No example yet','Mentioned','Specific example']:['Beginning','Developing','Proficient','Exemplary']).map((s,j)=>opt(j+(interview?0:1),(j+(interview?0:1))+' · '+s,r?.score)).join('')))+field(interview?'Example from the rehearsal':'Notebook page or dated evidence',ta('evidence',r?.evidence||'','Point to your evidence','maxlength="350"'))+field('Next improvement',ta('next',r?.next||'','Who will do what, and by when?','maxlength="350"'))+out(interview?interviewURL:notebookURL,'Consult the official rubric'),'Save review',d=>commit('rate',{...d,i,score:d.score===''?null:+d.score}))
}
const runTypes=['Intake','Autonomous','Driving','Full match'];
function practice(){
 const runs=state.runs.filter(r=>practiceGroup===-1||practiceGroup===r.g);
 const rate=r=>Math.round(100*r.success/r.trials)+'%';
 return '<div class="toolbar">'+viewTabs(['All robots','Small robot','Big robot','Together'],practiceGroup+1,'practices')+(task('p1')?btn('task:p1','Jan 20–22 plan','Flag','tiny'):'')+'</div>'+
 panel('Run one controlled comparison',numbered([['Set a baseline · Jan 20','Start from the same position and battery condition. Save robot and code versions. Count clean runs, jams, cycle time and collisions.'],['Change one thing · Jan 21','Pick the biggest repeat failure. Keep conditions constant and repeat the test.'],['Check recovery · Jan 22','Drive both robots together, rehearse a failure and restore the working version. Finish the notebook review.']])+notice('Start testing now. Ten repetitions is a suggested practice target. These are team measures, separate from official judging scores.'))+
 panel('Test history',runs.length?runs.map((r,index)=>{
  const prev=runs.slice(index+1).find(x=>x.kind===r.kind&&x.g===r.g);
  return '<article class="run"><div class="between"><b>'+esc([runTypes[r.kind],r.g===2?'Together':groups[r.g],r.version].join(' · '))+'</b>'+tag(r.success+'/'+r.trials+' · '+rate(r),'s1')+'</div><small>'+N(r.actor)+' · '+fmt(r.date)+(r.seconds!==null?' · '+r.seconds+' s median':'')+(prev?' · Previous '+esc(prev.version)+' '+rate(prev):'')+'</small><p>'+esc(r.conditions)+'</p><b>'+esc(r.result)+'</b></article>'
 }).join(''):empty('No practice results yet','Record a real baseline before comparing changes.',isCore()?btn('newrun','Log the first test','Plus','primary'):''))+
 panel('Ready for practice?',mini(['sw','drive','joint','insp','back','dryrun','freeze'].map(task).filter(Boolean)))
}
function runDialog(){
 openbox('Log a test',twos(field('Test',sel('kind',options(runTypes,0))),field('Robot',sel('g',options(['Small robot','Big robot','Together'],Math.max(0,practiceGroup)))))+
 twos(field('Test date',inp('date',today(),'date','required max="'+today()+'"')),field('Robot / code revision',inp('version','','text','required maxlength="100"')))+twos(field('Attempts',inp('trials',10,'number','min="1" required')),field('Successful runs',inp('success','','number','min="0" required')))+field('Median time in seconds, if measured',inp('seconds','','number','min="0" step="any"'))+field('Setup and success condition',ta('conditions','','Distance, start, battery, measured outcome','required maxlength="300"'))+field('Failure, decision and next test',ta('result','','What should we keep or change?','required maxlength="600"')),'Save result',d=>commit('run',{...d,id:uid(),kind:+d.kind,g:+d.g,trials:+d.trials,success:+d.success,seconds:d.seconds===''?null:+d.seconds}))
}
async function loadManager(){
 if(local)return;
 try{managementData=await (await api('management')).json();if(page===12)render()}catch{managementData=null}
}
function manager(){
 if(!ownerAccess)return settings();
 if(!managementData)return panel('Private management',note('Private details are not loaded.'),btn('managerload','Load','RefreshCw','tiny'));
 return (typeof backupPanel==='function'?backupPanel():'')+(typeof catPanel==='function'?catPanel():'')+attentionPanel()+notice('Only the signed-in site owner can see these coaching notes and full availability. Select a name to review work and add a private note.')+
 (managementData.project?panel('Fusion project',note('The original folder stays in this owner view. Attach individual design links to tasks after checking permissions.'),out(managementData.project,'Open Fusion','Box')):'')+panel('Unresolved decisions',mini(['notebook','sw','desk','vcheck','merge','joint','book','submit'].map(task).filter(t=>t&&t.status!==3)))+
 '<details class="card pbd"><summary>Parts assigned to the team</summary>'+partsBoard(true)+'</details>'+
 panel('Performance check',state.names.map((name,i)=>'<button class="judgeitem" data-do="person:'+i+'"><span><b>'+N(i)+'</b><small>'+esc(feedback(i))+'</small></span>'+ic('ChevronRight',16)+'</button>').join(''))+
 panel('Availability · Kuwait time',managementData.availability.map(([name,d])=>'<div class="run"><b>'+esc(name)+'</b>'+note(esc(d))+'</div>').join(''))+
 panel('CAD handoff',numbered(managementData.handoff)+mini(['fit','front','frame','merge'].map(task).filter(Boolean)))+panel('Session rules',numbered(managementData.guide))+panel('Official references',official())
}
function teamPlanDialog(){
 openbox('Driver and notebook',field('Second driver',sel('driver2',opt(-1,'Still deciding',state.driver2)+participants.filter(i=>i!==2).map(i=>opt(i,state.names[i],state.driver2)).join('')))+field('Team notebook URL',inp('bookLink',state.bookLink,'url','placeholder="https://…" maxlength="1200"'))+notice('Use a team-restricted URL. Other board members can see this address. Verify submission separately with the organizer.'),'Save',d=>commit('plan',{driver2:+d.driver2,bookLink:d.bookLink}))
}
function settings(){
 const share=panel('Board access',note('Board members can choose their name, view uploads and contribute. Names are self-selected. Only the signed-in owner manages settings and private feedback.')+'<div class="actions">'+btn('share','Share board','Share2','primary')+btn('profile','Switch name','UserRound')+btn('signoutname','Clear my name','LogOut')+'</div>');
 if(!ownerAccess)return share+panel('Owner access',note('Sign in using the ChatGPT account that owns Pitboard to manage assignments, deadlines and coaching notes.')+'<a class="out" href="/signin-with-chatgpt?return_to=%2F%3Fsettings%3D1" target="_top">Sign in as the owner</a>')+panel('Official references',official());
 return share+panel('Owner controls','<div class="actions">'+btn('nav:12','Management','Lock')+btn('teamplan','Driver & notebook','Settings')+btn('backup','Back up with files','Download')+btn('csv','Activity CSV','FileText')+'</div>'+note('To move an open assignment, open its task and choose Reassign. Your backup includes private notes. Keep it private.')+'<a class="out" target="_top" href="/signout-with-chatgpt?return_to=%2F">Sign out of owner account</a>')+
 '<form id="prefs">'+panel('Roster and roles',state.names.map((n,i)=>twos(field('Name '+(i+1),inp('n'+i,n,'text','required maxlength="36"')),field('Role',inp('r'+i,state.roles[i],'text','required maxlength="90"')))).join(''))+
 panel('Internal deadlines',note('Changing team reminders leaves individual task dates unchanged.')+state.milestones.map((m,i)=>m[2]==='Team'?field(m[0],inp('m'+i,m[1],'date','required')):'').join('')+'<button class="primary" type="submit">Save settings</button>')+'</form>'
}
async function workshopAction(a,v,i){
 switch(a){
 case 'attachcad':cadDialog(v);break;
 case 'assign':reassign(v);break;
 case 'claimduty':openbox('Claim '+dutyNames[i],note(N(me)+' · '+long(dailyDate))+note(esc(dutyInfo[i]))+confirmDuty(i),'Claim duty',d=>commit('claimDuty',{...d,i,date:dailyDate}));break;
 case 'dropduty':await commit('claimDuty',{i,date:dailyDate,release:true},fixedIndex(state,i,dailyDate).actor);break;
 case 'dutylog':work('',fixedIndex(state,i,dailyDate).actor,false,i);break;
 case 'newbatch':openbox('Start a new batch?',note('The previous handoffs and tokens stay in the log. This creates a fresh two-week target.'),'Start batch',()=>commit('batch',{i}));break;
 case 'renameSmall':
  openbox('Rename small robot',field('Display name',inp('name',smallName(),'text','required maxlength="56"'))+note('The Fusion filename and links stay the same.'),'Save name',d=>commit('robotName',{name:d.name}));break;
 case 'teamplan':teamPlanDialog();break;
 case 'managerload':await loadManager();break;
 case 'signoutname':setLocal('me','');chosen=false;me=0;render();choose();break;
 case 'newpart':partDialog();break;
 case 'editpart':partDialog(v);break;
 case 'partmode':partMode=['all','unknown','short'][i];render();break;
 case 'frombom':{if(!chosen){choose();break}let p=demandItems[i];partDialog(state.parts.find(x=>x.name===p.name&&x.size===p.size&&x.g===p.g)?.id,p);break}
 case 'bookchoose':bookGroup=i;bookPage=0;render();break;
 case 'flip':bookPage+=i;render();break;
 case 'openpage':bookPage=i;render();break;
 case 'stepfor':bookGroup=state.steps.find(x=>x.published&&x.task===v).g;bookPage=stepsFor().findIndex(x=>x.published&&x.task===v)+1;go(9);break;
 case 'addstep':stepDialog();break;
 case 'editstep':stepDialog(v);break;
 case 'checkstep':await commit('stepDone',{id:v});break;
 case 'fusion':fusionHelp();break;
 case 'judge':judgeMode=i;render();break;
 case 'rate':rateDialog(i);break;
 case 'practices':practiceGroup=i-1;render();break;
 case 'newrun':runDialog();break;
 default:return false
 }
 return true
}
