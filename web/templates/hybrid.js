(()=>{
const by=id=>document.getElementById(id),body=document.body;
if(by('menu')){
 const small=matchMedia('(max-width:800px)');
 const sync=()=>by('menu').setAttribute('aria-expanded',getComputedStyle(by('side')).display!=='none');
 sync();small.addEventListener('change',sync);
 by('menu').onclick=()=>{
  if(small.matches)body.classList.toggle('mobileOpen');
  else {
   body.classList.toggle('fold');
   const form=by('prefs');
   form.elements.collapsed.checked=body.classList.contains('fold');
   const payload=new FormData(form);
   payload.set('action','sidebar');
   by('menu').disabled=true;
   fetch('/preferences/',{method:'POST',body:payload,keepalive:true}).then(r=>{
    if(r.status!==204)throw Error();
   }).catch(()=>{by('menu').textContent='Menu · unsaved'}).finally(()=>{by('menu').disabled=false});
  }
  sync();
 };
 let current=location.pathname;
 if(current==='/')current=location.search.includes('status=Completed')?'/?status=Completed':location.search?'/register/':'/';
 for(const a of by('side').querySelectorAll('a')){
  let dest=a.getAttribute('href');
  if(current===dest||(dest!=='/'&&current.startsWith(dest)))a.setAttribute('aria-current','page');
 }
}
const button=by('reveal');
if(button){
 const zone=button.parentElement;
 function show(on){zone.classList.toggle('open',on);button.setAttribute('aria-expanded',on)}
 zone.onpointerenter=e=>{if(e.pointerType==='mouse')show(true)};
 zone.onpointerleave=e=>{if(e.pointerType==='mouse')show(false)};
 button.onfocus=()=>show(true);button.onblur=()=>show(false);
 button.onclick=e=>show(e.detail===0||e.pointerType==='mouse'||!zone.classList.contains('tapped'));
 button.addEventListener('click',e=>{if(e.pointerType!=='mouse')zone.classList.toggle('tapped',zone.classList.contains('open'))});
 document.addEventListener('pointerdown',e=>{if(!zone.contains(e.target)){zone.classList.remove('tapped');show(false)}});
 button.onkeydown=e=>{if(e.key==='Escape')show(false)};
}
const dirty=new Set();
function mark(e){
 const f=e.target.form;
 if(f&&f.method==='post'&&f.id!=='prefs'&&!body.classList.contains('guest'))dirty.add(f);
}
for(const event of ['input','change'])document.addEventListener(event,mark);
document.addEventListener('submit',e=>{
 if(e.defaultPrevented)return;
 const f=e.target;
 if([...dirty].some(other=>other!==f)&&!confirm('Discard unsaved changes in another form?')){e.preventDefault();return}
 if(f.target!=='_blank')dirty.clear();
});
window.addEventListener('beforeunload',e=>{if(dirty.size){e.preventDefault();e.returnValue=true}});
})();
