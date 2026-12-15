(() => {
 'use strict';
 const input=document.getElementById('m-phone-block');
 if(!input)return;
 const box=input.closest('.m-phone-block');
 const label=box?.querySelector('.m-phone-block-text');
 let busy=false;
 const paint=()=>{
  input.setAttribute('aria-checked',String(input.checked));
  box?.classList.toggle('on',input.checked);
  if(box)box.title='手机上报拦截：'+(input.checked?'已启用':'已关闭');
 };
 async function load(){
  try{
   const response=await fetch(L.url('admin','myos','phone_block'),{credentials:'same-origin',cache:'no-store'});
   if(!response.ok)return;
   const data=await response.json();
   input.checked=!!data.enabled;
   paint();
  }catch(_){}
 }
 input.addEventListener('change',async()=>{
  if(busy)return;
  const want=input.checked?1:0,previous=!want;
  busy=true;input.disabled=true;box?.classList.add('busy');
  const old=label?label.textContent:'';
  if(label)label.textContent=want?'部署中…':'回滚中…';
  try{
   const response=await fetch(L.url('admin','myos','phone_block_set'),{
    method:'POST',credentials:'same-origin',
    headers:{'Content-Type':'application/x-www-form-urlencoded'},
    body:new URLSearchParams({token:L.env.token,set:String(want)})
   });
   let data=null;
   try{data=await response.json();}catch(_){}
   if(!response.ok||!data||data.error)throw new Error((data&&data.error)||('HTTP '+response.status));
   input.checked=!!data.enabled;
  }catch(error){
   input.checked=previous;
   window.alert((want?'启用':'关闭')+'手机上报拦截失败：'+error.message);
  }finally{
   busy=false;input.disabled=false;box?.classList.remove('busy');
   if(label)label.textContent=old;
   paint();
  }
 });
 paint();
 load();
})();
