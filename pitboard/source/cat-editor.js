const catEvents={photo:'Photo submitted',overdue:'Overdue tasks',done:'Task completed',blocked:'Task waiting'};
const catHelp={photo:'After a photo is saved to the board, log or profile.',overdue:'Beside late tasks and once a day on the personal task board.',done:'When someone finishes a task or shared duty.',blocked:'When a task moves to Waiting.'};
const catName=id=>{
 if(typeof id==='number')return ['Ginger','Tuxedo','Silver'][id];
 if(['happy','angry','off'].includes(id))return {happy:'High five',angry:'Mad cat',off:'Off'}[id];
 const index=state.cats.uploads.findIndex(x=>x.id===id),item=state.cats.uploads[index];
 return item?.name||((item?.url?'Link ':'Upload ')+(state.cats.uploads.length-index))
};
const getRow=el=>catRows().find(id=>String(id)===el.dataset.row);
function catPanel(){
 if(!ownerAccess)return '';
 const options=[0,1,3,5,9,11,7,6,8,12].map(i=>opt(i,nav[i],0)).join('');
 const cards=catRows(true).map(id=>'<div class="catTile">'+pet(id)+'<b>'+esc(catName(id))+'</b>'+btn('deleteCat:'+id,'Delete','','tiny')+'</div>').join('');
 const reactions=Object.entries(catEvents).map(([event,title])=>{
  const id=reactionId(event);
  return btn('chooseReaction:'+event,'<span class="catSample">'+(reactionFace(id)||ic('Plus',18))+'</span><span><b>'+title+'</b><small>'+esc(catName(id))+'</small></span>'+ic('ChevronRight',16),'','reactionSetting')
 }).join('');
 return panel('Cats','<h3>Reactions</h3><div class="reactionSettings">'+reactions+'</div>'+
 '<details class="pbd catShelf"><summary>Cat collection · '+catRows(true).length+'</summary><div class="catGallery">'+cards+'</div>'+
 (state.cats?.hidden.length?btn('restoreCats','Restore original cats','','link'):'')+'</details>'+
 (petsOn()?'<div class="actions">'+sel('Page',options,'id="catPage"')+btn('arrangeCats','Move cats','Pencil','tiny')+'</div>':''),
 btn('addCat','Add cat','Plus','tiny'))
}
function chooseReaction(event){
 const ids=['happy','angry',...catRows(true),'off'],selected=reactionId(event);
 const options=ids.map(id=>opt(id,esc(catName(id)),selected)).join('');
 const readChoice=()=>ids.find(id=>String(id)===$('reactionSelect').value);
 openbox(catEvents[event],note(catHelp[event])+field('Choose a cat',sel('cat',options,'id="reactionSelect"'))+
 '<div id="reactionPreview" class="reactionPreview"></div><div class="actions">'+btn('playReaction','Replay','RefreshCw','tiny')+btn('addCat:'+event,'Add cat','Plus','tiny')+'</div>',
 'Save reaction',()=>commit('catRule',{event,id:readChoice()}));
 const preview=()=>{
  const id=readChoice();
  $('reactionPreview').innerHTML=id==='off'?'Reaction off':'<div class="sampleToast"><span class="popCat">'+reactionFace(id)+'</span>'+catEvents[event]+'</div>';
 };
 $('reactionSelect').onchange=preview;
 $('dialogForm').querySelector('[data-do="playReaction"]').onclick=e=>{e.stopPropagation();preview()};
 preview()
}
function addCatDialog(event=''){
 const options=opt('','Page decoration',event)+Object.entries(catEvents).map(([k,v])=>opt(k,v,event)).join('');
 const content='<div class="catSource">'+
 field('Image or GIF link',inp('url','','url','id="catLink" placeholder="https://…" maxlength="2048"'))+
 '<small>Paste a direct public image address. Linked images load from the original site for everyone.</small>'+
 field('Or upload an image',inp('image','','file','id="catUpload" accept="image/png,image/gif,image/webp,image/jpeg"'))+
 '<small>PNG, JPEG, GIF or WebP up to 8 MB.</small></div><div id="catPreview" aria-live="polite" hidden></div>'+
 field('Name (optional)',inp('name','','text','placeholder="e.g. Grumpy" maxlength="32"'))+
 field('Use for',sel('event',options))+note('Reaction cats only appear for the events you choose.');
 openbox('Add cat',content,'Save cat',async d=>{
  const f=d.image,link=d.url.trim(),src=link?catLink(link):'';
  ensure(src||f?.size,'Paste an image link or choose a file.');
  ensure(previewOK,'Wait for a valid image preview before saving.');
  const id=uid(),p={id,name:d.name,event:d.event};
  if(src)await commit('catAdd',{...p,url:src});
  else await commit('catAdd',{...p,mime:f.type},me,[[id,f]])
 });
 const input=$('catLink'),file=$('catUpload'),preview=$('catPreview'),save=$('dialogForm').querySelector('[type=submit]');
 let previewOK=false,seq=0,delay;
 save.disabled=true;
 const update=async(version)=>{
  if(version!==seq||!preview.isConnected)return;
  const f=file.files[0],link=input.value.trim();
  let objectUrl;
  try{
   if(!f&&!link){preview.hidden=true;return}
   preview.hidden=false;preview.textContent='Loading preview…';
   if(f)ensure(f.size&&f.size<=8000000&&['image/jpeg','image/png','image/gif','image/webp'].includes(f.type),'Choose a supported image up to 8 MB.');
   const img=new Image();img.alt='Cat preview';img.referrerPolicy='no-referrer';
   img.src=f?(objectUrl=URL.createObjectURL(f)):catLink(link);
   try{await img.decode()}catch{throw Error('Could not load this image. Copy the image address instead of the page link, or upload the file.')}
   if(version!==seq||!preview.isConnected)return;
   ensure(img.naturalWidth&&img.naturalWidth*img.naturalHeight<=25000000,'Choose a smaller image.');
   preview.replaceChildren(img);previewOK=true;save.disabled=false
  }catch(e){if(version===seq)preview.textContent=e.message}
  finally{if(objectUrl)URL.revokeObjectURL(objectUrl)}
 };
 const refresh=()=>{
  clearTimeout(delay);previewOK=false;save.disabled=true;preview.hidden=true;
  const version=++seq;delay=setTimeout(()=>update(version),input.value?300:0)
 };
 input.oninput=()=>{file.value='';refresh()};
 file.onchange=()=>{if(file.files.length)input.value='';refresh()}
}
function catAction(a,v){
 if(!ownerAccess||!['arrangeCats','addCat','deleteCat','restoreCats','chooseReaction'].includes(a))return false;
 if(!chosen){choose();return true}
 if(a==='arrangeCats'){go(+$('catPage').value);startCatEdit()}
 if(a==='restoreCats')commit('catRestore',{});
 if(a==='chooseReaction')chooseReaction(v);
 if(a==='deleteCat'){
  const id=catRows(true).find(id=>String(id)===v);
  openbox('Delete '+catName(id)+'?',pet(id)+note('This removes the cat from every page and turns off reactions that use it.'),'Delete cat',()=>commit('catDelete',{id}))
 }
 if(a==='addCat')addCatDialog(v);
 return true
}
function placeAt(el,x,y){
 const box=el.getBoundingClientRect(),rail=catArea('rail').getBoundingClientRect();
 const area=window.innerWidth>1010&&x<rail.right?'rail':'main';
 const parent=catArea(area),rect=parent.getBoundingClientRect();
 const room=rect.height-box.height;
 const top=clampCat(y-rect.top+parent.scrollTop-box.height/2,room);
 const p={area,row:getRow(el),flip:el.classList.contains('flipped'),x:clampCat((x-rect.left-box.width/2)/Math.max(1,rect.width-box.width)),bottom:area==='main'&&top>room/2,y:Math.round(area==='main'&&top>room/2?room-top:top)};
 catEdit.data[el.dataset.slot]=p;
 positionCat(el,p)
}
function startCatEdit(){
 if(!ownerAccess||catEdit||!petsOn())return;
 document.body.classList.remove('show');
 const key=layoutKey(),data=readPositions(key),slots=anchors();
 const bar=document.createElement('div');bar.className='catTools';
 bar.setAttribute('role','toolbar');bar.setAttribute('aria-label','Move cats');
 const controls=new AbortController(),listeners={signal:controls.signal};
 catEdit={key,data,bar,controls,active:null};
 bar.innerHTML='<div><b>Move cats · '+esc(nav[page])+'</b><small>Drag a cat or select it and tap a spot.</small></div><div class="catActions">'+sel('Cat',catRows().map(id=>opt(id,esc(catName(id)),null)).join(''))+'<button type="button" data-cat="hide">Hide here</button></div><div class="catActions"><button type="button" data-cat="reset">Reset page</button><button type="button" data-cat="cancel">Cancel</button><button type="button" data-cat="save" class="primary">Save</button></div>';
 document.body.append(bar);
 const pool=[],used=new Set();
 for(const [id,slot] of Object.entries(slots)){
  if(data[id]?.hidden||!slot&&!data[id])continue;
  const original=app.querySelector('.placedCat[data-slot="'+id+'"]')||slot;
  if(!original)continue;
  const b=original.getBoundingClientRect();
  if(!b.width||(b.left<0&&id==='side'))continue;
  const row=getRow(original);
  used.add(row);pool.push({id,row,flip:original.classList.contains('flipped'),b});
 }
 // Give a page without a top perch a cat to move, even on small phones.
 if(!data.top?.hidden&&!pool.some(p=>p.id==='top'))pool.unshift({id:'top',row:catRows().find(i=>!used.has(i))??catRows()[0]});
 const picker=bar.querySelector('select');
 document.body.classList.add('arranging');
 const select=el=>{
  if(catEdit.active)catEdit.active.classList.remove('catSelected');
  catEdit.active=el;picker.value=String(getRow(el));el.classList.add('catSelected')
 };
 for(const {id,row,b,flip} of pool){
  const holder=document.createElement('div');
  holder.innerHTML=pet(row,'placedCat catHandle'+(flip?' flipped':''));
  const el=holder.firstElementChild;
  el.dataset.slot=id;el.removeAttribute('aria-hidden');el.tabIndex=0;
  el.setAttribute('role','button');el.setAttribute('aria-label','Move '+catName(row)+' cat');
  catArea('main').append(el);
  if(data[id])positionCat(el,data[id]);
  else if(b){
   placeAt(el,b.left+b.width/2,b.top+b.height/2);
   delete data[id];
  }else placeAt(el,window.innerWidth-50,95);
  el.addEventListener('focus',()=>select(el),listeners);
  el.addEventListener('keydown',e=>{
   const delta={ArrowLeft:[-1,0],ArrowRight:[1,0],ArrowUp:[0,-1],ArrowDown:[0,1]}[e.key];
   if(!delta)return;
   e.preventDefault();const r=el.getBoundingClientRect(),step=e.shiftKey?1:10;
   placeAt(el,r.left+r.width/2+step*delta[0],r.top+r.height/2+step*delta[1])
  },listeners);
 }
 let drag;
 document.addEventListener('pointerdown',e=>{
  if(bar.contains(e.target)||!e.isPrimary||e.button!==0)return;
  const el=e.target.closest('.catHandle');if(!el)return;
  e.preventDefault();select(el);
  const b=el.getBoundingClientRect();
  drag={el,id:e.pointerId,dx:b.left+b.width/2-e.clientX,dy:b.top+b.height/2-e.clientY};
  document.body.setPointerCapture(e.pointerId)
 },listeners);
 document.addEventListener('pointermove',e=>{
  if(drag&&drag.id===e.pointerId)placeAt(drag.el,e.clientX+drag.dx,e.clientY+drag.dy)
 },listeners);
 const end=e=>{if(drag?.id===e.pointerId)drag=null};
 document.addEventListener('pointerup',end,listeners);
 document.addEventListener('pointercancel',end,listeners);
 document.addEventListener('click',e=>{
  if(bar.contains(e.target))return;
  e.preventDefault();e.stopImmediatePropagation();
  if(e.target===document.body||e.target.closest('.catHandle'))return;
  if(catEdit.active)placeAt(catEdit.active,e.clientX,e.clientY);
 },{...listeners,capture:true});
 document.addEventListener('keydown',e=>{if(e.key==='Escape')finishCats('cancel')},listeners);
 picker.addEventListener('change',()=>{
  const el=catEdit.active;if(!el)return;
  const row=catRows().find(id=>String(id)===picker.value),r=el.getBoundingClientRect();
  const holder=document.createElement('div');holder.innerHTML=pet(row,'placedCat catHandle catSelected'+(el.classList.contains('flipped')?' flipped':''));
  const replacement=holder.firstElementChild;
  el.className=replacement.className;el.dataset.row=row;el.innerHTML=replacement.innerHTML;
  el.setAttribute('aria-label','Move '+catName(row)+' cat');
  placeAt(el,r.left+r.width/2,r.top+r.height/2)
 },listeners);
 bar.addEventListener('click',e=>{
  const action=e.target.closest('[data-cat]')?.dataset.cat;
  if(action==='hide'){
   const el=catEdit.active;if(!el)return;
   data[el.dataset.slot]={hidden:true};el.remove();catEdit.active=null;
   const next=app.querySelector('.catHandle');if(next)select(next);else picker.disabled=true;
  }else if(action)finishCats(action)
 },listeners);
 const first=app.querySelector('.catHandle');if(first)first.focus({preventScroll:true});else picker.disabled=true;
}
async function finishCats(action){
 if(!catEdit)return;
 const {bar,key,data,controls}=catEdit;
 controls.abort();catEdit=null;bar.remove();document.body.classList.remove('arranging');
 drawPositions(readPositions(layoutKey()));
 if(action!=='cancel'&&ownerAccess)await commit('catLayout',{key,data:action==='reset'?{}:data})
}
