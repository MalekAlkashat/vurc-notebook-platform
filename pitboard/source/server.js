const response=(data,status=200,type='application/json')=>new Response(status===204?null:type==='application/json'?JSON.stringify(data):data,{status,headers:{'content-type':type,'cache-control':'no-store','x-robots-tag':'noindex, nofollow, noarchive','x-content-type-options':'nosniff','referrer-policy':'no-referrer','content-security-policy':"default-src 'self'; style-src 'self' 'unsafe-inline'; script-src 'self' 'unsafe-inline'; img-src 'self' data: blob: https:; frame-ancestors 'self'; base-uri 'none'; object-src 'none'; form-action 'self'"}}),error=(m,c=400)=>response(m,c,'text/plain');
function visibleBoard(board,owner){
 if(owner)return board;
 return {...board,notes:[],history:board.history.filter(entry=>!entry.private&&!entry.label.startsWith('Added feedback for '))};
}
async function routeBoard(req,store,seat,owner,project){
try{const url=new URL(req.url),path=url.pathname,method=req.method;
if(path==='/api/recovery-page'&&method==='GET'){
 if(!owner)return error('Owner sign-in required.',403);
 const page=offlinePage();
 const res=response(page,200,'text/html;charset=utf-8');
 res.headers.set('Content-Disposition','attachment; filename="Pitboard-Recovery.html"');
 return res
}
if(path==='/'&&method==='GET')return response(owner?html.replace('init();\n</script>',()=>ownerTools+'init();\n</script>'):html,200,'text/html;charset=utf-8');
if(seat!==null&&(!Number.isInteger(seat)||seat<0||seat>9))return error('Open your individual link from the team host.',401);
if(method!=='GET'&&req.headers.get('origin')&&new URL(req.headers.get('origin')).host!==url.host)return error('Use the team page to save changes.',403);
if(path.startsWith('/api/notebook/'))return await notebookRoute(req,store,owner,path);
if(path==='/backup-check'||path.startsWith('/api/recovery'))return await recoveryRoute(req,store,owner,path);
if(path==='/api/management'&&method==='GET')return owner?response({...management,recovery:await pointSummary(store.bucket).catch(()=>({points:[],daily:false,unavailable:true})),project:project||'',attention:managementAttention((await store.read()).board)}):error('Owner sign-in required.',403);
if(path==='/api/board'){
const {board,etag}=await store.read();
if(method==='GET')return url.searchParams.get('rev')===String(board.rev)&&url.searchParams.get('owner')===String(Number(owner))?response(null,204):response({board:visibleBoard(board,owner),seat,owner});
if(method==='POST'){
if(!req.headers.get('content-type')?.startsWith('application/json'))return error('Use the board form.',415);
let str=await req.text();ensure(str.length<90000);let action=JSON.parse(str);
if(!action||typeof action!=='object'||!action.p||typeof action.p!=='object'||Array.isArray(action.p))return error('Check the entry fields.',400);
if(!owner){
 const permitted=['sharedDuty','portrait','resource','log','file','status','shift','task','assign','cad','claimDuty','batch','part','rate','run','step','stepDone','correctLog'];
 if(!permitted.includes(action.type)||(action.type==='task'&&board.tasks.some(t=>t.id===action.p.id)))return error('Only the board owner can make this change.',403);
}
if(['log','file'].includes(action.type)&&(!Array.isArray(action.p.files)||action.p.files.length>6))return error('Check the attached files.',400);
if(await notebookReplay(store.bucket,board,action))return response(visibleBoard(board,owner));
if(action.rev!==board.rev)return error('A newer revision is available.',409);
if(['log','file'].includes(action.type))for(let f of action.p.files){ensure(/^[a-f0-9]{24}$/.test(f.id));ensure((await store.size(f.id))===f.size,'Please attach the file again.')}
if(action.type==='catAdd'&&!action.p.url){
 ensure(/^[a-f0-9]{24}$/.test(action.p.id));
 const obj=await store.catHead(action.p.id);
 ensure(obj&&obj.httpMetadata?.contentType===action.p.mime,'Upload a valid cat image first.')
}
const deletedFile=action.type==='catDelete'&&board.cats?.uploads.find(x=>x.id===action.p.id&&!x.url);
// Back up the pre-edit state even if the scheduled run was missed.
const original=structuredClone(board);
let next=apply(structuredClone(board),action,seat,owner);
await notebookCommit(store,original,next,{...action,ownerVerified:owner},str);
await snapshot(store.bucket,original,'daily').catch(()=>console.warn('Daily recovery point is pending.'));
if(deletedFile)await copyAsset(store.bucket,{path:'cats/'+deletedFile.id,mime:deletedFile.mime});
if(!await store.save(next,etag))return error('A newer revision is available.',409);
if(deletedFile)await store.removeCat(deletedFile.id);
return response(visibleBoard(next,owner))
}}
const catPath=path.match(/^\/api\/cats\/([a-f0-9]{24})$/);
if(catPath){
 const id=catPath[1];
 if(method==='PUT'){
  if(!owner)return error('Owner sign-in required.',403);
  if(Number(req.headers.get('content-length'))>8000000)return error('Maximum size is 8 MB.',413);
  const bytes=await req.arrayBuffer(),b=new Uint8Array(bytes),sig=String.fromCharCode(...b.slice(0,12));
  ensure(b.length>12&&b.length<=8000000,'Choose an image up to 8 MB.');
  const mime=sig.startsWith('\x89PNG\r\n\x1a\n')?'image/png':sig.startsWith('\xff\xd8\xff')?'image/jpeg':/^GIF8[79]a/.test(sig)?'image/gif':sig.startsWith('RIFF')&&sig.endsWith('WEBP')?'image/webp':'';
  ensure(mime&&mime===req.headers.get('content-type'),'Choose a PNG, GIF, WebP or JPEG image.');
  if(!await store.uploadCat(id,bytes,mime))return error('Image already exists.',409);
  return response({ok:true})
 }
 if(method==='GET'){
  const {board}=await store.read(),cat=board.cats?.uploads.find(x=>x.id===id);
  if(!cat||cat.url)return error('Missing image.',404);
  const obj=await store.getCat(id);
  return obj?response(obj.body,200,cat.mime):error('Missing image.',404)
 }
}
let match=path.match(/^\/api\/file\/([a-f0-9]{24})$/);
if(match){let k=match[1];
if(method==='PUT'){if(!req.headers.get('content-type')?.startsWith('application/octet-stream'))return error('Use the file uploader.',415);let n=Number(req.headers.get('content-length'));if(n>25000000)return error('Maximum file size is 25 MB.',413);let bytes=await req.arrayBuffer();ensure(bytes.byteLength<=25000000&&bytes.byteLength>0);if(!await store.upload(k,bytes))return error('File identifier is already in use.',409);return response({ok:true})}
if(method==='GET'){let {board}=await store.read();if(!board.files.some(f=>f.id===k))return error('File is not linked.',404);let data=await store.get(k);return data?response(data,200,'application/octet-stream'):error('Missing file.',404)}}
return error('Not found.',404)
}catch(e){return error(e.code?'Could not save or load the record. Check host storage.':e.message||'Invalid request.')}}
function r2(bucket){return {bucket,
async read(){const obj=await bucket.get('board.json');return obj?{board:updateRoster(await obj.json()),etag:obj.etag}:{board:initial(),etag:null}},
async save(s,etag){return !!await bucket.put('board.json',JSON.stringify(s),{onlyIf:etag?{etagMatches:etag}:{etagDoesNotMatch:'*'}})},
async catHead(id){return bucket.head('cats/'+id)},
async uploadCat(id,bytes,mime){if(await bucket.head(vault+'cats/'+id))return null;return bucket.put('cats/'+id,bytes,{onlyIf:{etagDoesNotMatch:'*'},httpMetadata:{contentType:mime}})},
async getCat(id){return bucket.get('cats/'+id)},
async removeCat(id){await bucket.delete('cats/'+id)},
async upload(id,data){
 const old=await bucket.get('files/'+id);
 if(old)return await notebookHash(await objectBytes(old))===await notebookHash(data);
 return !!await bucket.put('files/'+id,data,{onlyIf:{etagDoesNotMatch:'*'}})
},
async get(id){return (await bucket.get('files/'+id))?.body},
async size(id){return (await bucket.head('files/'+id))?.size}
}}
export default {async fetch(req,env){
 const email=req.headers.get('oai-authenticated-user-email')?.trim().toLowerCase();
 const owner=Boolean(env.PITBOARD_OWNER_EMAIL&&req.headers.get('oai-authenticated-user-id')&&email&&email===env.PITBOARD_OWNER_EMAIL.trim().toLowerCase());
 return routeBoard(req,r2(env.BUCKET),null,owner,env.PITBOARD_FUSION_PROJECT)
}};
