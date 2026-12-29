// Only the browser that saved the entry celebrates it. Sync never replays popups.
const reactionDefaults={photo:'happy',overdue:'angry',done:'off',blocked:'off'};
const reactionId=event=>state.cats?.rules?.[event]??reactionDefaults[event];
function reactionFace(id){
 if(id==='happy'||id==='angry')return '<span class="catFace '+id+'" aria-hidden="true"></span>';
 return catRows(true).includes(id)?pet(id,'reactionPet'):''
}
function savedReaction(type,p,previous,next){
 const photo=(type==='log'||type==='file')&&p.files?.some(f=>f.image)||type==='portrait'&&p.photo;
 if(photo&&reactionId('photo')!=='off')return 'photo';
 if(type==='sharedDuty'&&p.done)return 'done';
 if(type!=='log'&&type!=='status')return '';
 const id=type==='log'?p.task:p.id;
 const before=previous.tasks.find(t=>t.id===id),after=next.tasks.find(t=>t.id===id);
 if(!after||!before||before.status===after.status)return '';
 return after.status===3?'done':after.status===2?'blocked':''
}
function popReaction(event){
 const face=reactionFace(reactionId(event));
 if(!face)return;
 const toast=$('toast');
 toast.insertAdjacentHTML('afterbegin','<span class="popCat" aria-hidden="true">'+face+'</span>')
}
function overdueFace(){
 const face=reactionFace(reactionId('overdue'));
 return face?'<span class="lateCat">'+face+'</span>':''
}
function remindOverdue(){
 if(!chosen||!online||reactionId('overdue')==='off'||modal.open)return;
 const count=state.tasks.filter(t=>owned(t,me)&&!t.confirmed&&late(t)).length+(isVol(me)?0:myChecks().filter(late).length);
 const key='late-notice-'+me;
 if(!count||getLocal(key)===today())return;
 setLocal(key,today());
 tip(count+' overdue '+(count===1?'task':'tasks'));popReaction('overdue')
}
// If an external host stops serving an image, keep reaction feedback usable.
document.addEventListener('error',e=>{
 const el=e.target;if(el.tagName!=='IMG'||!el.closest('.customPet'))return;
 const frame=el.closest('.customPet');
 const id=frame.closest('.lateCat')?'angry':frame.closest('.popCat')?'happy':null;
 if(id)frame.outerHTML=reactionFace(id);
 else{el.remove();frame.classList.add('unavailableCat');frame.textContent='Image unavailable'}
},true);
