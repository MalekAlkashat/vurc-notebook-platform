// Included only in the worker and the authenticated owner's editor.
function catLink(value){
 const message='Paste a public HTTPS image or GIF link.';
 ensure(typeof value==='string'&&value.length<=2048,message);
 let u;try{u=new URL(value)}catch{throw Error(message)}
 ensure(u.protocol==='https:'&&!u.username&&!u.password&&!u.port&&u.hostname.includes('.')&&!/(?:^|\.)localhost\.?$|\.local\.?$|^[\d.]+$/.test(u.hostname),message);
 return u.href
}
function changeCats(s,type,p){
 const set=s.cats??={hidden:[],uploads:[],layouts:{}};
 const available=()=>[0,1,2,...set.uploads.map(x=>x.id)].filter(id=>!set.hidden.includes(id));
 const rule=(event,id)=>{
  ensure(['photo','overdue','done','blocked'].includes(event)&&(['happy','angry','off'].includes(id)||available().includes(id)));
  set.rules??={};set.rules[event]=id
 };
 if(type==='catRule'){
  rule(p.event,p.id)
 }else if(type==='catAdd'){
  ensure(typeof p.id==='string'&&/^[a-f0-9]{24}$/.test(p.id)&&!available().includes(p.id));
  if(!p.url)ensure(['image/jpeg','image/png','image/webp','image/gif'].includes(p.mime));
  ensure(p.name===undefined||typeof p.name==='string'&&p.name.length<=32);
  const name=p.name?.trim()||'';
  ensure(set.uploads.length<30,'Remove a cat before adding another.');
  set.uploads.unshift({id:p.id,name,...(p.url?{url:catLink(p.url)}:{mime:p.mime}),reactionOnly:!!p.event});
  if(p.event)rule(p.event,p.id)
 }else if(type==='catDelete'){
  ensure(available().includes(p.id));
  if(typeof p.id==='number')set.hidden.push(p.id);
  else set.uploads=set.uploads.filter(x=>x.id!==p.id);
  for(const [event,id] of Object.entries(set.rules||{}))if(id===p.id)set.rules[event]='off';
  for(const layout of Object.values(set.layouts))for(const [key,pos] of Object.entries(layout))if(pos.row===p.id)delete layout[key]
 }else if(type==='catRestore'){
  set.hidden=[]
 }else{
  ensure(type==='catLayout'&&typeof p.key==='string'&&/^cat-layout-([0-9]|1[0-2])-(compact|wide)$/.test(p.key));
  const layout={};
  for(const [k,pos] of Object.entries(p.data)){
   ensure(['top','side','end','extra'].includes(k));
   if(pos.hidden===true){layout[k]={hidden:true};continue}
   const {row,x,y,bottom,area,flip}=pos;
   ensure(available().includes(row)&&Number.isFinite(x)&&x>=0&&x<=1&&Number.isFinite(y)&&y>=0&&y<=1000000&&typeof bottom==='boolean'&&['main','rail'].includes(area));
   layout[k]={row,x,y,bottom,area,flip:!!flip}
  }
  set.layouts[p.key]=layout
 }
 s.rev++;return s
}
