import{s as t,i as e,_ as s,r as i,t as a,a7 as n,W as o,ap as r,T as d,aq as l,ar as c,as as h,at as _,au as u,av as m,aw as p,ax as g,ay as f,az as b,ag as v,aA as $,al as y,am as w,an as k,m as x,V as z,$ as S,q as I,y as E,J as j,a0 as T,aB as O,Z as F,aC as N,ai as C,aD as M,A as Z,B as L,a9 as q,a2 as A,aE as D,aF as H,aG as R,aH as W,aI as B,aJ as U,aK as V,aL as J,aM as G,aN as K,aO as P,aP as Q,aQ as X,aR as Y,aS as tt,aT as et,aU as st,aV as it,aW as at,aX as nt,aY as ot,aZ as rt,a_ as dt,S as lt,l as ct,a$ as ht,b0 as _t,b1 as ut,a as mt,b2 as pt,b3 as gt,b4 as ft,a1 as bt,b5 as vt,n as $t,b6 as yt,b7 as wt,b8 as kt,b9 as xt,ba as zt,bb as St,bc as It,bd as Et,be as jt,bf as Tt,bg as Ot,bh as Ft,bi as Nt,e as Ct,b as Mt}from"../dreame-control.js";import{b as Zt,t as Lt,m as qt,i as At}from"./automation-build-C3SzkK70.js";let Dt=class extends n{constructor(){super(...arguments),this._mode="all",this._rooms=o,this._changed=!1,this._pending=new Map,this._listOpen=!1}connectedCallback(){super.connectedCallback(),this._listOpen=!1}disconnectedCallback(){super.disconnectedCallback(),window.clearTimeout(this._timer)}_expect(t,e){this._pending.set(t,{task:e,until:Date.now()+r}),this.requestUpdate(),window.clearTimeout(this._timer),this._timer=window.setTimeout(()=>this.requestUpdate(),r+50)}_tasks(){const t=d(this.vacuum);return t&&l(t,this._pending,Date.now())}_selection(){return void 0!==this._roomsFloor&&this._roomsFloor===this.model?.floorId?this._rooms:o}get editing(){return!!this._draft}isDirty(){return!!this._draft&&this._changed}_locked(t){return!!t?.rooms.length&&!!this.model&&t.mapId!==this.model.floorId}mapState(){return!this._draft||"rooms"!==this._mode||this._locked(this._draft)?c:{shapes:[],selected:this._selection(),hideRestrictions:!1}}onMapTap(t){if(!this._draft||"rooms"!==this._mode||!t.room||this._locked(this._draft))return;const e=new Set(this._selection());e.has(t.room)?e.delete(t.room):e.add(t.room),this._rooms=e,this._roomsFloor=this.model?.floorId,this._changed=!0}_notify(){this.dispatchEvent(new CustomEvent("robot-editing",{detail:{editing:this.editing}}))}_edit(t){this._message=void 0,this._draft=t?{...t,days:[...t.days],rooms:[...t.rooms]}:h(u(this.entity("select","suction_level")?.state),_(this.entity("select","water_volume")?.state??this.vacuum?.attributes.water_volume)),this._mode=this._draft.rooms.length?"rooms":"all",this._rooms=new Set(this._draft.rooms),this._roomsFloor=this._draft.rooms.length?this._draft.mapId:this.model?.floorId,this._changed=!1,this._notify()}_close(){this._draft=void 0,this._rooms=o,this._changed=!1,this._notify()}_patch(t){this._draft&&(this._draft={...this._draft,...t},this._changed=!0)}async _save(){const t=this._draft;if(!t||!this.hass||!this.device)return;const e=this._locked(t),s={...t,rooms:e?t.rooms:"rooms"===this._mode?[...this._selection()]:[],mapId:e?t.mapId:"rooms"===this._mode?this.model?.floorId??t.mapId:0};let i;await this._act(async()=>{i=(await m(this.hass,this.device,s))?.id},this.t("robot_schedule_saved"))&&(i&&this._expect(i,{...s,id:i,invalid:!1}),this._close())}async _toggle(t){t.id&&await this._act(()=>p(this.hass,this.device,t.id,!t.enabled))&&this._expect(t.id,{...t,enabled:!t.enabled})}async _delete(t){t.id&&confirm(this.t("delete_schedule_confirm"))&&await this._act(()=>g(this.hass,this.device,t.id),this.t("robot_schedule_deleted"))&&(this._expect(t.id,null),this._close())}_suctionLabel(t){const e=f[t],s=this.entity("select","suction_level");return e?s?this.format(s,e):e:`#${t}`}_waterSelect(){const t=this.entity("select","water_volume"),e=Array.isArray(t?.attributes.options)?t.attributes.options:[];if(t&&!t.attributes.restored)return b.every(t=>e.includes(t))||!v(t)?t:void 0}_summary(t){const e=$(this.hass),s=t.once?this.t("once"):7===t.days.length?this.t("every_day"):t.days.map(t=>e[t]).join(", "),i=this._locked(t),a=t.rooms.length?t.rooms.map(t=>(i?void 0:this.model?.rooms.find(e=>e.id===t)?.name)??`#${t}`).join(", "):this.t("mode_all");return[s,a,this._suctionLabel(t.suction),i?this.t("robot_schedule_other_map"):"",t.invalid?this.t("robot_schedule_invalid"):"",t.enabled||y(this.hass)?"":this.t("robot_schedule_off")].filter(Boolean).join(" · ")}_renderList(t){const e=y(this.hass),s=this._listOpen;return x`
      ${w(this.t("robot_schedules"),t.length,this.t("robot_schedules_desc"),s,"dc-robot-schedules-list",()=>this._listOpen=!s)}
      ${k(s,"dc-robot-schedules-list",this._renderTasks(t,e))}
    `}_renderTasks(t,e){return x`
      ${t.length?x`<div class="list">
            ${t.map(t=>x`<div class="item">
                ${e?S(t.enabled,()=>!this._busy&&this._toggle(t),`${t.time} · ${this._summary(t)}`):z}
                <div class="grow">
                  <div class="title">${t.time}</div>
                  <div class="sub">${this._summary(t)}</div>
                </div>
                ${e?x`<button class="icon-button" title=${this.t("edit")} aria-label=${this.t("label_value",{label:this.t("edit"),value:t.time})} @click=${()=>this._edit(t)}>
                      ${I(E)}
                    </button>`:z}
              </div>`)}
          </div>`:x`<div class="hint center">${this.t("no_robot_schedule")}</div>`}
      ${e?x`<button class="btn outline" @click=${()=>this._edit()}>${I(j,18)} ${this.t("new_robot_schedule")}</button>`:z}
    `}_renderEditor(t){const e=$(this.hass),s=this._locked(t),i=this.entity("select","suction_level"),a=this._waterSelect(),n=this.vacuum?.attributes.timezone;return x`
      <input type="time" aria-label=${this.t("schedule_time")} .value=${t.time} @change=${t=>this._patch({time:t.target.value})} />
      ${"string"==typeof n&&n&&n!==this.hass?.config?.time_zone?x`<div class="hint">${this.t("robot_time_zone",{zone:n})}</div>`:z}
      ${T(z,this.t("repeat"),[{value:!1,label:this.t("weekly")},{value:!0,label:this.t("once")}],t.once,t=>this._patch({once:t}))}
      ${t.invalid?x`<div class="message">${this.t("robot_schedule_invalid")}</div>`:z}
      ${t.once?z:O(e,t.days,this.t("weekly"),t=>this._patch({days:t}))}
      ${s?x`<div class="hint">${this._summary(t)}</div>
            <div class="message">${this.t("schedule_locked_other_map")}</div>`:x`${T(z,this.t("what"),[{value:"all",label:this.t("mode_all")},{value:"rooms",label:this.t("mode_rooms")}],this._mode,t=>{this._mode=t,this._changed=!0})}
          ${"rooms"===this._mode?x`<div class="hint">${this._selection().size?this.t("rooms_selected",{count:this._selection().size}):this.t("select_rooms")}</div>
                ${F(this.model?.rooms??[],this._selection(),this.t("mode_rooms"),t=>this.onMapTap(t))}`:z}`}
      ${T(I(N,18),this.t("suction"),f.map((t,e)=>({value:e,label:i?this.format(i,t):t})),t.suction,t=>this._patch({suction:t}))}
      ${a?T(I(M,18),C(a,this.device),b.map((t,e)=>({value:e+1,label:this.format(a,t)})),t.water,t=>this._patch({water:t})):z}
      <div class="actions">
        <button
          class="btn primary big"
          ?disabled=${this._busy||!/^\d\d:\d\d$/.test(t.time)||!t.once&&!t.days.length||!s&&"rooms"===this._mode&&!this._selection().size}
          @click=${this._save}
        >
          ${this.t("save")}
        </button>
        <button class="btn" @click=${()=>this._close()}>${this.t("cancel")}</button>
      </div>
      ${t.id?x`<div class="actions">
            <button class="btn danger" ?disabled=${this._busy} @click=${()=>this._delete(t)}>${I(Z,18)} ${this.t("delete")}</button>
          </div>`:z}
    `}render(){const t=this._tasks();return t||this._draft?x`<div class="block">
      ${this._draft?x`<h3 class="block-title">${this.t(this._draft.id?"edit_robot_schedule":"new_robot_schedule")}</h3>
            ${this._renderEditor(this._draft)}`:this._renderList(t??[])}
      ${L(this._message)}
    </div>`:z}};Dt.styles=[t,e`
      :host {
        display: contents;
      }
    `],s([i()],Dt.prototype,"_draft",void 0),s([i()],Dt.prototype,"_mode",void 0),s([i()],Dt.prototype,"_rooms",void 0),s([i()],Dt.prototype,"_listOpen",void 0),Dt=s([a("dc-robot-schedules")],Dt);const Ht=(t,e,s)=>H(e,s)?x`<div class="hint">${t.t("extra_off")}</div>`:z,Rt=(t,e,s)=>{const i=q(s).map(t=>t.name),a=new Set(i.map(A)),n=e.namedZones.filter(t=>!a.has(A(t))),o=new Set(e.namedZones.map(A)),r=e.namedZones.length>=D;return x`<div class="hint">${t.t("select_named_zones")}</div>
    <div class="actions" role="group" aria-label=${t.t("mode_named_zones")}>
      ${[...i,...n].map(s=>{const i=o.has(A(s));return x`<button class="btn ${i?"primary":"outline"}" aria-pressed=${i?"true":"false"} ?disabled=${!i&&r} @click=${()=>(s=>t.patch({namedZones:o.has(A(s))?e.namedZones.filter(t=>A(t)!==A(s)):[...e.namedZones,s]}))(s)}>${s}</button>`})}
    </div>
    ${n.map(e=>x`<div class="message">${t.t("named_zone_missing",{zone:e})}</div>`)}`},Wt=t=>null==t?[]:Array.isArray(t)?t:[t],Bt=t=>"string"==typeof t&&/^\d{2}:\d{2}(:\d{2})?$/.test(t)?t.slice(0,5):String(t),Ut=t=>{if(null!=t){if("number"==typeof t||"string"==typeof t&&/^[-+]?\d+(\.\d+)?$/.test(t.trim()))return Math.round(Number(t)/60);if("string"==typeof t){const e=t.trim().startsWith("-")?-1:1,s=t.trim().replace(/^[-+]/,"").split(":").map(Number);if(s.some(t=>!Number.isFinite(t)))return;const[i=0,a=0,n=0]=s;return e*Math.round(60*i+a+n/60)}if("object"==typeof t){const e=t;return Math.round(1440*Number(e.days??0)+60*Number(e.hours??0)+Number(e.minutes??0)+Number(e.seconds??0)/60)}}},Vt=(t,e,s)=>{const i=Ut(s);return i?`${e} (${i<0?"-":"+"}${t.t("minutes_short",{count:Math.abs(i)})})`:e},Jt=(t,e)=>Wt(e).map(e=>t.name(String(e))).join(", "),Gt=(t,e,s)=>Wt(s).map(s=>t.state(String(Wt(e)[0]??""),String(s))).join(" / "),Kt=(t,e,s)=>{const i=Ut(s.for);return i?t.t("desc_for",{text:e,duration:t.t("minutes_short",{count:i})}):e},Pt=(t,e)=>Wt(e).map(e=>t.dayNames[P.indexOf(String(e))]??String(e)).join(", "),Qt=(t,e,s)=>{const i=Wt(s.target?.entity_id);return i.length?`${e} (${Jt(t,i)})`:e},Xt=(t,e)=>t.t("sunset"===e?"desc_sunset":"desc_sunrise");function Yt(t,e){const s=t?.trigger??t?.platform;switch(s){case"time":{const s=e.t("desc_at",{times:Wt(t.at).map(t=>((t,e)=>e?.entity_id?Vt(t,t.name(String(e.entity_id)),e.offset):Bt(e))(e,t)).join(", ")});return t.weekday?`${s} (${Pt(e,t.weekday)})`:s}case"state":return Kt(e,null!=t.to?e.t("desc_trigger_state",{entity:Jt(e,t.entity_id),state:Gt(e,t.entity_id,t.to)}):e.t("desc_trigger_changes",{entity:Jt(e,t.entity_id)}),t);case"numeric_state":{const s=Jt(e,t.entity_id),i=null!=t.above&&null!=t.below?e.t("desc_trigger_between",{entity:s,above:t.above,below:t.below}):null!=t.above?e.t("desc_trigger_above",{entity:s,value:t.above}):e.t("desc_trigger_below",{entity:s,value:t.below});return Kt(e,i,t)}case"template":return Kt(e,null!==K(t.value_template)?e.t("desc_trigger_away"):e.t("desc_trigger_template"),t);case"sun":return Vt(e,e.t("desc_trigger_sun",{event:Xt(e,t.event)}),t.offset);case"zone":return e.t("leave"===t.event?"desc_trigger_zone_leave":"desc_trigger_zone_enter",{entity:Jt(e,t.entity_id),zone:e.name(String(t.zone))});case"homeassistant":return e.t("shutdown"===t.event?"desc_trigger_ha_stop":"desc_trigger_ha_start");default:return e.t("desc_trigger_other",{type:Qt(e,String(s??"?"),t??{})})}}function te(t,e){if("string"==typeof t)return e.t("desc_cond_template");const s=String(t?.alias??"");if(/^dc:if:workday:/.test(s))return e.t("desc_cond_workday",{entity:e.name(String(t.entity_id))});if(/^dc:if:calendar:/.test(s))return e.t("desc_cond_calendar",{entity:e.name(String(t.entity_id))});if("dc:not_today"===s)return e.t("cond_not_today");if("dc:map"===s)return e.t("desc_cond_map");switch(t?.condition){case"state":{const s=Jt(e,t.entity_id);return Kt(e,e.t("desc_cond_state",{entity:s,state:Gt(e,t.entity_id,t.state)}),t)}case"numeric_state":{const s=Jt(e,t.entity_id);return null!=t.above&&null!=t.below?e.t("desc_cond_between",{entity:s,above:t.above,below:t.below}):null!=t.above?e.t("desc_cond_above",{entity:s,value:t.above}):e.t("desc_cond_below",{entity:s,value:t.below})}case"time":{const s=[];return null==t.after&&null==t.before||s.push(null!=t.after&&null!=t.before?e.t("desc_cond_time_between",{after:Bt(t.after),before:Bt(t.before)}):null!=t.after?e.t("desc_cond_time_after",{time:Bt(t.after)}):e.t("desc_cond_time_before",{time:Bt(t.before)})),null!=t.weekday&&s.push(Pt(e,t.weekday)),s.join(", ")||e.t("desc_cond_other",{type:"time"})}case"sun":{const s=[];return t.after&&s.push(e.t("desc_cond_sun_after",{event:Xt(e,t.after)})),t.before&&s.push(e.t("desc_cond_sun_before",{event:Xt(e,t.before)})),s.join(", ")||e.t("desc_cond_other",{type:"sun"})}case"zone":return e.t("desc_cond_zone",{entity:Jt(e,t.entity_id),zone:e.name(String(t.zone))});case"template":return null!==K(t.value_template)?e.t("cond_away"):e.t("desc_cond_template");case"not":{const s=Wt(t.conditions);return 1===s.length&&"state"===s[0]?.condition&&null!=s[0].entity_id?e.t("desc_cond_state_not",{entity:Jt(e,s[0].entity_id),state:Gt(e,s[0].entity_id,s[0].state)}):e.t("desc_cond_not",{text:s.map(t=>te(t,e)).join(` ${e.t("desc_or")} `)})}case"or":return`(${Wt(t.conditions).map(t=>te(t,e)).join(` ${e.t("desc_or")} `)})`;case"and":return`(${Wt(t.conditions).map(t=>te(t,e)).join(` ${e.t("desc_and")} `)})`;default:return e.t("desc_cond_other",{type:Qt(e,String(t?.condition??"?"),t??{})})}}function ee(t,e){if(!t)return"";const s=t=>t&&!1!==t.enabled,i=Wt(t.triggers??t.trigger).filter(s),a=Wt(t.conditions??t.condition).filter(s),n=[];return i.length&&n.push(e.t("desc_triggers",{list:i.map(t=>Yt(t,e)).join(` ${e.t("desc_or")} `)})),a.length&&n.push(e.t("desc_conditions",{list:a.map(t=>te(t,e)).join(` ${e.t("desc_and")} `)})),n.join(" · ")}const se=(t,e)=>String(t.states[e]?.attributes.friendly_name??e),ie=(t,e)=>Object.values(t.states).filter(e).map(e=>({id:e.entity_id,name:se(t,e.entity_id)})).sort((t,e)=>t.name.localeCompare(e.name)),ae={all:"light.…",numeric:"sensor.…",calendar:"calendar.…",workday:"binary_sensor.…"},ne={all:()=>!0,numeric:t=>null!=t.attributes.unit_of_measurement||""!==t.state&&Number.isFinite(Number(t.state)),calendar:t=>t.entity_id.startsWith("calendar."),workday:t=>t.entity_id.startsWith("binary_sensor.")&&Array.isArray(t.attributes.workdays)},oe=(t,e,s)=>x`<datalist id=${e}>
    ${((t,e)=>{const s=t.states[e],i=e.split(".")[0],a=Array.isArray(s?.attributes.options)?s.attributes.options.filter(t=>"string"==typeof t):[];return[...new Set([...a,...{binary_sensor:["on","off"],switch:["on","off"],light:["on","off"],input_boolean:["on","off"],fan:["on","off"],person:["home","not_home"],device_tracker:["home","not_home"],alarm_control_panel:["disarmed","armed_home","armed_away","armed_night","armed_vacation","triggered"],cover:["open","closed"],lock:["locked","unlocked"],media_player:["playing","paused","idle","off"],vacuum:["docked","cleaning","returning","idle","paused","error"],calendar:["on","off"]}[i]??[],...s?[s.state]:[]])].filter(t=>t&&"unavailable"!==t&&"unknown"!==t)})(t.hass,s).map(e=>x`<option value=${e}>${t.hass.states[s]?t.format(t.hass.states[s],e):e}</option>`)}
  </datalist>`,re=(t,e)=>x`<label class="field"><span>${t}</span>${e}</label>`,de=(t,e,s,i)=>x`<input
    type="text"
    list="${t.uid}-${e}"
    autocomplete="off"
    spellcheck="false"
    placeholder=${ae[e]??"light.…"}
    .value=${s}
    @change=${t=>i(t.target.value.trim())}
  />`,le=(t,e,s)=>x`<input
    type="number"
    step="any"
    min=${s??z}
    .value=${null===t?"":String(t)}
    @change=${t=>{const s=t.target.value.trim();e(""!==s&&Number.isFinite(Number(s))?Number(s):null)}}
  />`,ce=(t,e)=>le(t,t=>e(null===t?0:Math.max(0,Math.round(t))),0),he=(t,e)=>x`<input type="time" .value=${t} @change=${t=>e(t.target.value)} />`,_e=(t,e,s,i,a,n,o)=>x`<div class="extra ${i?"":"invalid"}" role="group" aria-label=${e}>
    <div class="extra-head">
      <span>${e}</span>
      <button class="icon-button" title=${t.t("delete")} aria-label=${t.t("label_value",{label:t.t("delete"),value:`${e} ${s+1}`})} @click=${o}>
        ${I(G,18)}
      </button>
    </div>
    ${a?x`<div class="hint">${t.t("extra_off")}</div>`:z}
    <div class="extra-body">${n}</div>
    ${i?z:x`<div class="hint warn">${t.t("extra_incomplete")}</div>`}
  </div>`,ue=t=>{const e=t.hass;return{t:t.t,name:t=>String(e?.states[t]?.attributes.friendly_name??t),state:(s,i)=>e?.states[s]?t.format(e.states[s],i):i,dayNames:$(e)}},me=(t,e)=>{const s=ue(t);return[...e.timeEnabled&&e.extraTimes.length?[t.t("desc_at",{times:e.extraTimes.join(", ")})]:[],...et(e.triggers,e.presenceEntities??[]).filter(t=>!1!==t.enabled).map(t=>Yt(t,s)),...st(e.conditions).filter(t=>!1!==t.enabled).map(t=>te(t,s))]};function pe(t,e){const{t:s,model:i}=t,a=$(t.hass),n=7===e.days.length?s("every_day"):e.days.map(t=>a[t]).join(", "),o=Q(e.mapId,i,t.floors),r=X(e)&&null!=o&&!!i&&o!==i.floorId,d=r?s("schedule_other_map"):"",l="rooms"===e.mode?e.rooms.map(t=>(r?void 0:i?.rooms.find(e=>e.id===t)?.name)??`#${t}`).join(", "):"zone"===e.mode?s("zones_count",{count:e.zones.length}):"named"===e.mode?e.namedZones.join(", "):s("mode_all"),c=t=>!H(e,t),h=Object.keys(e.settings).filter(t=>c(U+t)).length+(e.suction&&c("dc:suction")?1:0),_=!r&&Y(e)&&i?tt(i):void 0;return[n,l,[!!_&&(_.length!==e.rooms.length||_.some(t=>!e.rooms.includes(t)))?s("schedule_rooms_outdated"):"",e.repeats>1?s("passes_count",{count:e.repeats}):"",h?s("settings_count",{count:h}):"","skip"===e.presence&&c("dc:away")?s("cond_away"):"wait"===e.presence&&c("dc:wait_away")?s("cond_wait"):"",e.notToday&&c("dc:not_today")?s("cond_not_today"):"",d,...me(t,e)].filter(Boolean).join(" · ")].filter(Boolean).join(" · ")}function ge(t,e){const s=e?ee({triggers:e.triggers,conditions:e.conditions},ue(t)):"";return s?t.t("added_in_ha",{list:s}):""}const fe=t=>null===t.presenceEntities&&t.triggers.some(t=>"away"===t.kind),be=t=>({hass:t.hass,t:t.t,format:t.format,uid:"dc-sched"}),ve=(t,e,s)=>{const i=ue(t);return(e??[]).map(e=>x`<div class="hint foreign">${t.t("added_in_ha",{list:s(e,i)})}${!1===e.enabled?` · ${t.t("extra_off")}`:""}</div>`)};function $e(t,e,s){const{t:i,patch:a}=t,n=be(t),o=it(t.hass);return x`
    ${((t,e)=>{const s=new Set(e.map(t=>"state"===t.kind?"all":t.kind));return Object.entries(ne).filter(([t])=>s.has(t)).map(([e,s])=>x`<datalist id="${t.uid}-${e}">${ie(t.hass,s).map(t=>x`<option value=${t.id}>${t.name}</option>`)}</datalist>`)})(n,[...e.triggers,...e.conditions])}
    <input type="text" placeholder=${i("schedule_name")} aria-label=${i("schedule_name")} .value=${e.name} @input=${t=>a({name:t.target.value})} />
    <div class="group">${i("triggers_title")}</div>
    ${e.triggers.length||!e.timeEnabled?x`<label class="check">${S(e.timeEnabled,()=>a({timeEnabled:!e.timeEnabled}),i("fixed_time"))} ${i("fixed_time")}</label>`:z}
    ${e.timeEnabled?x`<div class="actions times">
          <input type="time" aria-label=${i("schedule_time")} .value=${e.time} @change=${t=>a({time:t.target.value})} />
          ${e.extraTimes.map((t,s)=>x`<span class="extra-time">
              <input
                type="time"
                aria-label=${i("schedule_time")}
                .value=${t}
                @change=${t=>a({extraTimes:e.extraTimes.map((e,i)=>i===s?t.target.value:e)})}
              />
              <button
                class="icon-button"
                title=${i("delete")}
                aria-label=${i("label_value",{label:i("delete"),value:t})}
                @click=${()=>a({extraTimes:e.extraTimes.filter((t,e)=>e!==s)})}
              >
                ${I(G,16)}
              </button>
            </span>`)}
        </div>`:z}
    ${o?x`<div class="hint">${i("schedule_time_server",{zone:o})}</div>`:z}
    ${O($(t.hass),e.days,i("days"),t=>a({days:t}))}
    ${e.triggers.length&&e.days.length<7?x`<div class="hint">${i("days_condition_hint")}</div>`:z}
    ${e.triggers.map((t,s)=>((t,e,s,i,a)=>{const n=t.t(`trigger_kind_${e.kind}`);if("away"===e.kind)return _e(t,n,s,i,e.off,x`${re(t.t("field_after_minutes"),ce(e.minutes,t=>a({...e,minutes:t})))}
        <div class="hint">${t.t("trigger_away_hint")}</div>`,()=>a(null));const o=`${t.uid}-tstate-${s}`;return _e(t,n,s,i,e.off,x`${re(t.t("field_entity"),de(t,"all",e.entity,t=>a({...e,entity:t})))}
      ${re(t.t("field_to"),x`<input type="text" list=${o} autocomplete="off" .value=${e.to} @change=${t=>a({...e,to:t.target.value.trim()})} />`)}
      ${oe(t,o,e.entity)}
      ${re(t.t("field_for_minutes"),ce(e.minutes,t=>a({...e,minutes:t})))}`,()=>a(null))})(n,t,s,at(t),t=>a({triggers:t?e.triggers.map((e,i)=>i===s?t:e):e.triggers.filter((t,e)=>e!==s)})))}
    ${ve(t,s?.triggers,Yt)}
    ${e.timeEnabled||e.triggers.length?z:x`<div class="message">${i("no_trigger")}</div>`}
    ${fe(e)?x`<div class="message">${i("away_custom_presence")}</div>`:z}
  `}function ye(t,e,s,i){const{t:a,patch:n}=t,o=be(t);return x`
    <div class="group">${a("conditions_title")}</div>
    ${T(z,a("presence"),[{value:"any",label:a("presence_any")},{value:"skip",label:a("presence_skip")},{value:"wait",label:a("presence_wait")}],e.presence,t=>{const s=ot(e,t,i);s&&n(s)})}
    ${"any"===e.presence?z:Ht(t,e,"wait"===e.presence?"dc:wait_away":"dc:away")}
    ${"any"!==e.presence||e.triggers.some(t=>"away"===t.kind)?((t,e)=>{const s=t.hass,i=e.presenceEntities;if(null===i)return x`<div class="presence">
      <div class="hint">${t.t("presence_custom")}</div>
      <button class="btn" @click=${()=>t.patch({presenceEntities:[]})}>${t.t("presence_reset")}</button>
    </div>`;const a=V(s,i),n=J(s).filter(t=>!i.includes(t.id)),o=t=>String(s.states[t]?.attributes.friendly_name??t);return x`<div class="presence">
    <div class="hint">${t.t(i.length?"presence_basis_entities":"presence_basis_zone")}</div>
    <div class="hint now">${a.length?t.t("presence_now_present",{names:a.join(", ")}):t.t("presence_now_empty")}</div>
    ${i.length?x`<div class="chips">
          ${i.map(e=>x`<span class="chip">
              ${o(e)}
              <button
                class="icon-button"
                title=${t.t("delete")}
                aria-label=${t.t("label_value",{label:t.t("delete"),value:o(e)})}
                @click=${()=>t.patch({presenceEntities:i.filter(t=>t!==e)})}
              >
                ${I(G,16)}
              </button>
            </span>`)}
        </div>`:z}
    ${n.length?x`<select
          aria-label=${t.t("presence_add")}
          @change=${e=>{const s=e.target;s.value&&t.patch({presenceEntities:[...i,s.value]}),s.value=""}}
        >
          <option value="" selected>${t.t(i.length?"presence_add":"presence_choose")}</option>
          ${n.map(t=>x`<option value=${t.id}>${t.name} (${t.id})</option>`)}
        </select>`:z}
  </div>`})(t,e):z}
    ${"wait"===e.presence?x`<label class="check">
          ${a("wait_up_to")}
          <select @change=${t=>n({waitHours:Number(t.target.value)})}>
            ${[...new Set([1,2,3,4,6,8,12,e.waitHours])].sort((t,e)=>t-e).map(t=>x`<option value=${t} ?selected=${e.waitHours===t}>${a("hours_short",{count:t})}</option>`)}
          </select>
        </label>`:z}
    ${t.device?.entities.sensor?.cleaning_history?x`<label class="check">${S(e.notToday,()=>n({notToday:!e.notToday}),a("not_today"))} ${a("not_today")}</label>
          ${e.notToday?Ht(t,e,"dc:not_today"):z}`:z}
    ${e.conditions.map((t,s)=>((t,e,s,i,a)=>{const n=t.t(`cond_kind_${e.kind}`),o=()=>a(null);switch(e.kind){case"state":{const r=`${t.uid}-cstate-${s}`;return _e(t,n,s,i,e.off,x`${re(t.t("field_entity"),de(t,"all",e.entity,t=>a({...e,entity:t})))}
          <div class="inline">
            <select
              aria-label=${t.t("field_operator")}
              .value=${e.not?"ne":"eq"}
              @change=${t=>a({...e,not:"ne"===t.target.value})}
            >
              <option value="eq">=</option>
              <option value="ne">≠</option>
            </select>
            ${re(t.t("field_state"),x`<input type="text" list=${r} autocomplete="off" .value=${e.state} @change=${t=>a({...e,state:t.target.value.trim()})} />`)}
          </div>
          ${oe(t,r,e.entity)}`,o)}case"numeric":return _e(t,n,s,i,e.off,x`${re(t.t("field_entity"),de(t,"numeric",e.entity,t=>a({...e,entity:t})))}
          <div class="inline">
            ${re(t.t("field_above"),le(e.above,t=>a({...e,above:t})))}
            ${re(t.t("field_below"),le(e.below,t=>a({...e,below:t})))}
          </div>`,o);case"time":return _e(t,n,s,i,e.off,x`<div class="inline">
          ${re(t.t("field_after"),he(e.after,t=>a({...e,after:t})))}
          ${re(t.t("field_before"),he(e.before,t=>a({...e,before:t})))}
        </div>`,o);case"workday":case"calendar":{const r=e.kind,d=!ie(t.hass,ne[r]).length;return _e(t,n,s,i,e.off,x`${re(t.t("field_entity"),de(t,r,e.entity,t=>a({...e,entity:t})))}
          ${d?x`<div class="hint">${t.t("workday"===r?"no_workday_sensor":"no_calendar")}</div>`:z}`,o)}}})(o,t,s,nt(t),t=>n({conditions:t?e.conditions.map((e,i)=>i===s?t:e):e.conditions.filter((t,e)=>e!==s)})))}
    ${ve(t,s?.conditions,te)}
  `}const we=[t,e`
    .presence {
      display: flex;
      flex-direction: column;
      gap: 6px;
    }
    .presence .now {
      font-style: italic;
    }
    .chips {
      display: flex;
      flex-wrap: wrap;
      gap: 6px;
    }
    .chip {
      display: inline-flex;
      align-items: center;
      gap: 2px;
      padding: 2px 2px 2px 10px;
      border-radius: 16px;
      font-size: 13px;
      background: rgba(3, 169, 244, 0.14);
      background: color-mix(in srgb, var(--primary-color) 14%, transparent);
    }
    .presence select {
      max-width: 100%;
    }
    .extra {
      display: flex;
      flex-direction: column;
      gap: 8px;
      padding: 10px 12px;
      border-radius: 10px;
      border: 1px solid var(--divider-color);
    }
    .extra.invalid {
      border-color: var(--warning-color, #ffa600);
    }
    .extra-head {
      display: flex;
      align-items: center;
      justify-content: space-between;
      font-weight: 500;
    }
    .extra-body {
      display: flex;
      flex-direction: column;
      gap: 8px;
    }
    .field {
      display: flex;
      flex-direction: column;
      gap: 4px;
      font-size: 13px;
      color: var(--secondary-text-color);
      min-width: 0;
      flex: 1;
    }
    .field input,
    .field select {
      color: var(--primary-text-color);
    }
    .inline {
      display: flex;
      gap: 8px;
      align-items: flex-end;
    }
    .inline > input {
      flex: 1;
      min-width: 0;
    }
    .times {
      align-items: center;
      flex-wrap: wrap;
    }
    .extra-time {
      display: inline-flex;
      align-items: center;
    }
    .hint.warn {
      color: var(--warning-color, #ffa600);
    }
    details.settings {
      display: flex;
      flex-direction: column;
      gap: 8px;
    }
    details.settings > summary {
      cursor: pointer;
      font-weight: 500;
      padding: 4px 0;
    }
    details.settings[open] > summary {
      margin-bottom: 8px;
    }
    details.settings > :not(summary) + :not(summary) {
      margin-top: 8px;
    }
  `],ke=[["timeEnabled","time","extraTimes","triggers"],["mode","rooms","zones","namedZones","repeats","mapId"],["presence","presenceEntities","waitHours"]],xe=(t,e)=>JSON.stringify(t??null)===JSON.stringify(e??null),ze=(t,e,s)=>xe(t,e)?"theirs":xe(t,s)||xe(e,s)?"mine":"conflict",Se=(t,e,s)=>{const i={...s,settings:{...s.settings}};for(const a of(t=>{const e=Object.keys(t).filter(t=>"settings"!==t&&!ke.some(e=>e.includes(t)));return[...ke,...e.map(t=>[t])]})(t)){const n=t=>a.map(e=>t[e]),o=ze(n(t),n(e),n(s));if("conflict"===o)return;if("mine"===o)for(const t of a)Object.assign(i,{[t]:e[t]})}for(const a of Object.keys({...t.settings,...e.settings})){const n=ze(t.settings[a],e.settings[a],s.settings[a]);if("conflict"===n)return;"theirs"!==n&&(a in e.settings?i.settings[a]=e.settings[a]:delete i.settings[a])}return i},Ie=[],Ee=t=>5===t.length?`${t}:00`:t;let je=class extends n{constructor(){super(...arguments),this._zones=Ie,this._rooms=o,this._settingsOpen=!1,this._robotEditing=!1,this._listOpen=!1,this._onSchedulesChanged=()=>{this.hass&&this.device&&this._reload()},this.consoleLook=!1,this._changed=!1,this._listFailed=!1,this._reloadSeq=0}connectedCallback(){super.connectedCallback(),this._listOpen=!1,this._loadedFor=void 0,this.requestUpdate(),window.addEventListener(rt,this._onSchedulesChanged)}disconnectedCallback(){super.disconnectedCallback(),window.removeEventListener(rt,this._onSchedulesChanged)}willUpdate(t){super.willUpdate?.(t),this.hass&&this.device&&this._loadedFor!==this.device.entry_id&&(this._itemsFor!==this.device.entry_id&&(this._items=void 0),this._loadedFor=this._itemsFor=this.device.entry_id,this._reload());const e=this.model?.floorId;t.has("model")&&void 0!==e&&(void 0!==this._mapId&&e!==this._mapId&&null==this._draft?.schedule.mapId&&(this._rooms=o,this._zones=Ie),this._mapId=e)}_openDraftInHa(t){this.isDirty()&&!confirm(this.t("unsaved_confirm"))||dt(t)}isDirty(){return!!this._draft&&this._changed||this._robotEditing&&!!this._robot?.isDirty()}_enabled(t){const e=this.hass?.states[t.entityId];return e?"on"===e.state:t.enabled}async _reload(){const t=++this._reloadSeq;try{const e=await lt(this.hass,this.device);t===this._reloadSeq&&(this._items=e,this._listFailed=!1)}catch(e){if(t!==this._reloadSeq)return;this._items=[],this._listFailed=!0,this._message={text:this.t("error_prefix",{error:ct(e,this.hass)}),error:!0}}}get _floors(){return ht(this.vacuum)}_selectedFloor(){const t=Number(this.vacuum?.attributes.selected_map_id);return Number.isFinite(t)&&null!=this.vacuum?.attributes.selected_map_id?t:this.model?.floorId}_locked(t){const e=t?Q(t.mapId,this.model,this._floors):null;return!!t&&X(t)&&null!=e&&void 0!==this.model?.floorId&&e!==this.model.floorId}mapState(){if(this._robotEditing&&this._robot)return this._robot.mapState();if(this._locked(this._draft?.schedule))return{shapes:Ie,selected:o,hideRestrictions:!1};const t=this._draft?.schedule.mode;return"rooms"===t?{shapes:Ie,selected:this._rooms,hideRestrictions:!1}:"zone"===t?{shapes:this._zones,selected:o,hideRestrictions:!1}:{shapes:Ie,selected:o,hideRestrictions:!1}}onMapTap(t){if(this._robotEditing)return void this._robot?.onMapTap(t);if("rooms"!==this._draft?.schedule.mode||!t.room||this._locked(this._draft.schedule))return;const e=new Set(this._rooms);e.has(t.room)?e.delete(t.room):e.add(t.room),this._rooms=e,this._changed=!0}onShapeChange(t){this._locked(this._draft?.schedule)||(this._zones=this._zones.map(e=>e.id===t.id?t:e),this._changed=!0)}onShapeDelete(t){this._locked(this._draft?.schedule)||(this._zones=this._zones.filter(e=>e.id!==t.id),this._changed=!0)}_edit(t){this._message=void 0;const e=t?.simple??t?.editable?.schedule,s=e?{...e,name:this._editableName(e),days:[...e.days],extraTimes:[...e.extraTimes],triggers:e.triggers.map(t=>({...t})),conditions:e.conditions.map(t=>({...t}))}:_t();this._draft={schedule:s,source:t,id:t?.id??ut(),foreign:t?.editable?.foreign,opening:{}},this._settingsOpen=Object.keys(s.settings).length>0,this._changed=!1,this._rooms=new Set(s.rooms),this._zones=s.zones.map(t=>({id:mt(),kind:"rect",style:"zone",points:t.slice(0,4)}))}_defaultWhen(t){return t.timeEnabled?t.time:`· ${this.t(`trigger_kind_${t.triggers[0]?.kind??"time"}`)}`}_editableName(t){const e=[pt(this.device,this.t("robot_name")),this.t("robot_name")];return gt(t,e)?e.some(e=>t.name===ft(e,this._defaultWhen(t)))?"":t.name:""}_passRooms(t){const e=tt(this.model);return e.length?e:t.rooms}_close(t=this._draft?.opening){return!(!this._draft||this._draft.opening!==t)&&(this._draft=void 0,this._changed=!1,this._zones=Ie,this._rooms=o,!0)}_editorCtx(){return{hass:this.hass,device:this.device,t:(t,e)=>this.t(t,e),format:(t,e)=>this.format(t,e),entity:(t,e)=>this.entity(t,e),patch:t=>this._patch(t)}}_patch(t){this._draft&&(this._draft={...this._draft,schedule:{...this._draft.schedule,...t}},this._changed=!0)}_addZone(){if(!this.mapView||this._zones.length>=D)return;const[t,e]=this.mapView.centerMm(),s=300*this._zones.length;this._zones=[...this._zones,bt(t+s,e-s,vt,"zone")],this._changed=!0}_edited(t){return{...t,rooms:"rooms"===t.mode?[...this._rooms]:t.rooms,zones:"zone"===t.mode?this._zones.map($t):t.zones}}_configOf(t,e,s,i,a){const n=this._locked(t)?{...t,mapId:Q(t.mapId,this.model,this._floors)}:{...t,rooms:"rooms"===t.mode?t.rooms:Y(t)?this._passRooms(t):[],zones:"zone"===t.mode?t.zones:[],namedZones:"named"===t.mode?t.namedZones:[],mapId:X(t)?this.model?.floorId??t.mapId:null},o=[n.time,...n.extraTimes].sort();n.time=o[0],n.extraTimes=o.slice(1);const r=Zt(n,Lt(e,s),i,ft(pt(e,this.t("robot_name")),this._defaultWhen(n)));return qt(a,r,null===n.presenceEntities)}_merged(t,e,s){const i=t=>t&&{...t,name:this._editableName(t)},a=t=>i(Ft(t)??Nt(t)?.schedule),n=a(s),o=!!t.sent&&xe(a(t.sent),n)?n:i(t.source?.simple??t.source?.editable?.schedule);return o&&n&&Se(o,e,n)}async _save(t=!1){const e=this.device,s=e&&yt(e);if(!(this._draft&&this.hass&&e&&s))return;const{id:i,source:a,opening:n}=this._draft,o=this.model?.floorId;let r;if(a&&!await this._act(async()=>r=await wt(this.hass,i)))return;await this.updateComplete;const d=this._draft;if(d?.opening!==n)return;const l=this._locked(d.schedule);if(!this._canSave(d.schedule,l))return void(this.model?.floorId!==o&&(this._message={text:this.t("error_other_map"),error:!0}));let c=this._edited(d.schedule);if(a&&!r&&!confirm(this.t("schedule_gone_confirm")))return;if(r&&(c=this._merged(d,c,r)),!c)return await this._reload(),void(this._message={text:this.t("schedule_changed_elsewhere"),error:!0});const h=this._configOf(c,e,s,i,r??a?.config);let _;d.sent=h;if(await this._act(async()=>{_=await kt(this.hass,h,()=>this.hass)},this.t("saved_automation"))){xt();if(this._close(n)&&t&&"string"==typeof h.id&&(!_||_===zt))return void dt(h.id);if(await this._reload(),_){const t=_===zt?this.t("automation_not_found_yet"):_;this._message={text:this.t("category_not_applied",{error:t}),error:!0}}}}async _toggle(t){await this._act(()=>this.hass.callService("automation",this._enabled(t)?"turn_off":"turn_on",{entity_id:t.entityId})),xt(),await this._reload()}async _delete(t){if(!t.id||!confirm(this.t("delete_schedule_confirm")))return!1;const e=await this._act(()=>St(this.hass,t.id));return e&&xt(),await this._reload(),e}async _run(t){if(!t.simple&&!confirm(this.t("run_advanced_confirm",{name:t.name})))return;const e=t.simple??t.editable?.schedule,s=e&&X(e)?Q(e.mapId,this.model,this._floors):null,i=this._selectedFloor();null==s||void 0===i||s===i?await this._act(()=>this.hass.callService("automation","trigger",{entity_id:t.entityId,skip_condition:!0}),"wait"!==e?.presence||H(e,"dc:wait_away")?this.t("schedule_started"):this.t("schedule_started_wait",{hours:e.waitHours})):this._message={text:this.t("schedule_run_other_map"),error:!0}}_summaryCtx(){return{hass:this.hass,t:(t,e)=>this.t(t,e),format:(t,e)=>this.format(t,e),model:this.model,floors:this._floors}}_renderItem(t){const e=t.simple??t.editable?.schedule,s=y(this.hass),i=this._summaryCtx(),a=It(t.config)?this.t("schedule_recheck_outdated"):"";return x`<div class="item">
      ${S(this._enabled(t),()=>this._toggle(t),t.name)}
      <div class="grow">
        <div class="title">${e?.timeEnabled?`${e.time} · `:""}${t.name}</div>
        <div class="sub">${e?[pe(i,e),ge(i,t.editable?.foreign),a].filter(Boolean).join(" · "):function(t,e){const s=ee(e.config,ue(t));return s?`${t.t("custom_short")} · ${s}`:t.t("advanced_automation")}(i,t)}</div>
      </div>
      <button class="icon-button" title=${this.t("run_now")} aria-label=${this.t("label_value",{label:this.t("run_now"),value:t.name})} @click=${()=>this._run(t)}>${I(Et)}</button>
      ${s?e?x`<button class="icon-button" title=${this.t("edit")} aria-label=${this.t("label_value",{label:this.t("edit"),value:t.name})} @click=${()=>this._edit(t)}>${I(E)}</button>`:t.id?x`<button class="icon-button" title=${this.t("open_in_ha")} aria-label=${this.t("label_value",{label:this.t("open_in_ha"),value:t.name})} @click=${()=>dt(t.id)}>${I(jt)}</button>`:z:z}
    </div>`}_renderList(){const t=this._items,e=this._listOpen;return x`
      ${w(this.t("ha_schedules"),this._listFailed?void 0:t?.length,this.t("ha_schedules_desc"),e,"dc-ha-schedules",()=>this._listOpen=!e)}
      ${k(e,"dc-ha-schedules",x`${void 0===t?x`<div class="hint center">…</div>`:t.length?x`<div class="list">${t.map(t=>this._renderItem(t))}</div>`:x`<div class="hint center">${this.t("no_schedule")}</div>`}
          ${y(this.hass)?x`<button class="btn outline" @click=${()=>this._edit()}>${I(j,18)} ${this.t("new_schedule")}</button>`:x`<div class="hint">${this.t("admin_only_schedules")}</div>`}
          <div class="hint"><em>${this.t("schedules_hint_automations")}</em></div>`)}
    `}_canSave(t,e){return!this._busy&&(t.timeEnabled?(s=[t.time,...t.extraTimes]).every(At)&&new Set(s.map(Ee)).size===s.length:t.triggers.length>0)&&t.triggers.every(at)&&t.conditions.every(nt)&&!fe(t)&&t.days.length>0&&("rooms"!==t.mode||this._rooms.size>0)&&("zone"!==t.mode||this._zones.length>0)&&("named"!==t.mode||t.namedZones.length>0)&&(!Y(t)||(e?t.rooms:this._passRooms(t)).length>0);var s}_renderMoreInHa(t,e,s){return x`<button class="btn outline" ?disabled=${!this._canSave(e,s)} @click=${()=>this._save(!0)}>
      ${I(jt,18)} ${t}
    </button>`}_renderEditor(t){const e=t.schedule,s=this.entity("select","suction_level"),i=W(s,e.suction),a=this._locked(e),n=this._editorCtx();return x`
      ${$e(n,e,t.foreign)}
      ${a?x`<div class="hint">${pe(this._summaryCtx(),this._edited(e))}</div>
            <div class="message">${this.t("schedule_locked_other_map")}</div>`:T(z,this.t("what"),[{value:"all",label:this.t("mode_all")},{value:"rooms",label:this.t("mode_rooms")},{value:"zone",label:this.t("mode_zone")},...q(this.localFloor).length||"named"===e.mode?[{value:"named",label:this.t("mode_named_zones")}]:[]],e.mode,t=>t!==e.mode&&this._patch({mode:t,rooms:[]}))}
      ${"rooms"!==e.mode||a?z:x`<div class="hint">${this._rooms.size?this.t("rooms_selected",{count:this._rooms.size}):this.t("select_rooms")}</div>
            ${F(this.model?.rooms??[],this._rooms,this.t("mode_rooms"),t=>this.onMapTap(t))}`}
      ${"zone"!==e.mode||a?z:x`<button class="btn outline" ?disabled=${this._zones.length>=D} @click=${this._addZone}>${I(j,18)} ${this.t("add_zone")}</button>`}
      ${"named"!==e.mode||a?z:Rt(n,e,this.localFloor)}
      ${Tt(I(Ot,18),this.t("passes"),e.repeats,t=>this._patch({repeats:t}))}
      ${Y(e)&&!a?x`<div class="hint">${this.t("passes_all_rooms")}</div>`:z}
      ${i.length?T(I(N,18),this.t("suction"),[{value:null,label:this.t("unchanged")},...i.map(t=>({value:t,label:s?this.format(s,t):t}))],e.suction,t=>this._patch({suction:t})):z}
      ${e.suction?Ht(n,e,"dc:suction"):z}
      ${((t,e,s)=>{const i=t.t("keep_setting"),a=(s,i)=>{const a={...e.settings};null===i?delete a[s]:a[s]=i,t.patch({settings:a})},n=s=>s in e.settings?Ht(t,e,U+s):z,o=[...R.map(s=>{const o=t.entity("select",s),r=e.settings[s],d=W(o,"string"==typeof r?r:void 0);return!o&&void 0===r||d.length<2&&void 0===r?z:x`${T(z,o?C(o,t.device):s,[{value:null,label:i},...d.map(e=>({value:e,label:o?t.format(o,e):e}))],"string"==typeof r?r:null,t=>a(s,t))}${n(s)}`}),...B.map(s=>{const o=t.entity("switch",s),r=e.settings[s];return o||void 0!==r?x`${T(z,o?C(o,t.device):s,[{value:null,label:i},{value:!0,label:o?t.format(o,"on"):"on"},{value:!1,label:o?t.format(o,"off"):"off"}],"boolean"==typeof r?r:null,t=>a(s,t))}${n(s)}`:z})].filter(t=>t!==z);return o.length?x`<details class="settings" ?open=${s}>
    <summary>${t.t("schedule_settings")}</summary>
    <div class="hint">${t.t("schedule_settings_hint")}</div>
    ${o}
  </details>`:z})(n,e,this._settingsOpen)}
      ${ye(n,e,t.foreign,t.source?.simple??t.source?.editable?.schedule)}
      ${this._renderMoreInHa(this.t("more_settings"),e,a)}
      <div class="hint">${this.t("more_in_ha_hint")}</div>
      <div class="actions">
        <button class="btn primary big" ?disabled=${!this._canSave(e,a)} @click=${()=>this._save()}>
          ${this.t("save")}
        </button>
        <button class="btn" @click=${()=>this._close()}>${this.t("cancel")}</button>
      </div>
      ${t.source?.id?x`<div class="actions">
            <button class="btn" @click=${()=>this._openDraftInHa(t.source.id)}>${I(jt,18)} ${this.t("open_in_ha")}</button>
            <button class="btn danger" @click=${()=>this._delete(t.source).then(e=>e&&this._close(t.opening))}>${I(Z,18)} ${this.t("delete")}</button>
          </div>`:z}
    `}render(){return x`<div class="block" ?hidden=${this._robotEditing}>
        ${this._draft?this._renderEditor(this._draft):this._renderList()}
        ${L(this._message)}
      </div>
      ${this._draft?z:x`<dc-robot-schedules
            ?console=${this.consoleLook}
            .hass=${this.hass}
            .device=${this.device}
            .model=${this.model}
            .mapView=${this.mapView}
            @robot-editing=${t=>this._robotEditing=t.detail.editing}
          ></dc-robot-schedules>`}`}};je.styles=we,s([i()],je.prototype,"_items",void 0),s([i()],je.prototype,"_draft",void 0),s([i()],je.prototype,"_zones",void 0),s([i()],je.prototype,"_rooms",void 0),s([i()],je.prototype,"_robotEditing",void 0),s([i()],je.prototype,"_listOpen",void 0),s([Ct("dc-robot-schedules")],je.prototype,"_robot",void 0),s([Mt({type:Boolean,attribute:"console"})],je.prototype,"consoleLook",void 0),s([i()],je.prototype,"_listFailed",void 0),je=s([a("dc-schedules-section")],je);export{je as DcSchedulesSection};
