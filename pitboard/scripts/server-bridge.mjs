// Private stdio bridge. Python supplies authenticated roles and owns every storage transaction.
import {readFileSync} from 'node:fs';
import {createInterface} from 'node:readline';
import worker, {serverSeed,importNotebook} from '../worker/index.js';

// Runtime-only settings. Only the three shared HTTPS links belong in the browser bundle.
const config=process.env.NOTEBOOK_PITBOARD_SETTINGS;
const settings=config?JSON.parse(readFileSync(config,'utf8')):{};
const links={};
for(const key of ['folder','base','discord']){
 const value=settings.links?.[key];
 if(!value)continue;
 const url=new URL(value);
 if(url.protocol!=='https:'||url.username||url.password)throw Error('Invalid Pitboard shortcut.');
 links[key]=url.href;
}
const input=createInterface({input:process.stdin,crlfDelay:Infinity});
const waiting=new Map();
let counter=0, active=false;
const send=message=>process.stdout.write(JSON.stringify(message)+'\n');
function rpc(op, args={}) {
 const id=++counter;
 return new Promise((resolve,reject)=>{waiting.set(id,{resolve,reject});send({type:'storage',id,op,...args});});
}
const bucket={
 async get(key){
  const result=await rpc('get',{key});
  if(!result)return null;
  const body=Buffer.from(result.body,'base64');
  return {...result,body,json:async()=>JSON.parse(body.toString('utf8'))};
 },
 head:key=>rpc('head',{key}),
 list:options=>rpc('list',options),
 delete:key=>rpc('delete',{key}),
 async put(key,body,options={}){
  const bytes=await new Response(body).arrayBuffer();
  return rpc('put',{key,body:Buffer.from(bytes).toString('base64'),options});
 }
};
async function handle(message) {
 if(message.type==='seed')return send({type:'result',seed:serverSeed()});
 if(message.type==='import'){
  await importNotebook(bucket,message.board);
  return send({type:'result'});
 }
 if(message.type!=='fetch')throw Error('Unknown bridge operation.');
 const owner=message.role==='admin';
 const headers={'oai-authenticated-user-id':'notebook-session'};
 if(owner)headers['oai-authenticated-user-email']='owner@notebook.internal';
 if(message.contentType)headers['content-type']=message.contentType;
 if(message.method!=='GET')headers.origin='http://notebook.internal';
 const request=new Request(new URL(message.path,'http://notebook.internal'),{
  method:message.method,headers,body:message.body?Buffer.from(message.body,'base64'):undefined
 });
 const response=await worker.fetch(request,{
  BUCKET:bucket,PITBOARD_OWNER_EMAIL:'owner@notebook.internal'
 });
 let bytes=Buffer.from(await response.arrayBuffer());
 const path=new URL(request.url).pathname;
 if(path==='/') {
  if(message.devices) {
   bytes=Buffer.from(bytes.toString('utf8')
    .replace('links.append(logout);',()=>deviceNavigation.toString()+';deviceNavigation(links,archive,logout);links.append(logout);')
    .replace("method:'PUT',body:f,headers:{","method:'PUT',body:f,headers:{'X-Pitboard-Profile':String(actor),")
    .replace('The signed-in team can see entries and uploads.', 'Your name is self-declared. Teammates can see entries and uploads.')
    .replace('Teammates sign in with the team account and choose their name.', 'New browsers need a private device link from Admin first.')
    .replace('if(online&&seat===null&&!chosen&&page!==8&&page!==12)choose();',''));
  }
  const shared=JSON.stringify(links).replaceAll('<','\\u003c');
  bytes=Buffer.from(bytes.toString('utf8')
   .replace('const notebookServer=false','const notebookServer=true')
   .replace('const teamLinks={};',()=>'const teamLinks='+shared+';'));
 }
 if(owner&&path==='/api/management'&&response.ok&&settings.management){
  const data=JSON.parse(bytes.toString('utf8'));
  for(const key of ['availability','handoff','guide']){
   if(Array.isArray(settings.management[key]))data[key]=settings.management[key];
  }
  bytes=Buffer.from(JSON.stringify(data));
 }
 send({type:'result',status:response.status,headers:Object.fromEntries(response.headers),body:bytes.toString('base64')});
}
input.on('line',line=>{
 try{
  const message=JSON.parse(line);
  if(message.type==='storage-result') {
   const promise=waiting.get(message.id);if(!promise)throw Error('Unexpected storage result.');
   waiting.delete(message.id);
   if(message.error)promise.reject(Error(message.error));else promise.resolve(message.result);
   return;
  }
  if(active)throw Error('Concurrent bridge request.');
  active=true;
  handle(message).catch(()=>send({type:'error',error:'Pitboard operation failed.'})).finally(()=>{active=false;});
 }catch{send({type:'error',error:'Invalid bridge message.'});}
});

// Rendered inside the hosted page's existing nonced script.
function deviceNavigation(links, archive, logout) {
 if (!ownerAccess) {
  archive.href='/admin';
  archive.textContent='Admin sign-in';
  logout.textContent='Forget device';
  logout.addEventListener('click',event=>{
   if(!confirm('Forget this browser? You will need a new device link.')) {
    event.stopImmediatePropagation();
   } else setLocal('me','');
  },true);
  return;
 }
 const invite=document.createElement('button');
 invite.type='button';
 invite.className='tiny';
 invite.textContent='Student devices';
 invite.onclick=()=>{
  openbox('Student devices',
   '<p>Send one link privately to each new browser. It works once for 15 minutes. Anyone who opens it first can view team files and contribute for 180 days.</p>'+
   '<button type="button" id="new-device">Create device link</button>'+
   '<p id="device-result" role="status"></p><input hidden readonly id="device-link" aria-label="Private device link">'+
   '<button type="button" hidden id="copy-device">Copy link</button>'+
   '<p><button type="button" id="reset-devices">Revoke all student devices and links</button></p>');
  const result=$('device-result'),field=$('device-link'),copy=$('copy-device');
  async function send(action) {
   field.hidden=copy.hidden=true;
   field.value='';
   try {
    const response=await api('devices/'+action,{method:'POST',headers:{'Content-Type':'application/json'},body:'{}'});
    if(action==='invite') {
     field.value=location.origin+'/join#'+(await response.json()).token;
     field.hidden=copy.hidden=false;
     field.select();
     result.textContent='Private link ready.';
    } else result.textContent='All student devices and unused links revoked.';
   } catch(error) {result.textContent=error.message}
  }
  $('new-device').onclick=()=>send('invite');
  $('reset-devices').onclick=()=>{
   if(confirm('Disconnect all student devices and expire every unused link?'))send('revoke');
  };
  copy.onclick=async()=>{
   try {await navigator.clipboard.writeText(field.value);result.textContent='Copied.'}
   catch {field.select();result.textContent='Copy the highlighted link.'}
  };
 };
 links.append(invite);
}
