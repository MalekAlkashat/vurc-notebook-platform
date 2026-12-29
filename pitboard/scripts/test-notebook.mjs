import assert from 'node:assert/strict';
import worker from '../worker/index.js';

const data = new Map();
let failRecord = false;
const bucket = {
 async list({prefix}) {return {objects:[...data.keys()].filter(key=>key.startsWith(prefix)).map(key=>({key})),truncated:false};},
 async get(key) {
  const value = data.get(key);
  return value && {...value, json:async()=>JSON.parse(new TextDecoder().decode(new Uint8Array(await new Response(value.body).arrayBuffer())))};
 },
 async head(key) {return data.get(key);},
 async delete(key) {data.delete(key);},
 async put(key, body, {onlyIf = {}, httpMetadata} = {}) {
  if(failRecord && key.includes('/records/logs/'))throw Error('Simulated storage outage');
  const old = data.get(key);
  if(onlyIf.etagMatches && old?.etag !== onlyIf.etagMatches || onlyIf.etagDoesNotMatch === '*' && old)return null;
  const bytes = new Uint8Array(await new Response(body).arrayBuffer());
  // Evaluate the conditional again after consuming the body, as a real conditional put does.
  const latest = data.get(key);
  if(onlyIf.etagMatches && latest?.etag !== onlyIf.etagMatches || onlyIf.etagDoesNotMatch === '*' && latest)return null;
  const row = {body:bytes, size:bytes.byteLength, etag:crypto.randomUUID(), httpMetadata};
  data.set(key, row);return row;
 }
};
const env = {BUCKET:bucket, PITBOARD_OWNER_EMAIL:'owner@example.test'};
const origin = 'https://pitboard.example';
const owner = {'oai-authenticated-user-id':'owner', 'oai-authenticated-user-email':env.PITBOARD_OWNER_EMAIL};
async function call(path, body, headers = owner, method = body ? 'POST' : 'GET') {
 return worker.fetch(new Request(origin + path, {method, headers:{origin,'content-type':'application/json',...headers},
  body:body && JSON.stringify(body)}), env);
}
async function json(path, body) {
 const response = await call(path, body);
 assert.equal(response.status,200, await response.clone().text());
 return response.json();
}
const board = async()=>(await json('/api/board')).board;
const exportBook = async()=>json('/api/notebook/export');
const log = (id, rev, extra={}) => ({type:'log',actor:0,rev,p:{
 id,task:'front',date:'2026-12-27',mins:10,category:'Design',note:'  Exact original wording.\n',
 why:'Compare two gaps.',test:'One jam in five feeds.',next:'Retest.',files:[],checks:[],status:-1,...extra}});
Date.now = ()=>Date.parse('2026-12-28T12:00:00Z');

assert.equal((await call('/api/notebook/export',null,{})).status,403);
const fileId = '1234567890abcdef12345678', bytes = new TextEncoder().encode('solid fixture\nendsolid fixture\n');
async function upload(content) {
 return worker.fetch(new Request(origin+'/api/file/'+fileId,{method:'PUT',headers:{origin,'content-type':'application/octet-stream'},body:content}),env);
}
assert.equal((await upload(bytes)).status,200);
assert.equal((await upload(bytes)).status,200);
assert.equal((await upload(new Uint8Array([9]))).status,409);
const action=log('first',0,{files:[{id:fileId,name:'bracket.stl',size:bytes.byteLength,image:false,mime:'model/stl',caption:'The smaller gap'}]});
await json('/api/board',action);
const firstExport = await exportBook();
const issue = firstExport.issues.find(issue=>issue.id==='front');
assert.equal(issue.entries[0].submitted_fields.note,action.p.note);
assert.equal(issue.entries[0].writer.name,'Intake lead');
assert.equal(issue.entries[0].attachments[0].caption,'The smaller gap');
assert.equal(issue.entries[0].receipt_time,(await board()).logs[0].at);
assert.equal(issue.entries[0].work_date,'2026-12-27');
const download=await call(firstExport.attachments[0].url);
assert.deepEqual(new Uint8Array(await download.arrayBuffer()),bytes);
assert.equal((await call(firstExport.attachments[0].url,null,{})).status,403);
assert.equal((await call('/api/notebook/assets/'+firstExport.export_id+'/aaaaaaaaaaaaaaaaaaaaaaaa')).status,404);

