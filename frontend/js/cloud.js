import { apiBase } from '../config.js';
import { edit } from './editor.js';
import { $, esc, show, btn, message } from './common.js';
const config = await fetch(new URL('../auth.json', import.meta.url)).then(r=>r.ok?r.json():null).catch(()=>null);
const enabled = !!(config?.clientId && /^[a-z0-9-]+\.auth\.[a-z0-9-]+\.amazoncognito\.com$/.test(config?.domain || ''));
const redirect = location.origin + '/';
const base = enabled ? 'https://' + config.domain : '';
const key = 'virundhombal-oauth';
const tokenKey = key + '-session';
let token = null;
try { if(enabled) token = JSON.parse(sessionStorage.getItem(tokenKey)||'null'); } catch {}
function clearToken(){token=null;sessionStorage.removeItem(tokenKey);$('cloudAccount').textContent='Sign in / Register';}
function validToken(){return token && Date.now()<token.expires;}

const b64 = bytes => btoa(String.fromCharCode(...bytes)).replace(/\+/g,'-').replace(/\//g,'_').replace(/=+$/,'');
const random = () => b64(crypto.getRandomValues(new Uint8Array(32)));
async function login(){
 clearToken();
 const verifier=random(), state=random();
 sessionStorage.setItem(key,JSON.stringify({verifier,state}));
 const challenge=b64(new Uint8Array(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(verifier))));
 location.assign(base+'/oauth2/authorize?'+new URLSearchParams({client_id:config.clientId,response_type:'code',redirect_uri:redirect,scope:'openid email',state,code_challenge:challenge,code_challenge_method:'S256'}));
}
async function callback(){
 const q=new URLSearchParams(location.search);
 if(!q.has('code')&&!q.has('error'))return;
 history.replaceState(null,'',redirect);
 const saved=JSON.parse(sessionStorage.getItem(key)||'null');sessionStorage.removeItem(key);
 if(!saved||q.get('state')!==saved.state||!q.has('code'))throw Error('Sign-in cancelled or invalid. Please try again.');
 const r=await fetch(base+'/oauth2/token',{method:'POST',headers:{'Content-Type':'application/x-www-form-urlencoded'},body:new URLSearchParams({grant_type:'authorization_code',client_id:config.clientId,code:q.get('code'),redirect_uri:redirect,code_verifier:saved.verifier})});
 if(!r.ok)throw Error('Sign-in failed. Please try again.');
 const data=await r.json();if(!data.access_token || !Number.isFinite(data.expires_in))throw Error('Invalid sign-in response');token={access:data.access_token,expires:Date.now()+data.expires_in*1000};sessionStorage.setItem(tokenKey,JSON.stringify(token));
}
async function request(method,path='',entry){
 if(!validToken()){clearToken();throw Error('Please sign in again.');}
 const r=await fetch(apiBase+'/me/recipes'+path,{method,headers:{Authorization:'Bearer '+token.access,...(entry?{'Content-Type':'application/json'}:{})},...(entry?{body:JSON.stringify(entry)}:{})});
 if(r.status===401){clearToken();throw Error('Session expired. Please sign in again.');}
 const data=await r.json();if(!r.ok||!data.success)throw Error(data.error?.message||'Cloud request failed');return data.data;
}
export async function initCloud(getLocal, importLocal){
 if(!enabled)return;
 const button=$('cloudAccount');button.hidden=false;
 try{await callback();}catch(e){message(e.message);}
 if(!validToken())clearToken();
 button.textContent=validToken()?'My private cookbook':'Sign in / Register';
 async function open(){
  if(!validToken())return login();
  const entries=await request('GET');
  show('Private cloud cookbook',`<button data-cloud="new" class="green">New private recipe</button><p>Cloud recipes are private to your account. Import a copy to this device only when you want to cook it.</p>${entries.map((e,i)=>`<div class="line spread wrap"><b>${esc(e.recipe.name)}</b><button data-cloud="edit" data-i="${i}">Edit</button><button data-cloud="import" data-i="${i}">Use local copy</button><button data-cloud="delete" data-i="${i}">Delete cloud copy</button></div>`).join('')||'<p>No cloud recipes yet.</p>'}<h3>Save device recipe to cloud</h3>${getLocal().map((e,i)=>`<div class="line spread"><span>${esc(e.recipe.name)}</span><button data-cloud="save" data-i="${i}">Save to cloud</button></div>`).join('')}<button data-cloud="logout">Sign out</button>`);
  const dialog=$('modal');
  dialog.querySelectorAll('[data-cloud]').forEach(b=>b.onclick=async()=>{try{
   const i=Number(b.dataset.i), action=b.dataset.cloud;
   if(action==='logout'){clearToken();dialog.close();location.assign(base+'/logout?'+new URLSearchParams({client_id:config.clientId,logout_uri:redirect}));return;}
   if(action==='new'||action==='edit'){edit(action==='edit'?entries[i]:null,false,async entry=>{await request(action==='edit'?'PUT':'POST',action==='edit'?'/'+encodeURIComponent(entries[i].cloud_id):'',entry);await open();});return;}
   if(action==='import'){if(confirm('Save a device-local copy visible to anyone using this browser?')){importLocal(entries[i]);dialog.close();}return;}
   if(action==='delete'){if(confirm('Delete this cloud recipe?'))await request('DELETE','/'+encodeURIComponent(entries[i].cloud_id));}
   if(action==='save'){const entry=getLocal()[i];const existing=entries.find(e=>e.recipe.id===entry.recipe.id);await request(existing?'PUT':'POST',existing?'/'+encodeURIComponent(existing.cloud_id):'',entry);}
   await open();
  }catch(e){message(e.message);}});
 }
 button.onclick=()=>open().catch(e=>message(e.message));
}
