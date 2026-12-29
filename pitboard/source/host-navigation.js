function hostNavigation() {
 const aside=document.querySelector('aside');
 if(!aside)return;
 const links=document.createElement('div');
 links.className='host-links';
 const archive=document.createElement('a');
 archive.href='/notebook';archive.textContent=ownerAccess?'Publishing & notebook archive':'Notebook archive';
 links.append(archive);
 const logout=document.createElement('button');
 logout.type='button';logout.className='tiny';logout.textContent='Sign out';
 logout.onclick=async()=>{
  try{await api('admin/logout',{method:'POST',headers:{'Content-Type':'application/json'},body:'{}'});location.assign('/');}
  catch(error){tip(error.message);}
 };
 links.append(logout);aside.append(links);
}
