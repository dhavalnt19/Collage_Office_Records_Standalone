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
 if(current==='/register/' && new URLSearchParams(location.search).get('status')==='Completed')current='/?status=Completed';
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
(()=>{
 const mode=document.querySelector('#recycleMode');
 if(mode){
   function display(recycle){
     mode.setAttribute('aria-pressed',String(recycle));
     mode.textContent=recycle?'Back to acceptance':'Select for Recycle Bin';
     for(const e of document.querySelectorAll('#archive,.recycleChoice'))e.style.display=recycle?'':'none';
     for(const e of document.querySelectorAll('#accept,input[form="accept"]'))e.style.display=recycle?'none':'';
   }
   mode.onclick=()=>{const recycle=mode.getAttribute('aria-pressed')==='true';
     if(document.querySelector(recycle?'input[form="archive"]:checked':'input[form="accept"]:checked')){
       if(!confirm('Clear the current selection?'))return;
       document.querySelectorAll('input[form="archive"],input[form="accept"]').forEach(b=>b.checked=false);
       sync();
     }
     display(!recycle);
   };
   display(false);
 }
 const all=document.querySelector('#selectPending');
 if(!all)return;
 const boxes=[...document.querySelectorAll('input[form="accept"]')], btn=document.querySelector('#approve');
 function sync(){
  const n=boxes.filter(x=>x.checked).length;
  all.disabled=!boxes.length; all.checked=n>0&&n===boxes.length;all.indeterminate=n>0&&n<boxes.length;
  btn.disabled=!n;btn.textContent='Accept selected ('+n+')';
 }
 all.onchange=()=>{boxes.forEach(b=>b.checked=all.checked);sync()};
 boxes.forEach(b=>b.onchange=sync);sync();
})();
(()=>{
 if(!document.body.classList.contains('staff'))return;
 let generation=0;
 const check=async()=>{
   const token=++generation;
   document.body.style.visibility='hidden';
   if(document.hidden)return;
   try{
     const response=await fetch('/session-state/',{cache:'no-store'});
     if(token!==generation)return;
     if(response.status===204){document.body.style.visibility='';return}
   }catch{if(token!==generation)return}
   const link=document.createElement('a');
   link.href='/login/';link.textContent='Session unavailable. Sign in again.';
   link.style.cssText='visibility:visible;position:fixed;inset:0;background:white;padding:40px;z-index:99999';
   document.body.append(link);
 };
 document.addEventListener('visibilitychange',check);
})();
