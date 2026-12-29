import assert from 'node:assert/strict';
import worker from '../worker/index.js';
const data = new Map();
const env = {
  PITBOARD_OWNER_EMAIL:'owner@example.test',
  BUCKET:{
    async get(k){return data.get(k)},
    async head(k){return data.get(k)},
    async put(k,body,{onlyIf:o}){
      const old=data.get(k);
      if(o.etagDoesNotMatch==='*'&&old||o.etagMatches&&old?.etag!==o.etagMatches)return null;
      const row={body,etag:crypto.randomUUID(),size:body.byteLength,json:async()=>JSON.parse(body)};
      data.set(k,row);return row
    }
  }
};
const origin='https://pitboard.example';
const owner={'oai-authenticated-user-id':'test-owner','oai-authenticated-user-email':'Owner@example.test'};
const member={'oai-authenticated-user-id':'test-member','oai-authenticated-user-email':'member@example.test'};
const run=(path,headers={},method='GET',body)=>worker.fetch(new Request(origin+path,{method,headers:{origin,...headers},body}),env);
const read=async(headers={})=>(await run('/api/board',headers)).json();
let rev=0;
async function post(type,p,actor=0,headers={},expect=200){
  const res=await run('/api/board',{'content-type':'application/json',...headers},'POST',JSON.stringify({type,p,actor,rev,owner:true}));
  const txt=await res.text();assert.equal(res.status,expect,type+' '+txt.slice(0,60));
  if(expect===200){const result=JSON.parse(txt);assert.equal(result.rev,++rev);return result}
}
let page=await run('/'),app=await page.text();
assert.equal(page.status,200);assert.equal(page.headers.get('cache-control'),'no-store');
assert.ok(app.includes('No sign-in needed'));assert.ok(!app.includes(env.PITBOARD_OWNER_EMAIL));
const script=app.match(/<script>([\s\S]*?)<\/script>/)[1];new Function(script);
let guest=await read();assert.equal(guest.owner,false);assert.equal(guest.board.names.length,10);
assert.equal((await read(member)).owner,false);assert.equal((await read(owner)).owner,true);
assert.equal((await read({'oai-authenticated-user-email':env.PITBOARD_OWNER_EMAIL})).owner,false);
const t=guest.board.tasks.find(t=>t.owner>=0&&t.owner<6&&!t.confirmed);
const settings={names:guest.board.names,roles:guest.board.roles,habits:guest.board.habits,milestones:guest.board.milestones.map(m=>m[1])};
for(const headers of [{},member]){
 await post('settings',settings,0,headers,403);
 await post('deleteTask',{id:t.id},0,headers,403);
 await post('task',{...t,title:'Changed task'},0,headers,403);
 await post('feedback',{member:0,note:'Note'},0,headers,403);
 await post('cancel',{id:'test'},0,headers,403);
}
console.log('Guest board opens, owner identity is checked independently of the selected profile.');
await post('settings',settings,0,owner);
await post('feedback',{member:3,note:'Private coaching note'},0,owner);
assert.equal((await read(owner)).board.notes.length,1);
assert.equal((await read()).board.notes.length,0);
assert.ok(!(await run('/api/board',member).then(r=>r.text())).includes('Added feedback for'));
const file='1234567890abcdef12345678';
const upload=await run('/api/file/'+file,{'content-type':'application/octet-stream'},'PUT',new Uint8Array([1,2,3]));
assert.equal(upload.status,200);
const today=new Date(Date.now()+10800000).toISOString().slice(0,10);
const item={id:'log1',task:t.id,date:today,mins:30,category:'Design',note:'Local test entry',why:'',test:'',next:'',checks:[],files:[{id:file,name:'test.jpg',size:3,image:true}],status:1};
const result=await post('log',item,t.owner);
assert.equal(result.notes.length,0);assert.equal(result.logs.at(-1).mins,30);
assert.equal((await run('/api/file/'+file)).status,200);
await post('status',{id:t.id,status:3,block:''},t.owner);
await post('task',{...t,id:'newTask',title:'New build check'},0);
await post('shift',{id:'shift1',date:today,time:900,mins:90,job:'Tidy supply trays'},8);
await post('log',{...item,id:'log2',task:'',category:'Logistics',status:-1,checks:[0],files:[]},6);
let recorded=(await read(member)).board;
assert.equal(recorded.shifts.length,1);assert.equal(recorded.logs.length,3);
assert.equal(recorded.logs[1].note,'Done');
assert.equal(recorded.logs[1].mins,0);
assert.equal(recorded.logs.reduce((sum,row)=>sum+row.mins,0),60);
assert.equal((await read(owner)).board.notes.length,1);
console.log('Guest logs, photos, task creation, progress changes and volunteer shifts synchronize. Owner notes stay private.');
let copied='',selected=false,shared;
let link={value:origin+'/',focus(){},select(){selected=true},setSelectionRange(){}},status={};
const nav={clipboard:{writeText:async txt=>copied=txt},share:async p=>shared=p};
const action=new Function('$','navigator','location',script.slice(script.indexOf('async function shareAction'),script.indexOf('function choose()'))+';return shareAction')(id=>id==='boardLink'?link:status,nav,{origin,search:'?foo',hash:'#bar'});
await action(false);assert.equal(copied,origin+'/');await action(true);assert.equal(shared.url,copied);
delete nav.clipboard;await action(false);assert.ok(selected);assert.match(status.textContent,/Select Copy/);
console.log('Copy link, native share and manual fallback passed. No query or hash included.');