// A lost response can be retried after another board update without a second log.
await json('/api/board',{type:'feedback',actor:0,rev:1,p:{member:1,note:'PRIVATE COACHING'}});
await json('/api/board',action);
assert.equal((await board()).logs.length,1);
assert.equal((await board()).rev,2);
assert(!JSON.stringify(await exportBook()).includes('PRIVATE COACHING'));
await json('/api/board',{type:'correctLog',actor:0,rev:2,p:{id:'first',date:'2026-12-27',note:'Corrected result.',why:'Compare gaps.',test:'Two jams in five feeds.',next:'Retest.',reason:'Correct the tally.'}});
const corrected = await exportBook();
assert.equal(corrected.issues.find(issue=>issue.id==='front').entries[0].revisions.length,2);
assert.equal(firstExport.issues.find(issue=>issue.id==='front').entries[0].content.note,'Exact original wording.');
assert.deepEqual(new Uint8Array(await (await call(firstExport.attachments[0].url)).arrayBuffer()),bytes);
const rev=(await board()).rev;
failRecord=true;
assert.notEqual((await call('/api/board',log('failed',rev))).status,200);
assert.equal((await board()).rev,rev);
assert(!JSON.stringify(await exportBook()).includes('"id":"failed"'));
failRecord=false;
const race=await Promise.all([call('/api/board',log('race-a',rev)),call('/api/board',log('race-b',rev))]);
assert.deepEqual(race.map(response=>response.status).sort(),[200,409]);
const frozen=await exportBook();
assert.equal(frozen.issues.find(issue=>issue.id==='front').entries.length,2);
const sourceHead=(await board()).notebookSource;
const saved=await json('/api/recovery/create',{rev:(await board()).rev});
const snapshot=await json('/api/recovery/'+saved.id);
assert(snapshot.assets.some(asset=>asset.path===sourceHead.path));
assert(snapshot.assets.some(asset=>asset.path==='notebook/v1/exports/'+firstExport.export_id+'.json'));
assert(snapshot.assets.some(asset=>asset.path===firstExport.attachments[0].path));
const savedRecord = await call('/api/recovery/'+saved.id+'/'+sourceHead.path);
assert.equal(savedRecord.status,200);
assert.equal((await savedRecord.json()).board_revision,rev+1);
assert.equal((await call('/api/recovery/'+saved.id+'/'+sourceHead.path,null,{})).status,403);
await json('/api/board',{type:'deleteTask',actor:0,rev:(await board()).rev,p:{id:'front'}});
const deleted=await exportBook();
const oldIssue=deleted.issues.find(issue=>issue.id==='front');
assert(oldIssue.archived);
assert.equal(oldIssue.entries.length,2);
await json('/api/recovery/restore',{id:saved.id,rev:(await board()).rev,confirm:'RESTORE'});
const restored=await exportBook();
assert(!restored.issues.find(issue=>issue.id==='front').archived);
assert.equal(restored.issues.find(issue=>issue.id==='front').entries.length,2);
assert(restored.issues.find(issue=>issue.id==='front').entries[0].revisions.length>=3);

// Portable recovery retains and verifies the complete source archive.
const html=await (await call('/api/recovery-page')).text();
const code=html.match(/<script>([\s\S]*?)<\/script>/)[1].replace(/openOffline\(\);\s*$/,'');
const el={addEventListener(){},style:{},classList:{remove(){},toggle(){}}};
const document={getElementById(){return el},body:el,querySelectorAll(){return []},addEventListener(){}};
const decode=new Function('document','window','location',code+'\nreturn decodePortable')(document,{},new URL('file:///Pitboard-Recovery.html'));
const portable={version:3,board:snapshot.board,attachments:{[fileId]:'data:application/octet-stream;base64,'+Buffer.from(bytes).toString('base64')},catImages:{},
 notebookAssets:snapshot.assets.filter(asset=>asset.path.startsWith('notebook/')),notebookObjects:{}};
for(const asset of portable.notebookAssets){
 portable.notebookObjects[asset.path.slice('notebook/'.length)]='data:application/octet-stream;base64,'+Buffer.from(data.get(asset.path).body).toString('base64');
}
const opened=await decode(portable);
assert.equal(opened.notebookAssets.length,portable.notebookAssets.length);
assert.equal(opened.files.length,1+portable.notebookAssets.length);
const broken=structuredClone(portable);
delete broken.notebookObjects[portable.notebookAssets[0].path.slice('notebook/'.length)];
await assert.rejects(decode(broken));

// An altered original is detected even when its byte count is unchanged.
const assetPath=firstExport.attachments[0].path;
const original=data.get(assetPath);
data.set(assetPath,{...original,body:new Uint8Array(bytes.length)});
assert.notEqual((await call(firstExport.attachments[0].url)).status,200);
data.set(assetPath,original);
console.log('Notebook sources passed original wording/bytes, correction history, frozen selections, owner isolation, retries, failed writes, concurrent saves, deleted task links, backup restore and tamper detection.');
