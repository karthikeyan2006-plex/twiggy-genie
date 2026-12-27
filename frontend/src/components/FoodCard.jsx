import {Clock,Star,Plus,Leaf,Flame,UtensilsCrossed} from 'lucide-react';
const colors=['#e8edd9','#f5e4d4','#efe6dc','#e6e9dd'];
export function FoodCard({dish,onAdd,onMenu,index=0,disabled=false}){
 return <article className="food-card"><div className="food-meta"><div className={'diet-mark '+(dish.veg_type==='veg'?'veg':dish.veg_type==='egg'?'egg':'nonveg')}><span/></div><span>{dish.jain_friendly?'Jain-friendly':dish.veg_type==='veg'?'Vegetarian':dish.veg_type==='egg'?'Egg':'Non-veg'}</span><span className="food-rating"><Star size={13} fill="currentColor"/> {dish.rating}</span></div>
 <div className="food-body"><div className="food-icon" style={{background:colors[index%4]}}>{dish.veg_type==='veg'?<Leaf size={24}/>:<UtensilsCrossed size={24}/>}</div><div><h3>{dish.name}</h3>{onMenu?<button className="restaurant-name" onClick={()=>onMenu(dish.restaurant_id)}>{dish.restaurant_name}</button>:<p className="restaurant-name">{dish.restaurant_name}</p>}</div></div>
 <div className="food-details"><span><Clock size={14}/> {dish.eta_minutes} min</span><span><Flame size={14}/> {dish.spice_level}/5</span></div>
 {!!dish.allergens?.length&&<div className="allergen-label">Contains {dish.allergens.join(', ').replaceAll('_',' ')}</div>}
 <div className="food-bottom"><strong>₹{dish.price}</strong><button className="add-btn" disabled={disabled||dish.eligible===false} onClick={()=>onAdd(dish)}><Plus size={16}/> Add</button></div></article>
}
