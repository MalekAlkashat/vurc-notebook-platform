const stageNames=['Check stock','Requested','Ordered','Received'];
const shortage=p=>p.need!==null&&p.have!==null&&p.need>p.have;
const partFlag=p=>p.need===null||p.have===null?tag('Count needed','s0'):shortage(p)?tag((p.need-p.have)+' short','late'):tag('In stock','s3');
const withinParts=(p)=>partGroup<0||p.g===partGroup;
const viewTabs=(a,v,act)=>'<div class="tabs">'+a.map((t,i)=>btn(act+':'+i,t,'',v===i?'on':'')).join('')+'</div>';
function partsBoard(allOwners=false){
 const list=state.parts.filter(p=>withinParts(p)&&(allOwners||p.owner===me));
 const unknown=list.filter(p=>p.need===null||p.have===null),missing=list.filter(shortage);
 const filtered=partMode==='all'?list:partMode==='short'?missing:unknown;
 const demand=new Map();
 for(let step of state.steps.filter(s=>s.published&&(partGroup<0||s.g===partGroup))){
  for(let p of step.parts){let id=JSON.stringify([step.g,p.name,p.size]),prev=demand.get(id);demand.set(id,{...p,g:step.g,qty:(prev?.qty||0)+p.qty})}
 }
 const needs=[...demand.values()];
 return '<div class="toolbar">'+sel('Robot',opt(-1,'All groups',partGroup)+options(groups.slice(0,3),partGroup),'data-filter="partgroup"')+
 viewTabs(['All '+list.length,'Verify '+unknown.length,'Short '+missing.length],['all','unknown','short'].indexOf(partMode),'partmode')+'</div>'+
 notice('The starting list names things to count. An unknown quantity stays blank. A shortage appears only after both quantities are confirmed.')+
 (allOwners&&needs.length?panel('Parts in published steps',note('Quantities below are totals across all published steps for this filter. Compare with your full CAD parts list.')+needs.map((p,i)=>'<div class="pool"><div class="growtext"><b>'+esc(p.name)+'</b><small>'+groups[p.g]+' · '+esc(p.size)+'</small></div>'+tag('× '+p.qty)+btn('frombom:'+i,'Check stock','ClipboardCheck','tiny')+'</div>').join('')):'')+
 (filtered.length?'<div class="partgrid">'+filtered.map(p=>'<button class="card stock" data-do="editpart:'+p.id+'"><div class="between">'+tag(groups[p.g],'g'+p.g)+partFlag(p)+'</div><h3>'+esc(p.name)+'</h3><small>'+esc(p.size||'Size pending CAD')+'</small><div class="counts"><span>Required <b>'+(p.need??'—')+'</b></span><span>On hand <b>'+(p.have??'—')+'</b></span></div><div class="between"><span>'+aicon(p.owner)+' '+N(p.owner)+'</span><small>'+stageNames[p.stage]+' · '+fmt(p.due)+'</small></div>'+(p.note?note(esc(p.note)):'')+'</button>').join('')+'</div>':empty('No parts in this view','Check uncounted items before declaring the robot ready.'))+setDemand(needs)
}
let demandItems=[];
function setDemand(a){demandItems=a;return ''}
function partDialog(id,preset){
 const p=state.parts.find(x=>x.id===id)||{id:uid(),name:preset?.name||'',size:preset?.size||'',need:preset?.qty??'',have:'',task:'',g:preset?.g??(partGroup<0?0:partGroup),stage:0,owner:me,due:add(today(),1),note:''};
 const countOnly=!!id&&!isCore()&&p.owner!==me;
 const group=field('Robot',sel('g',options(groups.slice(0,3),p.g)));
 openbox(id?'Update stock':'Add part',countOnly?note(esc(p.name)+' · '+esc(p.size||'Confirm size')+' · Required '+(p.need??'unknown')):
  field('Part name',inp('name',p.name,'text','required maxlength="160"'))+field('Size or part number',inp('size',p.size,'text','maxlength="120" placeholder="Use a checked drawing"'))+
  twos(group,field('Responsible person',sel('owner',isCore()?options(state.names,p.owner):opt(me,state.names[me],me))))+field('Task',sel('task',taskOptions(-1,p.task)))+
  twos(field('Required',inp('need',p.need??'','number','min="0" placeholder="Unknown"')),field('Check by',inp('due',p.due,'date','required')))+field('Supply status',sel('stage',options(stageNames,p.stage))),'Save count',async d=>{
    const v={...p,...d};await commit('part',{...v,need:v.need===''||v.need===null?null:+v.need,have:v.have===''?null:+v.have,g:+v.g,owner:+v.owner,stage:+v.stage})
  });
 $('err').insertAdjacentHTML('beforebegin',field('On hand',inp('have',p.have??'','number','min="0" placeholder="Unknown"'))+field('Storage location or next action',ta('note',p.note,'Tray, order status or who will verify','maxlength="500"'))+(p.task?btn('task:'+p.task,'Open related task','ListChecks','tiny'):''))
}
const stepsFor=()=>state.steps.filter(x=>x.g===bookGroup&&(x.published||ownerAccess||x.actor===me&&chosen)).sort((a,b)=>a.order-b.order);
function buildBook(){
 const all=stepsFor();bookPage=Math.max(0,Math.min(all.length,bookPage));const s=all[bookPage-1];const published=all.filter(x=>x.published);
 const top='<div class="toolbar">'+viewTabs(['Small robot','Big robot'],bookGroup,'bookchoose')+tag(published.filter(x=>x.done).length+' of '+published.length+' steps checked','s3')+btn('upload','Add a build image','Camera','tiny')+'</div>'+
 (bookGroup===0?'<div class="toolbar">'+out(teamLinks.base,'Open base in Fusion','Box')+out(teamLinks.folder,'Robot modules','Folder')+(ownerAccess?btn('renameSmall','Rename robot','Pencil','tiny'):'')+'</div>':'');
 const foot='<div class="booknav">'+btn('flip:-1','Previous','','',bookPage===0?'disabled':'')+sel('Page',opt(0,'Cover',bookPage)+all.map((x,i)=>opt(i+1,'Step '+x.order+' · '+x.title,bookPage)).join(''),'data-filter="bookpage"')+btn('flip:1','Next page','','primary',bookPage===all.length?'disabled':'')+'</div>';
 const cover='<div class="manual"><section class="cover"><div class="eyebrow">PITBOARD &nbsp; / &nbsp; VEX U</div><h2>'+(bookGroup===0?esc(smallName()):groups[bookGroup])+'</h2><p>'+(bookGroup===0?'Small robot · ':'')+'Assembly manual</p>'+cat('coverCat')+'<small>'+published.length+' verified pages</small></section>'+
 '<section class="sheet"><h2>'+(all.length?'Contents':bookGroup===0?'Check the base revision':'Waiting for team CAD')+'</h2>'+(all.length?all.map((x,i)=>'<button class="toc" data-do="openpage:'+(i+1)+'"><b>'+x.order+'</b><span>'+esc(x.title)+'<small>'+esc(x.revision)+'</small></span>'+tag(!x.published?'Draft':x.done?'Checked':'Ready',x.done?'s3':'')+'</button>').join(''):
 note(bookGroup===0?'Open the linked base in Fusion. Confirm the saved version and which lift, claw and tracking modules it uses before counting parts.':'This book will show the real parts, dimensions and assembly order once a checked design is available.')+
 numbered([['Share the assembly','In Fusion, export the full design as STEP and the Fusion archive. Keep references together in an F3Z when the design uses linked files.'],['Add a view for each step','Use a labeled or exploded view from the same revision. Add an image in Links or take a photo.'],['Check before publishing','A student checks the sequence, sizes, quantities and fit against the design. The owner publishes the reviewed page.']]))+
 '<div class="actions">'+btn('fusion','Fusion help','CircleHelp','tiny')+(isCore()?btn('addstep','Add step','Plus','tiny'):'')+'</div></section></div>';
 if(!s)return top+cover+(all.length?foot:'')+manualFooter();
 const link=s.cad||task(s.task)?.cad;
 return top+'<div class="manual"><section class="drawing"><div class="between">'+tag('Step '+s.order,'g0')+tag(s.published?'Checked revision':'Draft · do not build',s.published?'s3':'s2')+'</div>'+(s.image?'<button class="diagram" data-do="photo:'+s.image+'"><img data-photo="'+s.image+'" alt="'+esc(s.title)+' assembly view"></button>':empty('No build image','Add a photo or exported CAD view.'))+'<div class="between"><small>'+esc(s.revision)+'</small>'+(link?out(link,'Open CAD','Box'):'')+'</div></section>'+
 '<section class="sheet"><h2>'+esc(s.title)+'</h2><h3>Parts for this step</h3><div class="stepParts">'+s.parts.map(p=>'<div><b>'+esc(p.name)+'</b><span>'+esc(p.size)+'</span><strong>× '+p.qty+'</strong></div>').join('')+'</div><p class="pre">'+esc(s.instruction)+'</p>'+notice('<b>Check the fit</b><br>'+esc(s.check))+'<div class="actions">'+
 (s.task?btn('task:'+s.task,'Open task','ListChecks','tiny'):'')+(s.published&&isCore()?btn('checkstep:'+s.id,s.done?'Reopen check':'Mark checked','Check','primary'):'')+
 (ownerAccess||!s.published&&s.actor===me?btn('editstep:'+s.id,'Edit step','Pencil','tiny'):'')+'</div>'+(s.done?note('Checked by '+N(s.done.actor)+' · '+stamp(s.done.at)):'')+'</section></div>'+foot+manualFooter()
}
const manualFooter=()=>note('Use only student-verified steps and the matching revision. Credit outside guidance. Inventory totals use published steps only.')+btn('nav:10','My parts on Task board','Package','link');
function stepDialog(id){
 const x=state.steps.find(s=>s.id===id)||{id:uid(),title:'',g:bookGroup,task:'',revision:'',instruction:'',check:'',image:'',cad:'',order:Math.max(0,...state.steps.filter(s=>s.g===bookGroup).map(s=>s.order))+1,parts:[]};
 const photos=state.files.filter(f=>f.image).slice().reverse();
 openbox(id?'Edit assembly step':'Add assembly step',
  twos(field('Robot',sel('g',options(groups.slice(0,2),x.g))),field('Step number',inp('order',x.order,'number','min="1" required')))+
  field('Step title',inp('title',x.title,'text','required maxlength="160"'))+field('Related task',sel('task',taskOptions(-1,x.task)))+
  twos(field('Checked revision',inp('revision',x.revision,'text','required maxlength="90"')),field('CAD link or use task CAD',inp('cad',x.cad,'url','placeholder="https://…"')))+
  field('Build view from Links',sel('image',opt('','Upload an image in Links first',x.image)+photos.map(f=>opt(f.id,f.name+' · '+f.date,x.image)).join('')))+
  field('Parts · one row per item',ta('parts',x.parts.map(p=>[p.name,p.size,p.qty].join(' | ')).join('\n'),'Part name | size or part number | quantity','required'))+
  field('Assembly instructions',ta('instruction',x.instruction,'Orientation, mounting holes and assembly order','required maxlength="1800"'))+
  field('Fit check',ta('check',x.check,'What must move or align before continuing?','required maxlength="650"'))+
  (ownerAccess?'<label class="checkline">'+inp('published','yes','checkbox',x.published?'checked':'')+'Students verified the image, quantities and revision. Publish this step.</label>':notice('The owner reviews drafts before publishing.'))+note('Edits reset the assembly check for this step. Drafts are working material visible in board data.'),
  ownerAccess?'Save step':'Save draft',async d=>{
   const parts=d.parts.trim().split('\n').filter(v=>v.trim()).map(row=>{const c=row.split('|').map(v=>v.trim());ensure(c.length===3&&c.every(Boolean)&&Number.isInteger(+c[2])&&+c[2]>0,'Use part name | size | quantity on each line.');return {name:c[0],size:c[1],qty:+c[2]}});
   if(await commit('step',{...d,id:x.id,g:+d.g,order:+d.order,parts,published:d.published==='yes'})){bookGroup=+d.g;bookPage=stepsFor().findIndex(s=>s.id===x.id)+1;render()}
  })
}
function fusionHelp(){
 openbox('Share a Fusion design',numbered([['For a task link','Right-click the top assembly in the Fusion Data Panel. Choose Share Link and copy the URL. Paste it into Link CAD inside the related task. Check access from another device.'],['For a build manual','Choose File, then Export. Save a STEP file of the assembly and a native Fusion archive (.f3d or .f3z). Attach them in your private chat. Add a parts list, labeled views and the units used for cut lengths.'],['Keep the design private','Anyone with the board link can read task links and attachments. Keep private source files in the team’s restricted storage.']])+out('https://help.autodesk.com/view/fusion360/ENU/?caas=caas%2Fsfdcarticles%2Fsfdcarticles%2FHow-to-share-a-Fusion-360-design.html','Autodesk sharing guide'))
}
