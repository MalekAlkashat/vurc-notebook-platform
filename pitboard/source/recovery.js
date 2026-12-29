// The backup namespace is never exposed by the shared board or its file routes.
const vault='recovery/v2/',catalog=vault+'index.json';
const savedKey=id=>vault+'points/'+id+'.json';
const keepPoint=(p,day)=>p.kind!=='daily'||p.day>=add(day,new Date(p.day+'T12:00Z').getUTCDay()===5?-55:-13);
async function pointList(bucket){
 const obj=await bucket.get(catalog);
 return {etag:obj?.etag,points:obj?(await obj.json()).points:[]}
}
const pointSummary=async bucket=>{
 const {points}=await pointList(bucket);
 return {points,daily:points.some(p=>p.day===today()&&p.kind==='daily')}
};
function assetList(board){
 const files=board.files.map(f=>({path:'files/'+f.id,size:f.size}));
 const cats=(board.cats?.uploads||[]).filter(c=>!c.url).map(c=>({path:'cats/'+c.id,mime:c.mime}));
 return [...files,...cats]
}
// An upload ID is immutable. Store the bytes only once, separately from the live objects.
async function copyAsset(bucket,a,restore=false){
 ensure(/^(files|cats)\/[a-f0-9]{24}$/.test(a.path)||notebookPath(a.path));
 const from=(restore?vault:'')+a.path,to=(restore?'':vault)+a.path;
 const matches=o=>o&&(!a.mime||o.httpMetadata?.contentType===a.mime)&&(a.size===undefined||o.size===a.size);
 let dest=await bucket.head(to);
 if(!dest){
  const src=await bucket.get(from);
  ensure(matches(src),'A file is missing or incomplete. No board data was replaced.');
  const size=src.size;
  await bucket.put(to,src.body,{onlyIf:{etagDoesNotMatch:'*'},...(a.mime?{httpMetadata:{contentType:a.mime}}:{})});
  dest=await bucket.head(to);
  ensure(dest&&dest.size===size,'Could not verify a file copy.')
 }
 ensure(matches(dest),'Stored file size or type does not match.');
 if(a.sha256)ensure(await notebookHash(await objectBytes(await bucket.get(to)))===a.sha256,'Notebook backup hash changed.');
 return {...a,size:dest.size}
}
async function preserveFiles(bucket,items,restore){
 const checked=[];
 for(let i=0;i<items.length;i+=4)checked.push(...await Promise.all(items.slice(i,i+4).map(a=>copyAsset(bucket,a,restore))));
 return checked
}
async function snapshot(bucket,board,kind){
 const day=today(),due=points=>points.find(p=>p.kind==='daily'&&p.day===day);
 let index=await pointList(bucket);
 if(kind==='daily'&&due(index.points))return due(index.points);
 const assets=await preserveFiles(bucket,[...assetList(board),...await notebookObjects(bucket,board)],false);
 const id=crypto.randomUUID(),point={id,day,kind,at:new Date(Date.now()).toISOString(),rev:board.rev,tasks:board.tasks.length,files:board.files.length,cats:assetList(board).filter(a=>a.path.startsWith('cats/')).length};
 const key=savedKey(id);
 ensure(await bucket.put(key,JSON.stringify({point,board,assets}),{onlyIf:{etagDoesNotMatch:'*'}}));
 for(let attempt=0;attempt<4;attempt++){
  const existing=kind==='daily'&&due(index.points);
  if(existing){await bucket.delete(key);return existing}
  const expired=index.points.filter(p=>!keepPoint(p,day));
  const points=[point,...index.points.filter(p=>keepPoint(p,day))];
  if(await bucket.put(catalog,JSON.stringify({points}),{onlyIf:index.etag?{etagMatches:index.etag}:{etagDoesNotMatch:'*'}})){
   for(const p of expired)await bucket.delete(savedKey(p.id)).catch(()=>{});
   return point
  }
  index=await pointList(bucket)
 }
 await bucket.delete(key);
 throw Error('Backup list changed. Try again.')
}
async function savedPoint(bucket,id){
 ensure(typeof id==='string'&&/^[a-f0-9-]{36}$/.test(id)&&(await pointList(bucket)).points.some(p=>p.id===id),'Recovery point unavailable.');
 const obj=await bucket.get(savedKey(id));ensure(obj,'Recovery point missing.');
 const snap=await obj.json();
 ensure(snap.point.id===id&&snap.board.rev===snap.point.rev&&assetList(snap.board).every(a=>snap.assets.some(saved=>saved.path===a.path)),'Invalid recovery point.');
 return snap
}
async function recoveryRoute(req,store,owner,path){
 const bucket=store.bucket;
 // This idempotent daily check accepts no parameters, board content or destinations.
 // A scheduled request and the first board change of the day can safely race.
 if(path==='/backup-check'&&req.method==='GET'){
  try{
   const p=await snapshot(bucket,(await store.read()).board,'daily');
   const saved=await savedPoint(bucket,p.id);
   ensure(saved.point.day===today());
   return response('Pitboard daily backup verified '+p.day,200,'text/plain')
  }catch{return error('Daily backup could not be verified.',503)}
 }
 if(!owner)return error('Owner sign-in required.',403);
 if(req.method==='GET'){
  if(path==='/api/recovery')return response(await pointSummary(bucket));
  const match=path.match(/^\/api\/recovery\/([a-f0-9-]{36})(?:\/((?:cats|files)\/[a-f0-9]{24}|notebook\/.+))?$/);
  if(!match)return error('Not found.',404);
  const snap=await savedPoint(bucket,match[1]);
  if(!match[2])return response(snap);
  const asset=snap.assets.find(a=>a.path===match[2]);ensure(asset);
  const obj=await bucket.get(vault+asset.path);
  ensure(obj&&obj.size===asset.size,'Incomplete backup file.');
  return response(obj.body,200,asset.mime||'application/octet-stream')
 }
 if(req.method!=='POST'||!req.headers.get('content-type')?.startsWith('application/json'))return error('Use the backup form.',415);
 const body=await req.text();ensure(body.length<500);
 const {id,rev,confirm}=JSON.parse(body),{board,etag}=await store.read();
 if(rev!==board.rev)return error('The board changed. Refresh and try again.',409);
 if(path==='/api/recovery/create')return response(await snapshot(bucket,board,'manual'));
 if(path!=='/api/recovery/restore'||confirm!=='RESTORE')return error('Confirm restore first.');
 const source=await savedPoint(bucket,id);
 await snapshot(bucket,board,'safety');
 await preserveFiles(bucket,source.assets,true);
 const next=updateRoster(source.board);
 next.rev=board.rev+1;
 await notebookCommit(store,board,next,{actor:null,ownerVerified:true,type:'restore',p:{id,rev}},body,'restore');
 if(!await store.save(next,etag))return error('The board changed during recovery. Refresh and try again.',409);
 return response({rev:next.rev})
}
