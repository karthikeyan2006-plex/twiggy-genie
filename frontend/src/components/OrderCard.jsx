import {useEffect,useState} from 'react';
import {Check,Clock,Package,ChefHat,Bike,MapPin} from 'lucide-react';
import {api,trackEvents,errText} from '../services/api';
const statuses=['PLACED','ACCEPTED','PREPARING','OUT_FOR_DELIVERY','DELIVERED'];
const labels=['Order placed','Accepted','Preparing','Out for delivery','Delivered'];
const icons=[Package,Check,ChefHat,Bike,MapPin];
export default function OrderCard({initial,onError,onUpdate}){
 const [order,setOrder]=useState(initial);useEffect(()=>{setOrder(initial)},[initial.id,initial.status])
 useEffect(()=>{if(['DELIVERED','CANCELLED'].includes(order.status))return;const ctrl=new AbortController();trackEvents(order.id,(type,d)=>{if(type==='status'){setOrder(d);onUpdate?.(d)}},ctrl.signal).catch(()=>{if(!ctrl.signal.aborted)onError?.('Live tracking disconnected. Refresh the order history.');});return()=>ctrl.abort()},[order.id,order.status]);
 const cancel=async()=>{try{const d=await api.cancel(order.id);setOrder(d);onUpdate?.(d)}catch(e){onError?.(errText(e))}};
 return <div className="order-card"><div className="order-head"><div><span className="eyebrow">ORDER #{order.id.slice(0,8).toUpperCase()}</span><h3>{order.status==='CANCELLED'?'Order cancelled':labels[statuses.indexOf(order.status)]}</h3></div><span className="tag"><Clock size={14}/> {order.eta_minutes} min est.</span></div>
 {order.status!=='CANCELLED'&&<div className="timeline">{statuses.map((s,i)=>{const Icon=icons[i],done=i<=statuses.indexOf(order.status);return <div className={'timeline-step '+(done?'done':'')} key={s}><span><Icon size={15}/></span><div>{labels[i]}</div></div>})}</div>}
 <div className="order-items">{order.items?.map(i=><p key={i.id}>{i.quantity} × {i.name}<strong>₹{i.line_total}</strong></p>)}<p className="order-total">Total<strong>₹{order.total}</strong></p></div>
 {['PLACED','ACCEPTED','PREPARING'].includes(order.status)&&<button className="secondary" onClick={cancel}>Cancel order</button>}<p className="muted small">Demo delivery status simulator · no payment is collected.</p></div>
}
