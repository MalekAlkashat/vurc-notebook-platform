let catEdit=null;
const clampCat=(v,max=1)=>Math.max(0,Math.min(v,Math.max(0,max)));
const layoutKey=()=> 'cat-layout-'+page+'-'+(window.innerWidth<=1010?'compact':'wide');
function readPositions(key){return structuredClone(state.cats?.layouts[key]||{})}
function anchors(){
 return {top:app.querySelector('.heroPet,.headerPet'),side:app.querySelector('.sidePet'),end:app.querySelector('.endPet'),extra:app.querySelector('main .coverCat,main .scorehead .pet')}
}
function catArea(area){return app.querySelector(area==='rail'?'aside':'main')}
function positionCat(el,p){
 const parent=catArea(p.area);
 if(el.parentNode!==parent)parent.append(el);
 const x=p.x*100;
 el.style.left=x+'%';el.style.translate=(-x)+'% 0';
 const y='min('+p.y+'px, max(0px, 100% - '+el.offsetHeight+'px))';
 el.style.top=p.bottom?'auto':y;
 el.style.bottom=p.bottom?y:'auto';
}
function drawPositions(data){
 app.querySelectorAll('.placedCat').forEach(el=>el.remove());
 const slots=anchors();
 for(const [key,slot] of Object.entries(slots)){
  if(slot)slot.classList.toggle('catMoved',Boolean(data[key]));
  const p=data[key];if(!p||p.hidden||!catRows().includes(p.row)||key==='extra'&&!slot)continue;
  const node=document.createElement('div');
  node.innerHTML=pet(p.row,'placedCat'+(p.flip?' flipped':''));
  const el=node.firstElementChild;el.dataset.slot=key;positionCat(el,p)
 }
}
function mountSavedCats(){
 const saved=readPositions(layoutKey());
 if(Object.keys(saved).length)drawPositions(saved)
}
if(typeof window.addEventListener==='function'){
 window.matchMedia('(max-width: 1010px)').addEventListener('change',()=>{
  if(catEdit)finishCats('cancel');
  if(petsOn()&&app.querySelector('main'))drawPositions(readPositions(layoutKey()))
 })
}
