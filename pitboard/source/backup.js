// Loaded only in the owner's dashboard and the standalone offline recovery page.
const offlineCats=new Map();
let offlineNotebookAssets=[];
const pointLabel=p=>p.kind==='safety'?'Before restore':p.kind==='manual'?'Manual':new Date(p.day+'T12:00Z').getUTCDay()===5?'Friday':'Daily';
const pointInfo=p=>p.tasks+' tasks · '+p.files+' files · '+p.cats+' uploaded cats';
function backupPanel(){
 if(!ownerAccess)return '';
 if(local)return panel('Offline recovery',note('Only this window changes. Download your copy before closing it.'),btn('backup','Download copy','Download','tiny'));
 const r=managementData?.recovery,points=r?.points||[],last=points[0];
 const badge=r?.daily?tag('Saved today','s3'):tag(r?.unavailable?'Check connection':'Daily copy pending','g0');
 const actions=btn('notebookExport','Download notebook sources','Download','tiny')+btn('checkpoint','Back up now','Plus','primary')+btn('backup','Download backup','Download','tiny');
 return panel('Backups',
 (notebookServer?'<p><a href="/notebook">Notebook admin</a> manages complete server backups. Board downloads below are for offline review.</p>':'')+
 '<div class="vaultLatest"><div><b>'+(last?'Last saved '+stamp(last.at):'No recovery points loaded')+'</b>'+
 note(last?pointInfo(last):'Create a recovery point to protect the board.')+'</div>'+badge+'</div>'+
 '<div class="actions">'+actions+'</div><div role="status" id="saveProgress"></div>'+
 '<details class="pbd vaultHistory"><summary>Recovery points · '+points.length+'</summary>'+
 note('Daily copies stay for 14 days and Friday copies for 8 weeks. Manual and pre-restore copies are kept separately. Times use Kuwait time.')+
 points.map(p=>'<div class="vaultRow"><div><b>'+stamp(p.at)+' · '+pointLabel(p)+'</b>'+note(pointInfo(p))+'</div><div class="actions">'+
 btn('getPoint:'+p.id,'Download','Download','tiny')+(notebookServer?'':btn('rollBack:'+p.id,'Restore','','tiny'))+'</div></div>').join('')+'</details>'+
 '<details class="pbd"><summary>Keep an offline copy</summary>'+note('Download a backup and this recovery page. Open the page on your computer and choose the JSON backup. Private notes are included. External links stay links.')+btn('recoveryPage','Download recovery page','Download','tiny')+'</details>','','vaultPanel')
}
function progressBackup(text){const el=$('saveProgress');if(el)el.textContent=text;else tip(text)}
function postRecovery(action,data){
 return api('recovery/'+action,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)}).then(r=>r.json())
}
async function runBackup(handler){
 if(!ownerAccess||busy)return;
 busy=true;
 const buttons=document.querySelectorAll('.vaultPanel button, #dialogForm button[type=submit]');
 for(const el of buttons)el.disabled=true;
 try{await handler()}catch(e){progressBackup('Backup action failed. '+e.message);writeError(e.message)}
 finally{busy=false;for(const el of buttons)el.disabled=false}
}
async function makePoint(){
 progressBackup('Saving board and uploads…');
 const p=await postRecovery('create',{rev:state.rev});
 await loadManager();progressBackup('Saved '+stamp(p.at)+' · '+pointInfo(p))
}
async function exportPoint(id){
 progressBackup('Preparing private backup…');
 const snap=local?{board:structuredClone(state),assets:[...assetList(state),...offlineNotebookAssets]}:await (await api('recovery/'+id)).json();
 const at=snap.point?.at||new Date().toISOString(),names={files:'attachments',cats:'catImages',notebook:'notebookObjects'};
 // Make one Blob per file so the whole archive never has to be a single base64 string.
 const chunks=['{"version":3,"savedAt":',JSON.stringify(at),',"board":',JSON.stringify(snap.board)];
 let i=0;
 for(const [kind,name] of Object.entries(names)){
  chunks.push(',"'+name+'":{');let first=true;
  for(const a of snap.assets.filter(x=>x.path.startsWith(kind+'/'))){
   const key=a.path.slice(kind.length+1);progressBackup('Checking file '+(++i)+' of '+snap.assets.length+'…');
   const blob=local?await read(kind==='cats'?'cat:'+key:kind==='notebook'?'notebook:'+key:key):await (await api('recovery/'+id+'/'+a.path)).blob();
   ensure(blob&&(a.size==null||blob.size===a.size),'Incomplete file. Please retry.');
   const data=await new Promise((ok,no)=>{const r=new FileReader();r.onload=()=>ok(r.result);r.onerror=()=>no(r.error);r.readAsDataURL(blob)});
   chunks.push(new Blob([(first?'':',')+JSON.stringify(key)+':',JSON.stringify(data)]));first=false
  }
  chunks.push('}')
 }
 chunks.push(',"notebookAssets":',JSON.stringify(snap.assets.filter(a=>a.path.startsWith('notebook/'))));
 const file=new Blob([...chunks,'}'],{type:'application/json'});
 const u=URL.createObjectURL(file),filename='Pitboard-'+at.replace(/[:.]/g,'-')+'-r'+snap.board.rev+'.json';
 saveAs(u,filename);
 progressBackup('Download requested · '+(file.size/1048576).toFixed(1)+' MB. Keep this file private. ');
 const link=document.createElement('a');
 link.href=u;link.download=filename;link.textContent='Save again';link.className='link';
 $('saveProgress')?.append(link);
 setTimeout(()=>{link.remove();URL.revokeObjectURL(u)},300000)
}
async function backup(){
 return runBackup(async()=>{
  if(local)return exportPoint();
  const last=managementData?.recovery?.points[0];
  const p=last?.rev===state.rev?last:await postRecovery('create',{rev:state.rev});
  if(last!==p)await loadManager();
  await exportPoint(p.id)
 })
}
function confirmPoint(id){
 const p=managementData?.recovery?.points.find(x=>x.id===id);if(!p)return;
 const rev=state.rev;
 openbox('Restore the shared board?',notice('This replaces the board for everyone. A copy of the current board will be saved first.')+
 '<h3>'+stamp(p.at)+' · '+pointLabel(p)+'</h3>'+note(pointInfo(p))+
 field('Type RESTORE to confirm',inp('confirm','','text','required pattern="RESTORE" autocomplete="off"')),'Restore board',d=>runBackup(async()=>{
  ensure(d.confirm==='RESTORE');
  await postRecovery('restore',{rev,id,confirm:d.confirm});
  location.reload()
 }));
 $('dialogForm').querySelector('[type=submit]').classList.add('confirmDelete')
}
async function recoveryAction(a,v){
 if(!ownerAccess||local)return false;
 if(a==='notebookExport')saveAs('/api/notebook/export','Pitboard-notebook-sources.json');
 else if(a==='checkpoint')await runBackup(makePoint);
 else if(a==='rollBack')confirmPoint(v);
 else if(a==='getPoint')await runBackup(()=>exportPoint(v));
 else if(a==='recoveryPage')saveAs('/api/recovery-page','Pitboard-Recovery.html');
 else return false;
 return true
}
async function decodePortable(z){
 const b=z?.board;
 ensure([1,2,3].includes(z?.version)&&Array.isArray(b?.names)&&[9,10].includes(b.names.length)&&
 ['tasks','roles','logs','history','files','milestones','notes'].every(k=>Array.isArray(b[k]))&&b.tasks.every(t=>/^[a-z0-9_-]{1,70}$/i.test(t.id)),'Choose a trusted Pitboard backup.');
 const files=[],missing=[];
 for(const a of [...assetList(b),...(z.notebookAssets||[])]){
  const kind=a.path.split('/')[0],id=a.path.slice(kind.length+1);
  ensure(kind==='notebook'?notebookPath(a.path):/^[a-f0-9]{24}$/i.test(id),'Invalid file identifier.');
  const url=kind==='cats'?z.catImages?.[id]:kind==='notebook'?z.notebookObjects?.[id]:z.attachments?.[id];
  if(!url&&kind==='cats'&&z.version===1){missing.push(id);continue}
  ensure(typeof url==='string'&&/^data:[^,]*;base64,/.test(url),'A backup attachment is missing.');
  const blob=await (await fetch(url)).blob();
  ensure(a.mime?blob.type===a.mime&&blob.size>0:blob.size===a.size,'A backup attachment is incomplete.');
  if(a.sha256)ensure(await notebookHash(new Uint8Array(await blob.arrayBuffer()))===a.sha256,'Notebook object hash changed.');
  files.push([kind==='cats'?'cat:'+id:kind==='notebook'?'notebook:'+id:id,blob])
 }
 if(missing.length)for(const id of missing)changeCats(b,'catDelete',{id});
 if(b.names.length===9&&b.workshopVersion>=3){b.names.push('Programmer');b.roles[9]='Primary programmer · support'}
 return {board:updateRoster(b),files,missing,notebookAssets:z.notebookAssets||[]}
}
function openOffline(){
 ownerAccess=true;
 app.innerHTML='<main class="offlineStart"><div class="card"><h1>Pitboard recovery</h1>'+note('Open your private Pitboard JSON backup. This creates a temporary copy in this window and leaves the live board untouched.')+
 '<label>Choose a trusted backup<input id="openArchive" type="file" accept=".json,application/json"></label><p role="status" id="readStatus"></p></div></main>';
 $('openArchive').onchange=async e=>{
  const f=e.target.files[0];if(!f)return;
  try{
   $('readStatus').textContent='Checking backup…';
   const {board,files,missing,notebookAssets}=await decodePortable(JSON.parse(await f.text()));
   await persist(board,files);offlineNotebookAssets=notebookAssets;state=board;chosen=true;me=0;page=0;
   for(const [key,blob] of files)if(key.startsWith('cat:'))offlineCats.set(key.slice(4),URL.createObjectURL(blob));
   managementData={...management,attention:managementAttention(state)};
   render();startClock();
   tip(missing.length?'Older backup opened without '+missing.length+' missing cat images.':'Backup opened · '+board.names.length+' profiles · '+files.length+' files')
  }catch(err){$('readStatus').textContent='Cannot open backup. '+err.message}
 }
}
