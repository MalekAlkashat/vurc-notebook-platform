import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import worker from '../worker/index.js';
const map=new Map(),bucket={
 async get(k){const o=map.get(k);return o&&{...o,json:async()=>JSON.parse(o.body)}},
 async head(k){return map.get(k)},
 async put(k,body,{onlyIf:c,httpMetadata}){
  const old=map.get(k);
  if(c.etagMatches&&old?.etag!==c.etagMatches||c.etagDoesNotMatch==='*'&&old)return null;
  const o={body,etag:crypto.randomUUID(),size:typeof body==='string'?Buffer.byteLength(body):body.byteLength,httpMetadata};
  map.set(k,o);return o
 },async delete(k){map.delete(k)}
};
const env={BUCKET:bucket,PITBOARD_OWNER_EMAIL:'owner@example.test'},origin='https://pitboard.example';
const call=(path,body,owner=true,mime='application/json')=>worker.fetch(new Request(origin+path,{method:body?'POST':'GET',headers:{origin,'content-type':mime,...owner?{'oai-authenticated-user-email':env.PITBOARD_OWNER_EMAIL,'oai-authenticated-user-id':'owner'}:{}},body:body&&JSON.stringify(body)}),env);
const json=async(path,body)=>{const r=await call(path,body);assert.equal(r.status,200,path+' '+r.status);return r.json()};
const api='/api/recovery',live='/api/board',get=async()=> (await json(live)).board;
Date.now=()=>Date.parse('2026-12-28T15:00:00Z');
for(const path of [api,api+'-page',api+'/test'])assert.equal((await call(path,null,false)).status,403);
for(const path of ['/create','/restore'])assert.equal((await call(api+path,{rev:0},false)).status,403);
const first=await call('/backup-check',null,false);assert.equal(await first.text(),'Pitboard daily backup verified 2026-12-28');
await call('/backup-check');assert.equal((await json(api)).points.length,1);
const board=await get(),cat='a'.repeat(24),file='b'.repeat(24);
const image=await readFile('source/tabby.jpg');
board.files=[{id:file,name:'proof.jpg',size:image.length,image:true}];
board.cats={hidden:[],layouts:{},uploads:[{id:cat,mime:'image/jpeg'},{id:'c'.repeat(24),url:'https://example.com/cat.gif'}]};
board.notes=[{actor:0,member:1,note:'Test only'}];board.rev=1;
await bucket.put('board.json',JSON.stringify(board),{onlyIf:{etagDoesNotMatch:'*'}});
await bucket.put('cats/'+cat,image,{onlyIf:{},httpMetadata:{contentType:'image/jpeg'}});
assert.equal((await call(api+'/create',{rev:1})).status,400);
assert.equal((await json(api)).points.length,1);
await bucket.put('files/'+file,image,{onlyIf:{}});
const p=await json(api+'/create',{rev:1});assert.equal(p.cats,1);assert.equal(p.files,1);
const snap=await json(api+'/'+p.id);assert.equal(snap.board.notes[0].note,'Test only');
assert.equal((await call(api+'/'+p.id+'/cats/'+cat,null,false)).status,403);
assert.equal((await call(api+'/'+p.id+'/files/'+cat)).status,400);
assert.equal((await call(api+'/'+p.id,null,false)).status,403);
await json(live,{type:'catDelete',actor:0,rev:1,p:{id:cat}});
assert(!map.has('cats/'+cat));
assert.equal((await call('/api/cats/'+cat,null,false)).status,404);
assert.deepEqual(Buffer.from(await (await call(api+'/'+p.id+'/cats/'+cat)).arrayBuffer()),image);
assert.equal((await call(api+'/restore',{id:p.id,rev:2})).status,400);
const restore={id:p.id,rev:2,confirm:'RESTORE'};
assert.equal((await call(api+'/restore',{...restore,rev:1})).status,409);
const saved=map.get('recovery/v2/cats/'+cat);map.delete('recovery/v2/cats/'+cat);
assert.equal((await call(api+'/restore',restore)).status,400);assert.equal((await get()).rev,2);
map.set('recovery/v2/cats/'+cat,saved);map.delete('files/'+file);
assert.equal((await json(api+'/restore',restore)).rev,3);
const restored=await get();const {notebookSource,...restoredContent}=restored;assert(notebookSource?.sha256);assert.deepEqual(restoredContent,{...board,rev:3});
assert.equal((await json(api)).points[0].kind,'safety');
assert.deepEqual(map.get('files/'+file).body,image);
assert.deepEqual(map.get('cats/'+cat).body,image);
assert.equal((await (await call(live,null,false)).json()).board.notes.length,0);
const offline=await (await call('/api/recovery-page')).text();
assert(offline.includes("default-src 'none'")&&offline.includes('const local=true')&&!offline.includes('Test only'));
const code=offline.match(/<script>([\s\S]*?)<\/script>/)[1].replace(/openOffline\(\);\s*$/,'');
const el={addEventListener(){},style:{},classList:{remove(){},toggle(){}}};
const doc={getElementById(){return el},body:el,querySelectorAll(){return []},addEventListener(){}};
const decode=new Function('document','window','location',code+'\nreturn decodePortable')(doc,{},new URL('file:///Pitboard-Recovery.html'));
const dataURL='data:image/jpeg;base64,'+image.toString('base64');
const portable={version:2,board,attachments:{[file]:dataURL},catImages:{[cat]:dataURL}};
const parsed=await decode(portable);assert.equal(parsed.files.length,2);assert.equal(parsed.board.names.length,10);
assert.equal(parsed.board.cats.uploads[1].url,'https://example.com/cat.gif');
await assert.rejects(decode({...portable,catImages:{}}));await assert.rejects(decode({...portable,attachments:{}}));
const legacy=structuredClone(portable);legacy.version=1;delete legacy.catImages;legacy.board.names.pop();legacy.board.roles.pop();
const old=await decode(legacy);assert.equal(old.missing.length,1);assert.equal(old.board.names.length,10);
const start=Date.parse('2026-12-28T21:00:00Z');
for(let i=0;i<64;i++){Date.now=()=>start+i*86400000;assert.equal((await call('/backup-check',null,false)).status,200)}
const list=(await json(api)).points;
assert.equal(list.filter(p=>p.kind==='daily').length,20);
assert(list.find(x=>x.id===p.id));
assert.equal([...map.keys()].filter(k=>k.includes('/points/')).length,list.length);
assert.equal((await call('/api/recovery-page')).headers.get('content-disposition'),'attachment; filename="Pitboard-Recovery.html"');
console.log('Owner isolation, attachment checks, deleted cats, safety restore, offline recovery, stale revision and 14-day / 8-Friday rotation passed.');
