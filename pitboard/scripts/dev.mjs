import {createServer} from 'node:http';
import {mkdir, readFile, writeFile, rename, unlink, readdir} from 'node:fs/promises';
import {resolve, dirname, relative, join} from 'node:path';
import worker from '../worker/index.js';

const option = name => {
 const index=process.argv.indexOf(name);
 return index<0 ? null : process.argv[index+1];
};
const directory=option('--data-dir') ? resolve(option('--data-dir')) : null;
const host=option('--host') || '127.0.0.1';
if(!['127.0.0.1','localhost'].includes(host))throw Error('Local preview must bind to loopback.');
const memory=new Map();
const owner=process.argv.includes('--owner');
const ownerEmail='local-owner@example.test';
let sequence=Promise.resolve();
const pathFor=key=>{
 const path=resolve(directory,key+'.json');
 if(!path.startsWith(directory+'/'))throw Error('Invalid storage key.');
 return path;
};
async function stored(key){
 if(!directory)return memory.get(key) || null;
 try{
  const value=JSON.parse(await readFile(pathFor(key),'utf8'));
  return {...value,body:Uint8Array.from(Buffer.from(value.body,'base64'))};
 }catch(error){if(error.code==='ENOENT')return null;throw error;}
}
async function exclusive(operation){
 const pending=sequence.then(operation);
 sequence=pending.catch(()=>{});
 return pending;
}
async function keysAt(path){
 const keys=[];
 try{
  for(const entry of await readdir(path,{withFileTypes:true})){
   const child=join(path,entry.name);
   if(entry.isDirectory())keys.push(...await keysAt(child));
   else if(child.endsWith('.json'))keys.push(relative(directory,child).slice(0,-5).split('\\').join('/'));
  }
 }catch(error){if(error.code!=='ENOENT')throw error;}
 return keys;
}
const BUCKET={
 async list({prefix}){
  const keys=directory?await keysAt(directory):[...memory.keys()];
  return {objects:keys.filter(key=>key.startsWith(prefix)).map(key=>({key})),truncated:false};
 },
 async get(key){
  const value=await stored(key);
  return value && {...value,json:async()=>JSON.parse(new TextDecoder().decode(value.body))};
 },
 async head(key){return stored(key);},
 async delete(key){return exclusive(async()=>{
  if(!directory){memory.delete(key);return;}
  try{await unlink(pathFor(key));}catch(error){if(error.code!=='ENOENT')throw error;}
 });},
 async put(key,body,{onlyIf={},httpMetadata}={}){
  const bytes=new Uint8Array(await new Response(body).arrayBuffer());
  return exclusive(async()=>{
   const old=await stored(key);
   if(onlyIf.etagDoesNotMatch==='*'&&old || onlyIf.etagMatches&&old?.etag!==onlyIf.etagMatches)return null;
   const value={body:bytes,httpMetadata,size:bytes.byteLength,etag:crypto.randomUUID()};
   if(directory){
    const path=pathFor(key),temporary=path+'.'+crypto.randomUUID()+'.tmp';
    await mkdir(dirname(path),{recursive:true,mode:0o700});
    await writeFile(temporary,JSON.stringify({...value,body:Buffer.from(bytes).toString('base64')}),{mode:0o600});
    await rename(temporary,path);
   }else memory.set(key,value);
   return value;
  });
 }
};
createServer(async(req,res)=>{
 try{
  const chunks=[];
  for await(const chunk of req)chunks.push(chunk);
  // Preview identity is explicit and loopback-only. Never trust a caller's platform headers.
  const headers={...req.headers};
  delete headers['oai-authenticated-user-id'];delete headers['oai-authenticated-user-email'];
  headers['oai-authenticated-user-id']='local-preview';
  if(owner)headers['oai-authenticated-user-email']=ownerEmail;
  const request=new Request(new URL(req.url,'http://'+req.headers.host),{
   headers,method:req.method,body:chunks.length?Buffer.concat(chunks):undefined
  });
  const response=await worker.fetch(request,{BUCKET,...owner?{PITBOARD_OWNER_EMAIL:ownerEmail}:{}});
  res.writeHead(response.status,Object.fromEntries(response.headers));
  res.end(Buffer.from(await response.arrayBuffer()));
 }catch{
  res.writeHead(500,{'content-type':'text/plain'});res.end('The local preview request failed.');
 }
}).listen(Number(process.env.PORT||option('--port')||4191),host,()=>{
 console.log('Pitboard preview on http://'+host+':'+(process.env.PORT||option('--port')||4191));
 console.log((directory?'Persistent local data: '+directory:'Disposable in-memory data')+(owner?' · Owner preview':' · Guest preview'));
});
