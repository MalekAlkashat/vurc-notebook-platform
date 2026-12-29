// Returned only by the authenticated owner endpoint. Never embedded in public HTML.
const management={
handoff:[
 ['Start together · 15 min','Driver shares measured mount positions. Agree on one origin, reference planes, mounting holes and clearance envelope.'],
 ['Work in parallel · 75 min','Intake lead edits the intake component and its drawing. Chassis lead edits the chassis component and mounts. Each person saves a separate revision.'],
 ['Cross-check · 20 min','Intake lead checks the chassis interface. Chassis lead checks intake fit. Open the merged assembly, inspect interference and fastener access, then agree on one release.'],
 ['Hand off · 10 min','Attach the revision to each task. Each person logs their own result. Release only the checked cut list and note who will test the physical fit.']
 ],
availability:[],
guide:[
 ['Today’s first 15 minutes','Every person picks one deliverable and one completion test. Confirm who can release spare parts. Assign one-off jobs to different available volunteers. Check the second driver and programming backup.'],
 ['Protect the CAD handoff','Driver measures. Intake lead and Chassis lead agree on the origin, hole pattern and clearance envelope. Each edits a separate component. Review the merged revision together and record the release before cutting.'],
 ['One active build per person','After 15 minutes stuck, mark Waiting. Name the blocker, the person needed and the next check time. Reassign from the open task if that person is unavailable.'],
 ['Close every session','Reserve the last ten minutes. Demonstrate the result, record evidence, and name who acts next. Each student writes their notebook entry themselves. Verify that a different person can open it.'],
 ['Run an honest review','Compare promised and delivered work. Look at dated evidence, repeatability, help given and blockers raised early. Ask what support is needed before interpreting a gap. Keep coaching notes private.'],
 ['Practice competition','Jan 20 sets a baseline. Jan 21 changes one variable. Jan 22 repeats a full match and recovery. Compare reliability before accepting a revision. Target Jan 23 for the digital notebook.'],
 ['Eligibility and ownership','Check Programmer’s role with the organizer before relying on competition code. Confirm fabrication eligibility and shop training. Keep student decisions, testing, attribution and explanations traceable.']
]}

// Evaluate the current board at read time. No ratings, notes or extra logs are saved.
function managementAttention(s,date=today()){
 const buckets=[[],[],[],[],[]],byGroup=groups.map(()=>({open:0,flagged:0}));
 const latest=new Map();
 for(const h of s.history){
  if(!h.task||h.private||!Number.isFinite(Date.parse(h.at)))continue;
  const day=new Date(Date.parse(h.at)+10800000).toISOString().slice(0,10);
  if(day>(latest.get(h.task)||''))latest.set(h.task,day)
 }
 for(const t of s.tasks.filter(t=>t.status!==3).sort((a,b)=>a.due.localeCompare(b.due))){
  const group=byGroup[t.g];group.open++;
  let flagged=false;
  function flag(i,reason){buckets[i].push({id:t.id,reason});flagged=true}
  const started=t.start<=date||t.status!==0;
  if(t.deadline_known!==false&&t.due<date){
   const n=Math.round((Date.parse(date)-Date.parse(t.due))/86400000);
   flag(0,n+(n===1?' day':' days')+' late · '+statuses[t.status])
  }
  if(t.status===2)flag(1,t.block||'Check the handoff');
  const recent=latest.get(t.id);
  if(started&&(t.owner>=0||t.g===3)&&t.start<=add(date,-3)&&(!recent||recent<=add(date,-3))){
   flag(2,recent?'Last recorded update on '+recent:'No update since the planned start on '+t.start)
  }
  if(t.owner<0&&t.g!==3)flag(3,'Choose an owner for this job');
  if(flagged)group.flagged++
 }
 for(const p of s.parts){
  const unknown=p.need==null||p.have==null;
  if(unknown&&p.due<=date||!unknown&&p.need>p.have)buckets[4].push({id:p.id,reason:unknown?'Count needed and available stock':(p.need-p.have)+' short · '+(p.size||'Check size')})
 }
 return {date,buckets,byGroup}
}
