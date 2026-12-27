import axios from 'axios';
const base=import.meta.env.VITE_API_URL||'';
let token=sessionStorage.getItem('twiggy_token')||'';
export function setToken(v){token=v;if(v)sessionStorage.setItem('twiggy_token',v);else sessionStorage.removeItem('twiggy_token')}
export const hasToken=()=>!!token;
const client=axios.create({baseURL:base});
client.interceptors.request.use(c=>{if(token)c.headers.Authorization='Bearer '+token;return c});
export function errText(e){const s=e.response?.data?.detail;return typeof s==='string'?s:Array.isArray(s)?s.map(x=>x.msg).join(', '):e.message||'Something went wrong'}
export const api={
 login:b=>client.post('/api/auth/login',b).then(r=>r.data),
 register:b=>client.post('/api/auth/register',b).then(r=>r.data),
 guest:b=>client.post('/api/eval/token',b).then(r=>r.data),
 profile:()=>client.get('/api/profile').then(r=>r.data),
 updateProfile:b=>client.put('/api/profile',b).then(r=>r.data),
 search:b=>client.post('/api/restaurants/search',b).then(r=>r.data),
 menu:id=>client.get('/api/restaurants/'+id+'/menu').then(r=>r.data),
 cart:()=>client.get('/api/cart').then(r=>r.data),
 add:b=>client.post('/api/cart/items',b).then(r=>r.data),
 clear:()=>client.delete('/api/cart').then(r=>r.data),
 preview:()=>client.post('/api/orders/preview').then(r=>r.data),
 dismiss:id=>client.delete('/api/orders/preview/'+id).then(r=>r.data),
 resetMemory:()=>client.delete('/api/chat/memory').then(r=>r.data),
 place:(id)=>client.post('/api/orders/place',{confirmation_id:id,confirmed:true}).then(r=>r.data),
 orders:()=>client.get('/api/orders').then(r=>r.data),
 order:id=>client.get('/api/orders/'+id).then(r=>r.data),
 cancel:id=>client.post('/api/orders/'+id+'/cancel').then(r=>r.data),
};
async function readEvents(path,options,fn){
 const res=await fetch(base+path,{...options,headers:{'Authorization':'Bearer '+token,'Content-Type':'application/json',...options.headers}});
 if(!res.ok){let b;try{b=await res.json()}catch{} throw new Error(typeof b?.detail==='string'?b.detail:'Request failed ('+res.status+')')}
 const reader=res.body.getReader(),dec=new TextDecoder();let buffer='';
 try{while(true){const {done,value}=await reader.read();if(done)break;buffer+=dec.decode(value,{stream:true});let i;
  while((i=buffer.indexOf('\n\n'))>=0){const raw=buffer.slice(0,i);buffer=buffer.slice(i+2);const name=raw.match(/^event: (.*)$/m),data=raw.match(/^data: (.*)$/m);if(name&&data)fn(name[1],JSON.parse(data[1]))}
 }}finally{reader.releaseLock()}
}
export const streamChat=(message,fn)=>readEvents('/api/chat/stream',{method:'POST',body:JSON.stringify({message})},fn);
export const trackEvents=(id,fn,signal)=>readEvents('/api/orders/'+id+'/events',{signal},fn);
