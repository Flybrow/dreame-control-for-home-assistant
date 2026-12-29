import{s as t,i as e,_ as s,r as i,c as n,a4 as a,T as o,am as r,ad as d,an as l,ai as c,aj as h,ak as _,o as u,S as m,X as p,t as g,y as f,J as v,Y as b,ao as $,W as y,ap as w,af as k,aq as x,A as z,B as S,a6 as E,$ as I,ar as j,as as T,at as O,au as N,av as C,aw as F,ax as M,ay as Z,az as q,aA as A,a as D,Z as L,aB as H,n as B,aC as R,aD as W,aE as U,aF as V,aG as J,e as G,b as P}from"../dreame-control.js";import{i as X,S as Y,p as K,a as Q,e as tt,b as et,c as st,d as it,u as nt,f as at,g as ot,h as rt,t as dt,j as lt,k as ct,m as ht,o as _t,l as ut,n as mt,q as pt,r as gt,v as ft,w as vt,x as bt,y as $t,z as yt,A as wt,O as kt,B as xt,C as zt,D as St,E as Et}from"./automation-store-B8_fgYfp.js";import{b as It,t as jt,m as Tt,i as Ot}from"./automation-build-Eyg0M9dO.js";import{P as Nt,r as Ct,w as Ft,n as Mt,a as Zt,s as qt,b as At,t as Dt,d as Lt,S as Ht,W as Bt}from"./robot-schedules-Hx0AV7Yj.js";let Rt=class extends a{constructor(){super(...arguments),this._mode="all",this._rooms=o,this._changed=!1,this._pending=new Map,this._listOpen=!1}connectedCallback(){super.connectedCallback(),this._listOpen=!1}disconnectedCallback(){super.disconnectedCallback(),window.clearTimeout(this._timer)}_expect(t,e){this._pending.set(t,{task:e,until:Date.now()+Nt}),this.requestUpdate(),window.clearTimeout(this._timer),this._timer=window.setTimeout(()=>this.requestUpdate(),Nt+50)}_tasks(){const t=Ct(this.vacuum);return t&&Ft(t,this._pending,Date.now())}_selection(){return void 0!==this._roomsFloor&&this._roomsFloor===this.model?.floorId?this._rooms:o}get editing(){return!!this._draft}isDirty(){return!!this._draft&&this._changed}_locked(t){return!!t?.rooms.length&&!!this.model&&t.mapId!==this.model.floorId}mapState(){return!this._draft||"rooms"!==this._mode||this._locked(this._draft)?r:{shapes:[],selected:this._selection(),hideRestrictions:!1}}onMapTap(t){if(!this._draft||"rooms"!==this._mode||!t.room||this._locked(this._draft))return;const e=new Set(this._selection());e.has(t.room)?e.delete(t.room):e.add(t.room),this._rooms=e,this._roomsFloor=this.model?.floorId,this._changed=!0}_notify(){this.dispatchEvent(new CustomEvent("robot-editing",{detail:{editing:this.editing}}))}_edit(t){this._message=void 0,this._draft=t?{...t,days:[...t.days],rooms:[...t.rooms]}:Mt(qt(this.entity("select","suction_level")?.state),Zt(this.entity("select","water_volume")?.state??this.vacuum?.attributes.water_volume)),this._mode=this._draft.rooms.length?"rooms":"all",this._rooms=new Set(this._draft.rooms),this._roomsFloor=this._draft.rooms.length?this._draft.mapId:this.model?.floorId,this._changed=!1,this._notify()}_close(){this._draft=void 0,this._rooms=o,this._changed=!1,this._notify()}_patch(t){this._draft&&(this._draft={...this._draft,...t},this._changed=!0)}async _save(){const t=this._draft;if(!t||!this.hass||!this.device)return;const e=this._locked(t),s={...t,rooms:e?t.rooms:"rooms"===this._mode?[...this._selection()]:[],mapId:e?t.mapId:"rooms"===this._mode?this.model?.floorId??t.mapId:0};let i;await this._act(async()=>{i=(await At(this.hass,this.device,s))?.id},this.t("robot_schedule_saved"))&&(i&&this._expect(i,{...s,id:i,invalid:!1}),this._close())}async _toggle(t){t.id&&await this._act(()=>Dt(this.hass,this.device,t.id,!t.enabled))&&this._expect(t.id,{...t,enabled:!t.enabled})}async _delete(t){t.id&&confirm(this.t("delete_schedule_confirm"))&&await this._act(()=>Lt(this.hass,this.device,t.id),this.t("robot_schedule_deleted"))&&(this._expect(t.id,null),this._close())}_suctionLabel(t){const e=Ht[t],s=this.entity("select","suction_level");return e?s?this.format(s,e):e:`#${t}`}_waterSelect(){const t=this.entity("select","water_volume"),e=Array.isArray(t?.attributes.options)?t.attributes.options:[];if(t&&!t.attributes.restored)return Bt.every(t=>e.includes(t))||!d(t)?t:void 0}_summary(t){const e=l(this.hass),s=t.once?this.t("once"):7===t.days.length?this.t("every_day"):t.days.map(t=>e[t]).join(", "),i=this._locked(t),n=t.rooms.length?t.rooms.map(t=>(i?void 0:this.model?.rooms.find(e=>e.id===t)?.name)??`#${t}`).join(", "):this.t("mode_all");return[s,n,this._suctionLabel(t.suction),i?this.t("robot_schedule_other_map"):"",t.invalid?this.t("robot_schedule_invalid"):"",t.enabled||c(this.hass)?"":this.t("robot_schedule_off")].filter(Boolean).join(" · ")}_renderList(t){const e=c(this.hass),s=this._listOpen;return u`
      ${h(this.t("robot_schedules"),t.length,this.t("robot_schedules_desc"),s,"dc-robot-schedules-list",()=>this._listOpen=!s)}
      ${_(s,"dc-robot-schedules-list",this._renderTasks(t,e))}
    `}_renderTasks(t,e){return u`
      ${t.length?u`<div class="list">
            ${t.map(t=>u`<div class="item">
                ${e?p(t.enabled,()=>!this._busy&&this._toggle(t),`${t.time} · ${this._summary(t)}`):m}
                <div class="grow">
                  <div class="title">${t.time}</div>
                  <div class="sub">${this._summary(t)}</div>
                </div>
                ${e?u`<button class="icon-button" title=${this.t("edit")} aria-label=${this.t("label_value",{label:this.t("edit"),value:t.time})} @click=${()=>this._edit(t)}>
                      ${g(f)}
                    </button>`:m}
              </div>`)}
          </div>`:u`<div class="hint center">${this.t("no_robot_schedule")}</div>`}
      ${e?u`<button class="btn outline" @click=${()=>this._edit()}>${g(v,18)} ${this.t("new_robot_schedule")}</button>`:m}
    `}_renderEditor(t){const e=l(this.hass),s=this._locked(t),i=this.entity("select","suction_level"),n=this._waterSelect(),a=this.vacuum?.attributes.timezone;return u`
      <input type="time" aria-label=${this.t("schedule_time")} .value=${t.time} @change=${t=>this._patch({time:t.target.value})} />
      ${"string"==typeof a&&a&&a!==this.hass?.config?.time_zone?u`<div class="hint">${this.t("robot_time_zone",{zone:a})}</div>`:m}
      ${b(m,this.t("repeat"),[{value:!1,label:this.t("weekly")},{value:!0,label:this.t("once")}],t.once,t=>this._patch({once:t}))}
      ${t.invalid?u`<div class="message">${this.t("robot_schedule_invalid")}</div>`:m}
      ${t.once?m:$(e,t.days,this.t("weekly"),t=>this._patch({days:t}))}
      ${s?u`<div class="hint">${this._summary(t)}</div>
            <div class="message">${this.t("schedule_locked_other_map")}</div>`:u`${b(m,this.t("what"),[{value:"all",label:this.t("mode_all")},{value:"rooms",label:this.t("mode_rooms")}],this._mode,t=>{this._mode=t,this._changed=!0})}
          ${"rooms"===this._mode?u`<div class="hint">${this._selection().size?this.t("rooms_selected",{count:this._selection().size}):this.t("select_rooms")}</div>
                ${y(this.model?.rooms??[],this._selection(),this.t("mode_rooms"),t=>this.onMapTap(t))}`:m}`}
      ${b(g(w,18),this.t("suction"),Ht.map((t,e)=>({value:e,label:i?this.format(i,t):t})),t.suction,t=>this._patch({suction:t}))}
      ${n?b(g(x,18),k(n,this.device),Bt.map((t,e)=>({value:e+1,label:this.format(n,t)})),t.water,t=>this._patch({water:t})):m}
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
      ${t.id?u`<div class="actions">
            <button class="btn danger" ?disabled=${this._busy} @click=${()=>this._delete(t)}>${g(z,18)} ${this.t("delete")}</button>
          </div>`:m}
    `}render(){const t=this._tasks();return t||this._draft?u`<div class="block">
      ${this._draft?u`<h3 class="block-title">${this.t(this._draft.id?"edit_robot_schedule":"new_robot_schedule")}</h3>
            ${this._renderEditor(this._draft)}`:this._renderList(t??[])}
      ${S(this._message)}
    </div>`:m}};Rt.styles=[t,e`
      :host {
        display: contents;
      }
    `],s([i()],Rt.prototype,"_draft",void 0),s([i()],Rt.prototype,"_mode",void 0),s([i()],Rt.prototype,"_rooms",void 0),s([i()],Rt.prototype,"_listOpen",void 0),Rt=s([n("dc-robot-schedules")],Rt);const Wt=(t,e,s)=>X(e,s)?u`<div class="hint">${t.t("extra_off")}</div>`:m,Ut=(t,e,s)=>{const i=E(s).map(t=>t.name),n=new Set(i.map(I)),a=e.namedZones.filter(t=>!n.has(I(t))),o=new Set(e.namedZones.map(I)),r=e.namedZones.length>=j;return u`<div class="hint">${t.t("select_named_zones")}</div>
    <div class="actions" role="group" aria-label=${t.t("mode_named_zones")}>
      ${[...i,...a].map(s=>{const i=o.has(I(s));return u`<button class="btn ${i?"primary":"outline"}" aria-pressed=${i?"true":"false"} ?disabled=${!i&&r} @click=${()=>(s=>t.patch({namedZones:o.has(I(s))?e.namedZones.filter(t=>I(t)!==I(s)):[...e.namedZones,s]}))(s)}>${s}</button>`})}
    </div>
    ${a.map(e=>u`<div class="message">${t.t("named_zone_missing",{zone:e})}</div>`)}`},Vt=t=>null==t?[]:Array.isArray(t)?t:[t],Jt=t=>"string"==typeof t&&/^\d{2}:\d{2}(:\d{2})?$/.test(t)?t.slice(0,5):String(t),Gt=t=>{if(null!=t){if("number"==typeof t||"string"==typeof t&&/^[-+]?\d+(\.\d+)?$/.test(t.trim()))return Math.round(Number(t)/60);if("string"==typeof t){const e=t.trim().startsWith("-")?-1:1,s=t.trim().replace(/^[-+]/,"").split(":").map(Number);if(s.some(t=>!Number.isFinite(t)))return;const[i=0,n=0,a=0]=s;return e*Math.round(60*i+n+a/60)}if("object"==typeof t){const e=t;return Math.round(1440*Number(e.days??0)+60*Number(e.hours??0)+Number(e.minutes??0)+Number(e.seconds??0)/60)}}},Pt=(t,e,s)=>{const i=Gt(s);return i?`${e} (${i<0?"-":"+"}${t.t("minutes_short",{count:Math.abs(i)})})`:e},Xt=(t,e)=>Vt(e).map(e=>t.name(String(e))).join(", "),Yt=(t,e,s)=>Vt(s).map(s=>t.state(String(Vt(e)[0]??""),String(s))).join(" / "),Kt=(t,e,s)=>{const i=Gt(s.for);return i?t.t("desc_for",{text:e,duration:t.t("minutes_short",{count:i})}):e},Qt=(t,e)=>Vt(e).map(e=>t.dayNames[M.indexOf(String(e))]??String(e)).join(", "),te=(t,e,s)=>{const i=Vt(s.target?.entity_id);return i.length?`${e} (${Xt(t,i)})`:e},ee=(t,e)=>t.t("sunset"===e?"desc_sunset":"desc_sunrise");function se(t,e){const s=t?.trigger??t?.platform;switch(s){case"time":{const s=e.t("desc_at",{times:Vt(t.at).map(t=>((t,e)=>e?.entity_id?Pt(t,t.name(String(e.entity_id)),e.offset):Jt(e))(e,t)).join(", ")});return t.weekday?`${s} (${Qt(e,t.weekday)})`:s}case"state":return Kt(e,null!=t.to?e.t("desc_trigger_state",{entity:Xt(e,t.entity_id),state:Yt(e,t.entity_id,t.to)}):e.t("desc_trigger_changes",{entity:Xt(e,t.entity_id)}),t);case"numeric_state":{const s=Xt(e,t.entity_id),i=null!=t.above&&null!=t.below?e.t("desc_trigger_between",{entity:s,above:t.above,below:t.below}):null!=t.above?e.t("desc_trigger_above",{entity:s,value:t.above}):e.t("desc_trigger_below",{entity:s,value:t.below});return Kt(e,i,t)}case"template":return Kt(e,null!==et(t.value_template)?e.t("desc_trigger_away"):e.t("desc_trigger_template"),t);case"sun":return Pt(e,e.t("desc_trigger_sun",{event:ee(e,t.event)}),t.offset);case"zone":return e.t("leave"===t.event?"desc_trigger_zone_leave":"desc_trigger_zone_enter",{entity:Xt(e,t.entity_id),zone:e.name(String(t.zone))});case"homeassistant":return e.t("shutdown"===t.event?"desc_trigger_ha_stop":"desc_trigger_ha_start");default:return e.t("desc_trigger_other",{type:te(e,String(s??"?"),t??{})})}}function ie(t,e){if("string"==typeof t)return e.t("desc_cond_template");const s=String(t?.alias??"");if(/^dc:if:workday:/.test(s))return e.t("desc_cond_workday",{entity:e.name(String(t.entity_id))});if(/^dc:if:calendar:/.test(s))return e.t("desc_cond_calendar",{entity:e.name(String(t.entity_id))});if("dc:not_today"===s)return e.t("cond_not_today");if("dc:map"===s)return e.t("desc_cond_map");switch(t?.condition){case"state":{const s=Xt(e,t.entity_id);return Kt(e,e.t("desc_cond_state",{entity:s,state:Yt(e,t.entity_id,t.state)}),t)}case"numeric_state":{const s=Xt(e,t.entity_id);return null!=t.above&&null!=t.below?e.t("desc_cond_between",{entity:s,above:t.above,below:t.below}):null!=t.above?e.t("desc_cond_above",{entity:s,value:t.above}):e.t("desc_cond_below",{entity:s,value:t.below})}case"time":{const s=[];return null==t.after&&null==t.before||s.push(null!=t.after&&null!=t.before?e.t("desc_cond_time_between",{after:Jt(t.after),before:Jt(t.before)}):null!=t.after?e.t("desc_cond_time_after",{time:Jt(t.after)}):e.t("desc_cond_time_before",{time:Jt(t.before)})),null!=t.weekday&&s.push(Qt(e,t.weekday)),s.join(", ")||e.t("desc_cond_other",{type:"time"})}case"sun":{const s=[];return t.after&&s.push(e.t("desc_cond_sun_after",{event:ee(e,t.after)})),t.before&&s.push(e.t("desc_cond_sun_before",{event:ee(e,t.before)})),s.join(", ")||e.t("desc_cond_other",{type:"sun"})}case"zone":return e.t("desc_cond_zone",{entity:Xt(e,t.entity_id),zone:e.name(String(t.zone))});case"template":return null!==et(t.value_template)?e.t("cond_away"):e.t("desc_cond_template");case"not":{const s=Vt(t.conditions);return 1===s.length&&"state"===s[0]?.condition&&null!=s[0].entity_id?e.t("desc_cond_state_not",{entity:Xt(e,s[0].entity_id),state:Yt(e,s[0].entity_id,s[0].state)}):e.t("desc_cond_not",{text:s.map(t=>ie(t,e)).join(` ${e.t("desc_or")} `)})}case"or":return`(${Vt(t.conditions).map(t=>ie(t,e)).join(` ${e.t("desc_or")} `)})`;case"and":return`(${Vt(t.conditions).map(t=>ie(t,e)).join(` ${e.t("desc_and")} `)})`;default:return e.t("desc_cond_other",{type:te(e,String(t?.condition??"?"),t??{})})}}function ne(t,e){if(!t)return"";const s=t=>t&&!1!==t.enabled,i=Vt(t.triggers??t.trigger).filter(s),n=Vt(t.conditions??t.condition).filter(s),a=[];return i.length&&a.push(e.t("desc_triggers",{list:i.map(t=>se(t,e)).join(` ${e.t("desc_or")} `)})),n.length&&a.push(e.t("desc_conditions",{list:n.map(t=>ie(t,e)).join(` ${e.t("desc_and")} `)})),a.join(" · ")}const ae={all:"light.…",numeric:"sensor.…",calendar:"calendar.…",workday:"binary_sensor.…"},oe={all:st(()=>!0),numeric:st(t=>null!=t.attributes.unit_of_measurement||""!==t.state&&Number.isFinite(Number(t.state))),calendar:st(t=>t.entity_id.startsWith("calendar.")),workday:st(t=>t.entity_id.startsWith("binary_sensor.")&&Array.isArray(t.attributes.workdays))},re=(t,e,s)=>u`<datalist id=${e}>
    ${((t,e)=>{const s=t.states[e],i=e.split(".")[0],n=Array.isArray(s?.attributes.options)?s.attributes.options.filter(t=>"string"==typeof t):[];return[...new Set([...n,...{binary_sensor:["on","off"],switch:["on","off"],light:["on","off"],input_boolean:["on","off"],fan:["on","off"],person:["home","not_home"],device_tracker:["home","not_home"],alarm_control_panel:["disarmed","armed_home","armed_away","armed_night","armed_vacation","triggered"],cover:["open","closed"],lock:["locked","unlocked"],media_player:["playing","paused","idle","off"],vacuum:["docked","cleaning","returning","idle","paused","error"],calendar:["on","off"]}[i]??[],...s?[s.state]:[]])].filter(t=>t&&"unavailable"!==t&&"unknown"!==t)})(t.hass,s).map(e=>u`<option value=${e}>${t.hass.states[s]?t.format(t.hass.states[s],e):e}</option>`)}
  </datalist>`,de=(t,e)=>u`<label class="field"><span>${t}</span>${e}</label>`,le=(t,e,s,i)=>u`<input
    type="text"
    list="${t.uid}-${e}"
    autocomplete="off"
    spellcheck="false"
    placeholder=${ae[e]??"light.…"}
    .value=${s}
    @change=${t=>i(t.target.value.trim())}
  />`,ce=(t,e,s)=>u`<input
    type="number"
    step="any"
    min=${s??m}
    .value=${null===t?"":String(t)}
    @change=${t=>{const s=t.target.value.trim();e(""!==s&&Number.isFinite(Number(s))?Number(s):null)}}
  />`,he=(t,e)=>ce(t,t=>e(null===t?0:Math.max(0,Math.round(t))),0),_e=(t,e)=>u`<input type="time" .value=${t} @change=${t=>e(t.target.value)} />`,ue=(t,e,s,i,n,a,o)=>u`<div class="extra ${i?"":"invalid"}" role="group" aria-label=${e}>
    <div class="extra-head">
      <span>${e}</span>
      <button class="icon-button" title=${t.t("delete")} aria-label=${t.t("label_value",{label:t.t("delete"),value:`${e} ${s+1}`})} @click=${o}>
        ${g(C,18)}
      </button>
    </div>
    ${n?u`<div class="hint">${t.t("extra_off")}</div>`:m}
    <div class="extra-body">${a}</div>
    ${i?m:u`<div class="hint warn">${t.t("extra_incomplete")}</div>`}
  </div>`,me=t=>{const e=t.hass;return{t:t.t,name:t=>tt(e,t),state:(s,i)=>e?.states[s]?t.format(e.states[s],i):i,dayNames:l(e)}},pe=(t,e)=>{const s=me(t);return[...e.timeEnabled&&e.extraTimes.length?[t.t("desc_at",{times:e.extraTimes.join(", ")})]:[],...ot(e.triggers,e.presenceEntities??[]).filter(t=>!1!==t.enabled).map(t=>se(t,s)),...rt(e.conditions).filter(t=>!1!==t.enabled).map(t=>ie(t,s))]};function ge(t,e){const{t:s,model:i}=t,n=l(t.hass),a=7===e.days.length?s("every_day"):e.days.map(t=>n[t]).join(", "),o=it(e.mapId,i,t.floors),r=nt(e)&&null!=o&&!!i&&o!==i.floorId,d=r?s("schedule_other_map"):"",c="rooms"===e.mode?e.rooms.map(t=>(r?void 0:i?.rooms.find(e=>e.id===t)?.name)??`#${t}`).join(", "):"zone"===e.mode?s("zones_count",{count:e.zones.length}):"named"===e.mode?e.namedZones.join(", "):s("mode_all"),h=t=>!X(e,t),_=Object.keys(e.settings).filter(t=>h(Y+t)).length+(e.suction&&h("dc:suction")?1:0),u=!r&&at(e)&&i?Z(i):void 0;return[a,c,[!!u&&(u.length!==e.rooms.length||u.some(t=>!e.rooms.includes(t)))?s("schedule_rooms_outdated"):"",e.repeats>1?s("passes_count",{count:e.repeats}):"",_?s("settings_count",{count:_}):"","skip"===e.presence&&h("dc:away")?s("cond_away"):"wait"===e.presence&&h("dc:wait_away")?s("cond_wait"):"",e.notToday&&h("dc:not_today")?s("cond_not_today"):"",d,...pe(t,e)].filter(Boolean).join(" · ")].filter(Boolean).join(" · ")}function fe(t,e){const s=e?ne({triggers:e.triggers,conditions:e.conditions},me(t)):"";return s?t.t("added_in_ha",{list:s}):""}const ve=t=>null===t.presenceEntities&&t.triggers.some(t=>"away"===t.kind),be=t=>({hass:t.hass,t:t.t,format:t.format,uid:"dc-sched"}),$e=(t,e,s)=>{const i=me(t);return(e??[]).map(e=>u`<div class="hint foreign">${t.t("added_in_ha",{list:s(e,i)})}${!1===e.enabled?` · ${t.t("extra_off")}`:""}</div>`)};function ye(t,e,s){const{t:i,patch:n}=t,a=be(t),o=q(t.hass);return u`
    ${((t,e)=>{const s=new Set(e.map(t=>"state"===t.kind?"all":t.kind));return Object.entries(oe).filter(([t])=>s.has(t)).map(([e,s])=>{const i=s(t.hass);return u`<datalist id="${t.uid}-${e}">${F([i],()=>i.map(t=>u`<option value=${t.id}>${t.name}</option>`))}</datalist>`})})(a,[...e.triggers,...e.conditions])}
    <input type="text" placeholder=${i("schedule_name")} aria-label=${i("schedule_name")} .value=${e.name} @input=${t=>n({name:t.target.value})} />
    <div class="group">${i("triggers_title")}</div>
    ${e.triggers.length||!e.timeEnabled?u`<label class="check">${p(e.timeEnabled,()=>n({timeEnabled:!e.timeEnabled}),i("fixed_time"))} ${i("fixed_time")}</label>`:m}
    ${e.timeEnabled?u`<div class="actions times">
          <input type="time" aria-label=${i("schedule_time")} .value=${e.time} @change=${t=>n({time:t.target.value})} />
          ${e.extraTimes.map((t,s)=>u`<span class="extra-time">
              <input
                type="time"
                aria-label=${i("schedule_time")}
                .value=${t}
                @change=${t=>n({extraTimes:e.extraTimes.map((e,i)=>i===s?t.target.value:e)})}
              />
              <button
                class="icon-button"
                title=${i("delete")}
                aria-label=${i("label_value",{label:i("delete"),value:t})}
                @click=${()=>n({extraTimes:e.extraTimes.filter((t,e)=>e!==s)})}
              >
                ${g(C,16)}
              </button>
            </span>`)}
        </div>`:m}
    ${o?u`<div class="hint">${i("schedule_time_server",{zone:o})}</div>`:m}
    ${$(l(t.hass),e.days,i("days"),t=>n({days:t}))}
    ${e.triggers.length&&e.days.length<7?u`<div class="hint">${i("days_condition_hint")}</div>`:m}
    ${e.triggers.map((t,s)=>((t,e,s,i,n)=>{const a=t.t(`trigger_kind_${e.kind}`);if("away"===e.kind)return ue(t,a,s,i,e.off,u`${de(t.t("field_after_minutes"),he(e.minutes,t=>n({...e,minutes:t})))}
        <div class="hint">${t.t("trigger_away_hint")}</div>`,()=>n(null));const o=`${t.uid}-tstate-${s}`;return ue(t,a,s,i,e.off,u`${de(t.t("field_entity"),le(t,"all",e.entity,t=>n({...e,entity:t})))}
      ${de(t.t("field_to"),u`<input type="text" list=${o} autocomplete="off" .value=${e.to} @change=${t=>n({...e,to:t.target.value.trim()})} />`)}
      ${re(t,o,e.entity)}
      ${de(t.t("field_for_minutes"),he(e.minutes,t=>n({...e,minutes:t})))}`,()=>n(null))})(a,t,s,dt(t),t=>n({triggers:t?e.triggers.map((e,i)=>i===s?t:e):e.triggers.filter((t,e)=>e!==s)})))}
    ${$e(t,s?.triggers,se)}
    ${e.timeEnabled||e.triggers.length?m:u`<div class="message">${i("no_trigger")}</div>`}
    ${ve(e)?u`<div class="message">${i("away_custom_presence")}</div>`:m}
  `}function we(t,e,s,i){const{t:n,patch:a}=t,o=be(t);return u`
    <div class="group">${n("conditions_title")}</div>
    ${b(m,n("presence"),[{value:"any",label:n("presence_any")},{value:"skip",label:n("presence_skip")},{value:"wait",label:n("presence_wait")}],e.presence,t=>{const s=ct(e,t,i);s&&a(s)})}
    ${"any"===e.presence?m:Wt(t,e,"wait"===e.presence?"dc:wait_away":"dc:away")}
    ${"any"!==e.presence||e.triggers.some(t=>"away"===t.kind)?((t,e)=>{const s=t.hass,i=e.presenceEntities;if(null===i)return u`<div class="presence">
      <div class="hint">${t.t("presence_custom")}</div>
      <button class="btn" @click=${()=>t.patch({presenceEntities:[]})}>${t.t("presence_reset")}</button>
    </div>`;const n=K(s,i),a=Q(s),o=a.filter(t=>!i.includes(t.id));return u`<div class="presence">
    <div class="hint">${t.t(i.length?"presence_basis_entities":"presence_basis_zone")}</div>
    <div class="hint now">${n.length?t.t("presence_now_present",{names:n.join(", ")}):t.t("presence_now_empty")}</div>
    ${i.length?u`<div class="chips">
          ${i.map(e=>u`<span class="chip">
              ${tt(s,e)}
              <button
                class="icon-button"
                title=${t.t("delete")}
                aria-label=${t.t("label_value",{label:t.t("delete"),value:tt(s,e)})}
                @click=${()=>t.patch({presenceEntities:i.filter(t=>t!==e)})}
              >
                ${g(C,16)}
              </button>
            </span>`)}
        </div>`:m}
    ${o.length?u`<select
          aria-label=${t.t("presence_add")}
          @change=${e=>{const s=e.target;s.value&&t.patch({presenceEntities:[...i,s.value]}),s.value=""}}
        >
          <option value="" selected>${t.t(i.length?"presence_add":"presence_choose")}</option>
          ${F([a,i],()=>o.map(t=>u`<option value=${t.id}>${t.name} (${t.id})</option>`))}
        </select>`:m}
  </div>`})(t,e):m}
    ${"wait"===e.presence?u`<label class="check">
          ${n("wait_up_to")}
          <select @change=${t=>a({waitHours:Number(t.target.value)})}>
            ${[...new Set([1,2,3,4,6,8,12,e.waitHours])].sort((t,e)=>t-e).map(t=>u`<option value=${t} ?selected=${e.waitHours===t}>${n("hours_short",{count:t})}</option>`)}
          </select>
        </label>`:m}
    ${t.device?.entities.sensor?.cleaning_history?u`<label class="check">${p(e.notToday,()=>a({notToday:!e.notToday}),n("not_today"))} ${n("not_today")}</label>
          ${e.notToday?Wt(t,e,"dc:not_today"):m}`:m}
    ${e.conditions.map((t,s)=>((t,e,s,i,n)=>{const a=t.t(`cond_kind_${e.kind}`),o=()=>n(null);switch(e.kind){case"state":{const r=`${t.uid}-cstate-${s}`;return ue(t,a,s,i,e.off,u`${de(t.t("field_entity"),le(t,"all",e.entity,t=>n({...e,entity:t})))}
          <div class="inline">
            <select
              aria-label=${t.t("field_operator")}
              .value=${e.not?"ne":"eq"}
              @change=${t=>n({...e,not:"ne"===t.target.value})}
            >
              <option value="eq">=</option>
              <option value="ne">≠</option>
            </select>
            ${de(t.t("field_state"),u`<input type="text" list=${r} autocomplete="off" .value=${e.state} @change=${t=>n({...e,state:t.target.value.trim()})} />`)}
          </div>
          ${re(t,r,e.entity)}`,o)}case"numeric":return ue(t,a,s,i,e.off,u`${de(t.t("field_entity"),le(t,"numeric",e.entity,t=>n({...e,entity:t})))}
          <div class="inline">
            ${de(t.t("field_above"),ce(e.above,t=>n({...e,above:t})))}
            ${de(t.t("field_below"),ce(e.below,t=>n({...e,below:t})))}
          </div>`,o);case"time":return ue(t,a,s,i,e.off,u`<div class="inline">
          ${de(t.t("field_after"),_e(e.after,t=>n({...e,after:t})))}
          ${de(t.t("field_before"),_e(e.before,t=>n({...e,before:t})))}
        </div>`,o);case"workday":case"calendar":{const r=e.kind,d=!oe[r](t.hass).length;return ue(t,a,s,i,e.off,u`${de(t.t("field_entity"),le(t,r,e.entity,t=>n({...e,entity:t})))}
          ${d?u`<div class="hint">${t.t("workday"===r?"no_workday_sensor":"no_calendar")}</div>`:m}`,o)}}})(o,t,s,lt(t),t=>a({conditions:t?e.conditions.map((e,i)=>i===s?t:e):e.conditions.filter((t,e)=>e!==s)})))}
    ${$e(t,s?.conditions,ie)}
  `}const ke=[t,e`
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
  `],xe=[["timeEnabled","time","extraTimes","triggers"],["mode","rooms","zones","namedZones","repeats","mapId"],["presence","presenceEntities","waitHours"]],ze=(t,e)=>JSON.stringify(t??null)===JSON.stringify(e??null),Se=(t,e,s)=>ze(t,e)?"theirs":ze(t,s)||ze(e,s)?"mine":"conflict",Ee=(t,e,s)=>{const i={...s,settings:{...s.settings}};for(const n of(t=>{const e=Object.keys(t).filter(t=>"settings"!==t&&!xe.some(e=>e.includes(t)));return[...xe,...e.map(t=>[t])]})(t)){const a=t=>n.map(e=>t[e]),o=Se(a(t),a(e),a(s));if("conflict"===o)return;if("mine"===o)for(const t of n)Object.assign(i,{[t]:e[t]})}for(const n of Object.keys({...t.settings,...e.settings})){const a=Se(t.settings[n],e.settings[n],s.settings[n]);if("conflict"===a)return;"theirs"!==a&&(n in e.settings?i.settings[n]=e.settings[n]:delete i.settings[n])}return i},Ie=[],je=t=>5===t.length?`${t}:00`:t;let Te=class extends a{constructor(){super(...arguments),this._zones=Ie,this._rooms=o,this._settingsOpen=!1,this._robotEditing=!1,this._listOpen=!1,this._onSchedulesChanged=()=>{this.hass&&this.device&&this._reload()},this.consoleLook=!1,this._changed=!1,this._running=!1,this._reloadSeq=0}connectedCallback(){super.connectedCallback(),this._listOpen=!1,this._loadedFor=void 0,this.requestUpdate(),window.addEventListener(ht,this._onSchedulesChanged)}disconnectedCallback(){super.disconnectedCallback(),window.removeEventListener(ht,this._onSchedulesChanged)}willUpdate(t){super.willUpdate?.(t);const e=A(this.hass),s=e&&!this._running;this._running=e,this.hass&&this.device&&(s||this._loadedFor!==this.device.entry_id)&&(this._itemsFor!==this.device.entry_id&&(this._items=void 0),this._loadedFor=this._itemsFor=this.device.entry_id,this._reload());const i=this.model?.floorId;t.has("model")&&void 0!==i&&(void 0!==this._mapId&&i!==this._mapId&&null==this._draft?.schedule.mapId&&(this._rooms=o,this._zones=Ie),this._mapId=i)}_openDraftInHa(t){this.isDirty()&&!confirm(this.t("unsaved_confirm"))||_t(t)}isDirty(){return!!this._draft&&this._changed||this._robotEditing&&!!this._robot?.isDirty()}_enabled(t){const e=this.hass?.states[t.entityId];return e?"on"===e.state:t.enabled}async _reload(){const t=++this._reloadSeq;try{const e=await ut(this.hass,this.device);if(t!==this._reloadSeq)return;this._items=e,this._message===this._listError&&(this._message=void 0),this._listError=void 0}catch(e){if(t!==this._reloadSeq)return;this._items=[],this._message=this._listError=this._failure(e)}}get _floors(){return mt(this.vacuum)}_selectedFloor(){const t=Number(this.vacuum?.attributes.selected_map_id);return Number.isFinite(t)&&null!=this.vacuum?.attributes.selected_map_id?t:this.model?.floorId}_locked(t){const e=t?it(t.mapId,this.model,this._floors):null;return!!t&&nt(t)&&null!=e&&void 0!==this.model?.floorId&&e!==this.model.floorId}mapState(){if(this._robotEditing&&this._robot)return this._robot.mapState();if(this._locked(this._draft?.schedule))return{shapes:Ie,selected:o,hideRestrictions:!1};const t=this._draft?.schedule.mode;return"rooms"===t?{shapes:Ie,selected:this._rooms,hideRestrictions:!1}:"zone"===t?{shapes:this._zones,selected:o,hideRestrictions:!1}:{shapes:Ie,selected:o,hideRestrictions:!1}}onMapTap(t){if(this._robotEditing)return void this._robot?.onMapTap(t);if("rooms"!==this._draft?.schedule.mode||!t.room||this._locked(this._draft.schedule))return;const e=new Set(this._rooms);e.has(t.room)?e.delete(t.room):e.add(t.room),this._rooms=e,this._changed=!0}onShapeChange(t){this._locked(this._draft?.schedule)||(this._zones=this._zones.map(e=>e.id===t.id?t:e),this._changed=!0)}onShapeDelete(t){this._locked(this._draft?.schedule)||(this._zones=this._zones.filter(e=>e.id!==t.id),this._changed=!0)}_edit(t){this._message=void 0;const e=t?.simple??t?.editable?.schedule,s=e?{...e,name:this._editableName(e),days:[...e.days],extraTimes:[...e.extraTimes],triggers:e.triggers.map(t=>({...t})),conditions:e.conditions.map(t=>({...t}))}:pt();this._draft={schedule:s,source:t,id:t?.id??gt(),foreign:t?.editable?.foreign,opening:{}},this._settingsOpen=Object.keys(s.settings).length>0,this._changed=!1,this._rooms=new Set(s.rooms),this._zones=s.zones.map(t=>({id:D(),kind:"rect",style:"zone",points:t.slice(0,4)}))}_defaultWhen(t){return t.timeEnabled?t.time:`· ${this.t(`trigger_kind_${t.triggers[0]?.kind??"time"}`)}`}_editableName(t){const e=[ft(this.device,this.t("robot_name")),this.t("robot_name")];return vt(t,e)?e.some(e=>t.name===bt(e,this._defaultWhen(t)))?"":t.name:""}_passRooms(t){const e=Z(this.model);return e.length?e:t.rooms}_close(t=this._draft?.opening){return!(!this._draft||this._draft.opening!==t)&&(this._draft=void 0,this._changed=!1,this._zones=Ie,this._rooms=o,!0)}_editorCtx(){return{hass:this.hass,device:this.device,t:(t,e)=>this.t(t,e),format:(t,e)=>this.format(t,e),entity:(t,e)=>this.entity(t,e),patch:t=>this._patch(t)}}_patch(t){this._draft&&(this._draft={...this._draft,schedule:{...this._draft.schedule,...t}},this._changed=!0)}_addZone(){if(!this.mapView||this._zones.length>=j)return;const[t,e]=this.mapView.centerMm(),s=300*this._zones.length;this._zones=[...this._zones,L(t+s,e-s,H,"zone")],this._changed=!0}_edited(t){return{...t,rooms:"rooms"===t.mode?[...this._rooms]:t.rooms,zones:"zone"===t.mode?this._zones.map(B):t.zones}}_configOf(t,e,s,i,n){const a=this._locked(t)?{...t,mapId:it(t.mapId,this.model,this._floors)}:{...t,rooms:"rooms"===t.mode?t.rooms:at(t)?this._passRooms(t):[],zones:"zone"===t.mode?t.zones:[],namedZones:"named"===t.mode?t.namedZones:[],mapId:nt(t)?this.model?.floorId??t.mapId:null},o=[a.time,...a.extraTimes].sort();a.time=o[0],a.extraTimes=o.slice(1);const r=It(a,jt(e,s),i,bt(ft(e,this.t("robot_name")),this._defaultWhen(a)));return Tt(n,r,null===a.presenceEntities)}_merged(t,e,s){const i=t=>t&&{...t,name:this._editableName(t)},n=t=>i(St(t)??Et(t)?.schedule),a=n(s),o=!!t.sent&&ze(n(t.sent),a)?a:i(t.source?.simple??t.source?.editable?.schedule);return o&&a&&Ee(o,e,a)}async _save(t=!1){const e=this.device,s=e&&R(e);if(!(this._draft&&this.hass&&e&&s))return;const{id:i,source:n,opening:a}=this._draft,o=this.model?.floorId;let r;if(n&&!await this._act(async()=>r=await $t(this.hass,i)))return;await this.updateComplete;const d=this._draft;if(d?.opening!==a)return;const l=this._locked(d.schedule);if(!this._canSave(d.schedule,l))return void(this.model?.floorId!==o&&(this._message={text:this.t("error_other_map"),error:!0}));let c=this._edited(d.schedule);if(n&&!r&&!confirm(this.t("schedule_gone_confirm")))return;if(r&&(c=this._merged(d,c,r)),!c)return await this._reload(),void(this._message={text:this.t("schedule_changed_elsewhere"),error:!0});const h=this._configOf(c,e,s,i,r??n?.config);let _;d.sent=h;if(await this._act(async()=>{_=await yt(this.hass,h,()=>this.hass)},this.t("saved_automation"))){wt();if(this._close(a)&&t&&"string"==typeof h.id&&(!_||_===kt))return void _t(h.id);if(await this._reload(),_){const t=_===kt?this.t("automation_not_found_yet"):_;this._message={text:this.t("category_not_applied",{error:t}),error:!0}}}}async _toggle(t){await this._act(()=>this.hass.callService("automation",this._enabled(t)?"turn_off":"turn_on",{entity_id:t.entityId})),wt(),await this._reload()}async _delete(t){if(!t.id||!confirm(this.t("delete_schedule_confirm")))return!1;const e=await this._act(()=>xt(this.hass,t.id));return e&&wt(),await this._reload(),e}async _run(t){if(!t.simple&&!confirm(this.t("run_advanced_confirm",{name:t.name})))return;const e=t.simple??t.editable?.schedule,s=e&&nt(e)?it(e.mapId,this.model,this._floors):null,i=this._selectedFloor();null==s||void 0===i||s===i?await this._act(()=>this.hass.callService("automation","trigger",{entity_id:t.entityId,skip_condition:!0}),"wait"!==e?.presence||X(e,"dc:wait_away")?this.t("schedule_started"):this.t("schedule_started_wait",{hours:e.waitHours})):this._message={text:this.t("schedule_run_other_map"),error:!0}}_summaryCtx(){return{hass:this.hass,t:(t,e)=>this.t(t,e),format:(t,e)=>this.format(t,e),model:this.model,floors:this._floors}}_renderItem(t){const e=t.simple??t.editable?.schedule,s=this._summaryCtx(),i=zt(t.config)?this.t("schedule_recheck_outdated"):"";return u`<div class="item">
      ${p(this._enabled(t),()=>this._toggle(t),t.name)}
      <div class="grow">
        <div class="title">${e?.timeEnabled?`${e.time} · `:""}${t.name}</div>
        <div class="sub">${e?[ge(s,e),fe(s,t.editable?.foreign),i].filter(Boolean).join(" · "):function(t,e){if(e.unread)return t.t("schedule_unread");const s=ne(e.config,me(t));return s?`${t.t("custom_short")} · ${s}`:t.t("advanced_automation")}(s,t)}</div>
      </div>
      <button class="icon-button" title=${this.t("run_now")} aria-label=${this.t("label_value",{label:this.t("run_now"),value:t.name})} @click=${()=>this._run(t)}>${g(W)}</button>
      ${e?u`<button class="icon-button" title=${this.t("edit")} aria-label=${this.t("label_value",{label:this.t("edit"),value:t.name})} @click=${()=>this._edit(t)}>${g(f)}</button>`:t.id?u`<button class="icon-button" title=${this.t("open_in_ha")} aria-label=${this.t("label_value",{label:this.t("open_in_ha"),value:t.name})} @click=${()=>_t(t.id)}>${g(U)}</button>`:m}
    </div>`}_renderList(){if(!c(this.hass))return u`<h3 class="block-title">${this.t("ha_schedules")}</h3>
        <div class="hint">${this.t("admin_only_schedules")}</div>`;const t=this._items,e=this._listOpen;return u`
      ${h(this.t("ha_schedules"),this._listError?void 0:t?.length,this.t("ha_schedules_desc"),e,"dc-ha-schedules",()=>this._listOpen=!e)}
      ${_(e,"dc-ha-schedules",u`${void 0===t?u`<div class="hint center">…</div>`:t.length?u`<div class="list">${t.map(t=>this._renderItem(t))}</div>`:u`<div class="hint center">${this.t("no_schedule")}</div>`}
          <button class="btn outline" @click=${()=>this._edit()}>${g(v,18)} ${this.t("new_schedule")}</button>
          <div class="hint"><em>${this.t("schedules_hint_automations")}</em></div>`)}
    `}_canSave(t,e){return!this._busy&&(t.timeEnabled?(s=[t.time,...t.extraTimes]).every(Ot)&&new Set(s.map(je)).size===s.length:t.triggers.length>0)&&t.triggers.every(dt)&&t.conditions.every(lt)&&!ve(t)&&t.days.length>0&&("rooms"!==t.mode||this._rooms.size>0)&&("zone"!==t.mode||this._zones.length>0)&&("named"!==t.mode||t.namedZones.length>0)&&(!at(t)||(e?t.rooms:this._passRooms(t)).length>0);var s}_renderMoreInHa(t,e,s){return u`<button class="btn outline" ?disabled=${!this._canSave(e,s)} @click=${()=>this._save(!0)}>
      ${g(U,18)} ${t}
    </button>`}_renderEditor(t){const e=t.schedule,s=this.entity("select","suction_level"),i=O(s,e.suction),n=this._locked(e),a=this._editorCtx();return u`
      ${ye(a,e,t.foreign)}
      ${n?u`<div class="hint">${ge(this._summaryCtx(),this._edited(e))}</div>
            <div class="message">${this.t("schedule_locked_other_map")}</div>`:b(m,this.t("what"),[{value:"all",label:this.t("mode_all")},{value:"rooms",label:this.t("mode_rooms")},{value:"zone",label:this.t("mode_zone")},...E(this.localFloor).length||"named"===e.mode?[{value:"named",label:this.t("mode_named_zones")}]:[]],e.mode,t=>t!==e.mode&&this._patch({mode:t,rooms:[]}))}
      ${"rooms"!==e.mode||n?m:u`<div class="hint">${this._rooms.size?this.t("rooms_selected",{count:this._rooms.size}):this.t("select_rooms")}</div>
            ${y(this.model?.rooms??[],this._rooms,this.t("mode_rooms"),t=>this.onMapTap(t))}`}
      ${"zone"!==e.mode||n?m:u`<button class="btn outline" ?disabled=${this._zones.length>=j} @click=${this._addZone}>${g(v,18)} ${this.t("add_zone")}</button>`}
      ${"named"!==e.mode||n?m:Ut(a,e,this.localFloor)}
      ${V(g(J,18),this.t("passes"),e.repeats,t=>this._patch({repeats:t}))}
      ${at(e)&&!n?u`<div class="hint">${this.t("passes_all_rooms")}</div>`:m}
      ${i.length?b(g(w,18),this.t("suction"),[{value:null,label:this.t("unchanged")},...i.map(t=>({value:t,label:s?this.format(s,t):t}))],e.suction,t=>this._patch({suction:t})):m}
      ${e.suction?Wt(a,e,"dc:suction"):m}
      ${((t,e,s)=>{const i=t.t("keep_setting"),n=(s,i)=>{const n={...e.settings};null===i?delete n[s]:n[s]=i,t.patch({settings:n})},a=s=>s in e.settings?Wt(t,e,Y+s):m,o=[...T.map(s=>{const o=t.entity("select",s),r=e.settings[s],d=O(o,"string"==typeof r?r:void 0);return!o&&void 0===r||d.length<2&&void 0===r?m:u`${b(m,o?k(o,t.device):s,[{value:null,label:i},...d.map(e=>({value:e,label:o?t.format(o,e):e}))],"string"==typeof r?r:null,t=>n(s,t))}${a(s)}`}),...N.map(s=>{const o=t.entity("switch",s),r=e.settings[s];return o||void 0!==r?u`${b(m,o?k(o,t.device):s,[{value:null,label:i},{value:!0,label:o?t.format(o,"on"):"on"},{value:!1,label:o?t.format(o,"off"):"off"}],"boolean"==typeof r?r:null,t=>n(s,t))}${a(s)}`:m})].filter(t=>t!==m);return o.length?u`<details class="settings" ?open=${s}>
    <summary>${t.t("schedule_settings")}</summary>
    <div class="hint">${t.t("schedule_settings_hint")}</div>
    ${o}
  </details>`:m})(a,e,this._settingsOpen)}
      ${we(a,e,t.foreign,t.source?.simple??t.source?.editable?.schedule)}
      ${this._renderMoreInHa(this.t("more_settings"),e,n)}
      <div class="hint">${this.t("more_in_ha_hint")}</div>
      <div class="actions">
        <button class="btn primary big" ?disabled=${!this._canSave(e,n)} @click=${()=>this._save()}>
          ${this.t("save")}
        </button>
        <button class="btn" @click=${()=>this._close()}>${this.t("cancel")}</button>
      </div>
      ${t.source?.id?u`<div class="actions">
            <button class="btn" @click=${()=>this._openDraftInHa(t.source.id)}>${g(U,18)} ${this.t("open_in_ha")}</button>
            <button class="btn danger" @click=${()=>this._delete(t.source).then(e=>e&&this._close(t.opening))}>${g(z,18)} ${this.t("delete")}</button>
          </div>`:m}
    `}render(){return u`<div class="block" ?hidden=${this._robotEditing}>
        ${this._draft?this._renderEditor(this._draft):this._renderList()}
        ${S(this._message)}
      </div>
      ${this._draft?m:u`<dc-robot-schedules
            ?console=${this.consoleLook}
            .hass=${this.hass}
            .device=${this.device}
            .model=${this.model}
            .mapView=${this.mapView}
            @robot-editing=${t=>this._robotEditing=t.detail.editing}
          ></dc-robot-schedules>`}`}};Te.styles=ke,s([i()],Te.prototype,"_items",void 0),s([i()],Te.prototype,"_draft",void 0),s([i()],Te.prototype,"_zones",void 0),s([i()],Te.prototype,"_rooms",void 0),s([i()],Te.prototype,"_robotEditing",void 0),s([i()],Te.prototype,"_listOpen",void 0),s([G("dc-robot-schedules")],Te.prototype,"_robot",void 0),s([P({type:Boolean,attribute:"console"})],Te.prototype,"consoleLook",void 0),s([i()],Te.prototype,"_listError",void 0),Te=s([n("dc-schedules-section")],Te);export{Te as DcSchedulesSection};
