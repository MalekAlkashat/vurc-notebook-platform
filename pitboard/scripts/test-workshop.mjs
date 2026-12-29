import assert from 'node:assert/strict';
import worker from '../worker/index.js';
Date.now=()=>Date.parse('2026-12-27T11:00:00Z');const data = new Map();
const env = {
  PITBOARD_OWNER_EMAIL:'owner@example.test',
  PITBOARD_FUSION_PROJECT:'https://example.test/owner-only-folder',
  BUCKET:{
    async get(k){return data.get(k)},
    async head(k){return data.get(k)},
    async delete(k){data.delete(k)},
    async put(k,body,{onlyIf:o,httpMetadata}){
      const old=data.get(k);
      if(o.etagDoesNotMatch==='*'&&old||o.etagMatches&&old?.etag!==o.etagMatches)return null;
      const row={body,httpMetadata,etag:crypto.randomUUID(),size:body.byteLength,json:async()=>JSON.parse(body)};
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

assert.equal((await run('/api/management')).status,403);
assert.equal((await run('/api/management',owner)).status,200);
assert.equal((await (await run('/api/management',owner)).json()).project,env.PITBOARD_FUSION_PROJECT);
assert(!app.includes('owner-only-folder'));
assert(!JSON.stringify(await read()).includes('owner-only-folder'));
assert(!app.includes("Check Programmer’s role with the organizer"));
assert(!app.includes("Keep coaching notes private."));
let board=(await read()).board
assert.equal(board.names[9],'Programmer');
assert.equal(board.tasks.filter(t=>t.g===3).length,3);
assert.equal(board.tasks.find(t=>t.id==='reg').status,3);
assert.equal(board.tokens.length,0);
const date='2026-12-27',basic={task:'',date,mins:25,category:'Build',note:'Partway through',why:'',test:'',next:'Continue with tray B',checks:[],files:[],status:-1};
await post('log',{...basic,id:'support1'},9);
await post('cad',{id:'front',url:'https://example.com/model',revision:'revA'});
await post('cad',{id:'front',url:'file:abc',revision:'revB'},0,{},400);
await post('assign',{id:'front',owner:2},0,{},400);
await post('assign',{id:'front',owner:2},0,owner);
assert.equal((await read()).board.tasks.find(t=>t.id==='front').owner,2);
await post('assign',{id:'parts',owner:8},2,{},400);
await post('claim',{id:'parts'},6,{},403);
await post('assign',{id:'parts',owner:7},6,{},400);
await post('log',{...basic,id:'job1',task:'parts',status:3},8);
await post('status',{id:'parts',status:1,block:''},7);
await post('log',{...basic,id:'job2',task:'parts',status:3},6);
assert.equal((await read()).board.tokens.length,0);
await post('claimDuty',{i:2,date,releaseOK:'yes'},6);
await post('claimDuty',{i:2,date,releaseOK:'yes'},8,{},400);
await post('claimDuty',{i:3,date},8,{},400);
await post('log',{...basic,id:'duty1',duty:2,releaseOK:'yes'},6);
assert.equal((await read()).board.tokens.length,0);
Date.now=()=>Date.parse('2026-12-28T11:00:00Z');
await post('claimDuty',{i:2,date:'2026-12-28',releaseOK:'yes'},8);
await post('log',{...basic,id:'duty2',duty:2,date:'2026-12-28',finish:true,releaseOK:'yes'},8);
board=(await read()).board;
assert.equal(board.tokens.length,0);
assert.equal(board.batches[2].finished,'2026-12-28');
await post('batch',{i:2},1);
await post('claimDuty',{i:1,date:'2026-12-28'},7);
await post('log',{...basic,id:'duty3',duty:1,date:'2026-12-28',finish:true},7);
assert.equal((await read()).board.tokens.length,0);
await post('shift',{id:'v1',date:'2026-12-31',time:990,mins:150,job:'trays'},6,{},400);
await post('shift',{id:'v2',date:'2026-12-30',time:990,mins:150,job:'trays'},7,{},400);
await post('rate',{i:1,score:4,evidence:'page 2',next:'review ownership'},1);
await post('rate',{i:17,score:0,evidence:'practice',next:'practice a real example'},1);
await post('rate',{i:17,score:3,evidence:'practice',next:''},1,{},400);
await post('plan',{driver2:5,bookLink:'https://example.com/notebook'},0,owner);
await post('run',{id:'run',kind:1,g:0,date,trials:10,success:8,seconds:11.1,version:'v0',conditions:'same start',result:'repeat test'},1);
const stock=board.parts[0];await post('part',{...stock,have:3,need:7,size:'correct size'},0);
const file='fedcba0987654321fedcba09';
await run('/api/file/'+file,{'content-type':'application/octet-stream'},'PUT',new Uint8Array([1,2,3]));
await post('file',{id:'view',task:'front',date,category:'Photo',files:[{id:file,size:3,image:true,name:'image.png'}]},2);
const page1={id:'p1',g:0,task:'front',order:1,title:'Mock step',instruction:'Instruction',check:'Fit',revision:'revA',image:file,cad:'',parts:[{name:'Pin',size:'verified',qty:3}],published:true};
await post('step',page1,2,{},400);
await post('step',{...page1,published:false},2);
await post('step',page1,0,owner);
await post('stepDone',{id:'p1'},2);
board=(await read()).board;
assert.equal(board.steps[0].done.actor,2);
assert.equal(board.tasks.find(t=>t.id==='front').cad,'https://example.com/model');
assert.equal(board.parts[0].need-board.parts[0].have,4);
console.log('Passed owner access, task transfers, shared tasks, no volunteer tokens, two-day handoff, schedule rules, practice, judging, parts and manual checks.');
const htmlTest=app.match(/<script>([\s\S]*?)<\/script>/)[1].replace(/init\(\);\s*$/,'');
const ui=new Function('document','window','location','boardData','assert',htmlTest+
' \nstate=boardData; for(let id of [0,1,6,8,9]){me=id;chosen=true;ownerAccess=id===0;for(let n=0;n<13;n++){page=n;render();if(app.innerHTML.includes("undefined"))throw Error("undefined rendering page "+n);}}bookPage=1;page=9;render();assert(app.innerHTML.includes("Mock step"));assert.equal(stepsFor()[0].order,1);assert.equal(demandItems[0].qty,3);assert.equal(rubrics.length,22);assert.equal(collectPhotos().length,0);');
const sink={classList:{remove(){},toggle(){}},addEventListener(){},style:{},open:false};
const doc={getElementById(){return sink},querySelectorAll(){return []},addEventListener(){},body:sink};
ui(doc,{},new URL(origin),board,assert);
console.log('Rendered every page as owner, members, volunteers and support.');

await post('robotName',{name:'Unauthorized'},1,member,403);
await post('robotName',{name:' '},0,owner,400);
await post('robotName',{name:'  New <base>  '},0,owner);
assert.equal((await read()).board.smallName,'New <base>');
const teamUI=new Function('document','window','location','boardData','assert',htmlTest+`
Object.assign(teamLinks,{base:'https://example.test/base',folder:'https://example.test/folder'});
state=boardData;chosen=true;me=0;ownerAccess=true;
page=0;render();assert(app.innerHTML.includes('class="mascot tabby" alt="" src="data:image/jpeg;base64,'));

assert(!overview().includes('quicklinks'));assert(!overview().includes('Parts to verify'));assert(!overview().includes('notebook setup'));
assert(overview().includes('Deadlines'));assert(overview().includes('Digital notebook due'));
for(const n of [2,4,10])assert(!navigation().includes('data-do="nav:'+n+'"'));
for(const tab of [3,4]){
 page=tab;render();assert.equal(page,3);
 assert(navigation().includes('data-do="nav:3" class="nav selected"'));
 const roster=team();
 assert(roster.includes('class="crews"')&&roster.includes('volunteerDrawer'));
 assert(roster.indexOf('Small robot')<roster.indexOf('Big robot'));
 assert(roster.indexOf('Drive team & support')>roster.indexOf('Programming support'));
 assert(!roster.includes('How to split the CAD work'));
 assert.equal(roster.includes('Shared tasks'),tab===4);
 assert(!roster.includes('data-do="shift:')&&!roster.includes('data-do="logv:'));
}
assert(team().includes('Add task')&&!team().includes('Shift calendar'));
page=2;render();assert.equal(page,0);
page=10;render();assert.equal(page,1);assert(stockExpanded);
page=9;render();assert(app.innerHTML.includes('Smol Robo'));
assert(app.innerHTML.includes('Rename robot'));assert(app.innerHTML.includes('Robot modules'));
state.smallName='New <base>';ownerAccess=false;render();
assert(!app.innerHTML.includes('Rename robot'));assert(app.innerHTML.includes('New &lt;base&gt;'));
assert(taskTools(task('base')).includes('Open base'));
bookGroup=1;render();assert(!app.innerHTML.includes('Robot modules'));
`);
teamUI(doc,{},new URL(origin),board,assert);
console.log('Team tabs, photo, CAD links and owner-only robot naming passed.');

const taskUI=new Function('document','window','location','boardData','assert',htmlTest+`
state=boardData;chosen=true;ownerAccess=true;page=1;
for(me=0;me<10;me++){
 for (const mode of ['cards','list','kanban']){
  view=mode;const markup=board();
  assert(!markup.includes('All people'));
  if(isVol(me)){
   assert(markup.includes('Shared tasks')&&!markup.includes('token')&&!markup.includes('booked'));
   for(const id of volunteersList)assert(markup.includes(N(id)));
   for(const t of state.tasks)assert.equal(markup.includes('data-do="task:'+t.id+'"'),t.g===3);
   continue
  }
  assert(markup.includes('To do today'));
  for(const t of state.tasks){
   assert.equal(markup.includes('data-do="task:'+t.id+'"'),owned(t,me)&&!t.confirmed,t.id+' for '+me+' in '+view);
  }
  for(const part of state.parts)assert.equal(markup.includes('data-do="editpart:'+part.id+'"'),part.owner===me);
 }
}
me=2;view='cards';let t=state.tasks.find(t=>t.owner===me&&!t.confirmed);
t.due=add(today(),-1);t.start=t.due;t.status=2;t.block='Awaiting a part';
assert(results().includes('Urgent · overdue'));assert(results().indexOf(t.title)<results().indexOf('Upcoming tasks'));
t.status=3;assert(!results().split('Completed ·')[0].includes('data-do="task:'+t.id+'"'));
statusF=99;assert(results().includes('Reset filters'));statusF=-1;
render();assert(!app.innerHTML.includes('Find my tasks')&&!app.innerHTML.split('</header>')[0].includes('Add part'));
assert(app.innerHTML.includes('New task')&&app.innerHTML.includes('My parts'));
chosen=false;assert(!board().includes('data-do="task:'));
`);
taskUI(doc,{},new URL(origin),structuredClone(board),assert);
const quick=board.tasks.find(t=>t.owner===2&&t.status===0&&!t.confirmed);
await post('status',{id:quick.id,status:3},6,{},400);
await post('status',{id:quick.id,status:3},2);
const after=(await read()).board;
assert.equal(after.logs.at(-1).category,'Completion');assert.equal(after.logs.at(-1).mins,0);
assert.equal(after.tokens.filter(t=>t.id==='task-'+quick.id).length,1);
await post('status',{id:quick.id,status:1},2);
await post('log',{...basic,id:'minimal',task:quick.id,mins:0,note:'',next:'',status:3},2);
await post('log',{...basic,id:'plain',mins:0,duty:-1,note:'Done',next:''},2);
assert.equal((await read()).board.tokens.filter(t=>t.id==='task-'+quick.id).length,1);
await post('log',{...basic,id:'badTime',mins:0,note:''},2,{},400);
console.log('Personal view across 10 profiles, urgent rollover, parts ownership and quick completion passed.');
const oldFiles=after.files.length;
await post('portrait',{photo:'data:text/plain;base64,YWJj'},6,member,400);
const tiny='data:image/jpeg;base64,/9j/2Q==';
await post('portrait',{photo:tiny},6,member);
assert.equal((await read()).board.portraits[6],tiny);
assert.equal((await read()).board.files.length,oldFiles);
await post('resource',{id:'site1',title:'Help',url:'http://example.org'},6,member,400);
await post('resource',{id:'site1',title:'Team library',url:'https://example.org/help'},6,member);
await post('resource',{id:'site1',remove:true},1,member,400);
assert.equal((await read()).board.resources[0].url,'https://example.org/help');
assert.equal((await run('/api/management',member)).status,403);
assert.equal((await read()).board.attention,undefined);
const guestBoard=(await read()).board;
const checkExtras=new Function('document','window','location','boardData','assert','mgmt',htmlTest+`
teamLinks.discord='https://example.test/team';
state=boardData;chosen=true;me=6;managementData=mgmt;
const practiceStart=Date.parse('2027-01-19T21:00:00Z'),competition=Date.parse('2027-01-30T21:00:00Z');
assert.deepEqual(remaining(practiceStart-1000),[0,0,1]);
assert.deepEqual(remaining(practiceStart),[0,0,0]);
assert.deepEqual(remaining(practiceStart,7),[11,0,0]);
assert.deepEqual(remaining(competition-1000,7),[0,0,1]);
assert.deepEqual(remaining(competition,7),[0,0,0]);
assert(hero().includes('Practice competition')&&hero().includes('VEX U Override')&&!hero().includes('Kuwait University'));
assert.equal(hero().split('role="timer"').length,3);
const beforeClock=Date.now;
Date.now=()=>practiceStart;assert(eventClock().includes('In progress')&&eventClock(7).includes('11'));
Date.now=()=>competition;assert(eventClock().includes('Complete')&&eventClock(7).includes('In progress'));
Date.now=beforeClock;
assert(overview().includes('Overall progress')&&!overview().includes('Volunteer hours')&&!overview().includes('team tasks done'));
assert(!journal().includes('Student engineering notebook'));
assert(navigation().includes('Links')&&!navigation().includes('Team Discord'));
for(const x of ['Team Discord','Official references','Team library','Fusion CAD','Uploads','https://example.com/model'])assert(filesPage().includes(x),x);
assert(aicon(me).includes('userPhoto'));assert(!aicon(1).includes('userPhoto'));
assert(!attentionPanel());ownerAccess=true;assert(manager().includes('Where we’re falling behind'));
`);
checkExtras(doc,{},new URL(origin),guestBoard,assert,await(await run('/api/management',owner)).json());
await post('portrait',{photo:''},6,member);
await post('resource',{id:'site1',remove:true},6,member);
assert.equal((await read()).board.resources.length,0);
assert.equal((await read()).board.portraits[6],undefined);
Date.now=()=>Date.parse('2027-01-05T10:00:00Z');
await post('status',{id:'merge',status:2,block:'Waiting for a tool'},0,owner);
const watch=(await(await run('/api/management',owner)).json()).attention;
assert(watch.buckets[0].length&&watch.buckets[1].length&&watch.buckets[2].length&&watch.buckets[4].length);
assert.deepEqual(watch.buckets[1],[{id:'merge',reason:'Waiting for a tool'}]);
assert(watch.byGroup.every(g=>g.flagged<=g.open));
for(const x of watch.buckets.slice(0,4).flat())assert.notEqual(guestBoard.tasks.find(t=>t.id===x.id).status,3);
console.log('Profile, links, event clock, tracker access, overdue, stale, blocked and parts checks passed.');

const displayTest=new Function('document','window','location','localStorage','assert',htmlTest+`
 chosen=true; me=0;
 assert(!navigation().includes('Move cats'));
 assert(identity().includes('data-do="portrait"')&&identity().includes('data-do="profile"'));
 assert(identity().includes('fallbackFace')&&!aicon(1).includes('fallbackFace'));
 state.portraits={0:'data:image/jpeg;base64,/9j/2Q=='};
 for(const block of [identity(),overviewStrip(5),aicon(me),personcard(me)])assert(block.includes(state.portraits[0]));
 const key=layoutKey(),pos={row:1,area:'main',x:.4,y:119,bottom:false};
 state.cats={hidden:[],uploads:[],layouts:{[key]:{top:pos}}};
 assert.deepEqual(readPositions(key),{top:pos});
 window.innerWidth=390;assert.deepEqual(readPositions(layoutKey()),{});
 window.innerWidth=1280;page=1;assert.deepEqual(readPositions(layoutKey()),{});
 page=0;assert.deepEqual(readPositions(layoutKey()),{top:pos});
 delete state.cats.layouts[key];assert.deepEqual(readPositions(key),{});
 state.cats.hidden=[0,1,2];assert(!navigation().includes('Move cats'));assert(!pet(0));
`);
const prefs=new Map();
displayTest(doc,{innerWidth:1280},new URL(origin),{getItem:k=>prefs.get(k),setItem:(k,v)=>prefs.set(k,v)},assert);
console.log('Matched photos across member icons, sidebar and Overview. Verified cat placement preferences per screen and page.');

assert(!app.includes('Move cats')&&!app.includes('Add cat')&&!app.includes('function startCatEdit'));
const ownerView=await(await run('/',owner)).text();
assert(ownerView.includes('function startCatEdit')&&ownerView.includes('Add cat'));
const catID='0123456789abcdef01234567',catURL='/api/cats/'+catID;
const imageBytes=await (await import('node:fs/promises')).readFile('source/tabby.jpg');
const mime='image/jpeg',headers={'content-type':mime};
assert.equal((await run(catURL,headers,'PUT',imageBytes)).status,403);
assert.equal((await run(catURL,{...headers,...owner},'PUT',new Uint8Array(22))).status,400);
assert.equal((await run(catURL,{...headers,...owner},'PUT',imageBytes)).status,200);
const initialHistory=(await read()).board.history.length;
for(const type of ['catAdd','catLayout','catDelete','catRestore'])await post(type,{id:catID,mime},0,member,403);
await post('catAdd',{id:catID,mime},6,owner);
assert.equal((await run(catURL)).headers.get('content-type'),mime);
const position={row:catID,area:'main',x:.5,y:190,bottom:false,flip:false},key='cat-layout-0-wide';
await post('catLayout',{key,data:{top:{...position,x:-1}}},6,owner,400);
await post('catLayout',{key,data:{top:position}},6,owner);
assert.deepEqual((await read()).board.cats.layouts[key].top,position);
await post('catDelete',{id:catID},6,owner);
assert.equal((await run(catURL)).status,404);
assert(!data.has('cats/'+catID));
assert.deepEqual((await read()).board.cats.layouts[key],{});
await post('catDelete',{id:0},0,owner);
await post('catRestore',{},0,owner);
assert.equal((await read()).board.history.length,initialHistory);
const check={date:'2027-01-05',i:0,done:true};
await post('sharedDuty',check,6);
assert((await read(member)).board.dutyChecks[check.date][0]);
await post('sharedDuty',{...check,done:false},7);
await post('sharedDuty',{...check,i:3},8,{},400);
await post('sharedDuty',{...check,i:3,confirmed:true},8);
assert(!(await read()).board.tokens.some(x=>[6,7,8].includes(x.actor)));
const todayTest=new Function('document','window','location','boardData','assert',htmlTest+`
state=boardData;chosen=true;me=0;
assert(!eventClock().includes('Seconds')&&eventClock().includes('Minutes'));
const item=state.tasks.find(t=>t.g!==3&&!t.confirmed);item.title='TaskForToday';item.status=0;item.due=today();
for(me of [0,2,6,7,8,9]){
 const markup=overview();assert(markup.includes('data-do="task:'+item.id+'"')&&!markup.includes('todayTabs')&&!markup.includes('data-do="scope:'));
}
me=0;item.due=add(today(),1);assert(!overview().includes('data-do="task:'+item.id+'"'));
const open=state.tasks.find(t=>t.g!==3&&!t.confirmed&&t!==item);
open.due=today();open.status=0;open.title='OpenToday';
const jobs=state.tasks.filter(t=>t.g===3);
jobs.forEach((t,i)=>{t.due=add(today(),i===1?-1:0);t.status=i===2?3:0});
item.due=today();item.status=3;
for(me of [0,6]){
 const html=overview();
 assert(html.includes('OpenToday')&&html.indexOf('OpenToday')<html.indexOf('finishedToday'));
 assert(html.indexOf('finishedToday')<html.indexOf('TaskForToday')&&html.includes('>Done</span>'));
 assert(!html.includes('sharedRow')&&!jobs.some(t=>html.includes('data-do="task:'+t.id+'"')));
}
item.due=add(today(),-1);assert(!overview().includes('data-do="task:'+item.id+'"'));
for(me=6;me<=8;me++){assert(dutyDone(3)&&!dutyDone(0));assert(!overviewStrip(12).includes('token'))}
`);
todayTest(doc,{},new URL(origin),(await read()).board,assert);
console.log('Owner cat tools, shared placements, deletion, today-only overview and shared volunteer checks passed.');
// Owner-only image links and configurable reactions.
const remoteId='123456789012345678901234',remoteURL='https://images.example.test/kitty.gif?v=2&color=orange';
const remoteCat={id:remoteId,url:remoteURL,event:'overdue',name:'Test <cat>'};
const prev=(await read()).board.history.length;
await post('catAdd',remoteCat,0,member,403);
await post('catRule',{id:'angry',event:'photo'},0,member,403);
for(const url of ['http://example.test/cat.gif','javascript:alert(1)','https://user:pass@example.test/x','https://127.0.0.1/cat.jpg','not a URL']){
 await post('catAdd',{...remoteCat,url},0,owner,400)
}
await post('catRule',{id:'unknown',event:'photo'},0,owner,400);
await post('catRule',{id:0,event:'other'},0,owner,400);
await post('catAdd',remoteCat,0,owner);
await post('catRule',{id:remoteId,event:'photo'},0,owner);
const remoteState=(await read(member)).board;
assert.equal(remoteState.cats.rules.overdue,remoteId);
assert.equal(remoteState.cats.rules.photo,remoteId);
assert.equal(remoteState.cats.uploads[0].url,remoteURL);
assert.equal((await run('/api/cats/'+remoteId)).status,404);
assert(!app.includes('Save reaction')&&!app.includes('Image or GIF link'));
const testReactions=new Function('document','window','location','boardData','assert','remoteId',htmlTest+`
state=boardData;
assert(!catRows().includes(remoteId)&&catRows(true).includes(remoteId));
assert(overdueFace().includes('kitty.gif?v=2&amp;color=orange'));
assert(reactionFace(reactionId('photo')).includes('referrerpolicy="no-referrer"'));
assert.equal(savedReaction('log',{files:[{image:true}]},state,state),'photo');
assert.equal(savedReaction('file',{files:[{image:true}]},state,state),'photo');
assert.equal(savedReaction('file',{files:[{image:false}]},state,state),'');
assert.equal(savedReaction('portrait',{photo:'image'},state,state),'photo');
assert.equal(savedReaction('portrait',{photo:''},state,state),'');
assert.equal(savedReaction('catAdd',{},state,state),'');
const after=structuredClone(state),test=after.tasks.find(t=>!t.status);
test.status=3;
assert.equal(savedReaction('status',{id:test.id},state,after),'done');
test.status=2;
assert.equal(savedReaction('log',{task:test.id,files:[]},state,after),'blocked');
state.cats.rules={overdue:'off',photo:'off'};
assert.equal(overdueFace(),'');
assert.equal(savedReaction('file',{files:[{image:true}]},state,state),'');
state.cats.rules={};
assert(overdueFace().includes('angry'));
assert.equal(reactionId('photo'),'happy');
`);
testReactions(doc,{},new URL(origin),remoteState,assert,remoteId);
await post('catDelete',{id:remoteId},0,owner);
const cleared=(await read()).board;
assert.equal(cleared.cats.rules.overdue,'off');
assert.equal(cleared.cats.rules.photo,'off');
assert.equal(cleared.history.length,prev);
console.log('Cat links, per-event permissions, photo detection, disabled rules, defaults and cleanup passed.');

assert(!/prerequisit|activeDeps/i.test(app));
assert(cleared.tasks.every(t=>!t.deps.length&&Number.isInteger(t.partner)));
const legacy=await data.get('board.json').json();
legacy.tasks.find(t=>t.id==='merge').deps=['frame','front'];
await env.BUCKET.put('board.json',JSON.stringify(legacy),{onlyIf:{etagMatches:data.get('board.json').etag}});
assert.deepEqual((await read()).board.tasks.find(t=>t.id==='merge').deps,[]);
await post('status',{id:'merge',status:1},1);
await post('status',{id:'merge',status:3},1);
const sample={id:'sample11',title:'New sample',start:date,due:date,g:0,owner:0,partner:-1,est:15,proof:'Checked'};
await post('task',sample);
await post('task',{...sample,deps:['sample11']},0,owner);
assert.deepEqual((await read()).board.tasks.find(t=>t.id===sample.id).deps,[]);
await post('status',{id:'front',status:3},0,owner);
const beforeDelete=(await read()).board;
const front=beforeDelete.tasks.find(t=>t.id==='front');
await post('deleteTask',{id:front.id},0,member,403);
await post('deleteTask',{id:front.id},1,owner);
const remaining=(await read()).board;
assert(!remaining.tasks.some(t=>t.id===front.id));
assert.equal(remaining.tasks.length,beforeDelete.tasks.length-1);
assert.deepEqual(remaining.tokens,beforeDelete.tokens);
assert.equal(remaining.logs.length,beforeDelete.logs.length);
assert(remaining.logs.some(l=>l.deletedTask===front.title&&!l.task));
assert(remaining.files.some(f=>f.id===file&&f.deletedTask===front.title&&!f.task));
assert(!remaining.parts.some(p=>p.task===front.id));
assert.equal(remaining.steps[0].task,'');assert.equal(remaining.steps[0].cad,front.cad);
assert.equal(remaining.history[0].label,'Deleted · '+front.title);
await post('deleteTask',{id:front.id},0,owner,400);
await post('task',front,2,member,400);
console.log('Independent tasks, today-only completions, volunteer exclusion and owner deletion with retained evidence passed.');
