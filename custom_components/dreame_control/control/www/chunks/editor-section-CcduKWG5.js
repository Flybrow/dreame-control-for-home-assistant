import{n as t,a as e,s,i,_ as o,b as a,r,e as n,c as h,D as d,E as l,d as _,f as c,p,g as m,h as u,u as g,j as v,k as f,l as b,m as y,o as $,q as w,t as k,v as S,w as x,x as I,y as M,z,A as T,B as P,C as R,F as j,G as D,H as O,I as A,J as C,K as N,L,M as E,N as q,O as F,P as U,Q as H,R as J,S as Z,T as V,U as B,V as G,W as Q,X as W,Y as X,Z as K,$ as Y,a0 as tt,a1 as et,a2 as st,a3 as it,a4 as ot,a5 as at,a6 as rt,a7 as nt,a8 as ht,a9 as dt,aa as lt,ab as _t,ac as ct,ad as pt,ae as mt,af as ut,ag as gt,ah as vt,ai as ft,aj as bt,ak as yt,al as $t}from"../dreame-control.js";import{s as wt,l as kt}from"./automation-store-B8_fgYfp.js";import{r as St}from"./robot-schedules-Hx0AV7Yj.js";const xt=(t,e)=>{const s=t.carpets?.[e],i=t.carpetEllipses[e]?1:0;if(!s)return{ellipse:i};const[o,a]=[(r=s).reduce((t,e)=>t+e[0],0)/r.length,r.reduce((t,e)=>t+e[1],0)/r.length];var r;const n=t.carpetInfo.find(t=>1===t.objectType&&t.x===o&&t.y===a);return n?null==n.type?{carpetId:n.id,ellipse:i}:{carpetId:n.id,ellipse:i,carpetType:n.type}:{ellipse:i}},It=(t,e)=>{const s=t.meta?.carpetId;return(null!=s&&-1!==s?e?.carpetInfo.find(t=>1===t.objectType&&t.id===s)?.type:void 0)??t.meta?.carpetType??7},Mt=(e,s)=>e.filter(t=>"carpet"===t.style).map(e=>[...t(e),e.meta?.carpetId??-1,e.meta?.ellipse??0,It(e,s)]),zt=t=>{const e=t.map(t=>t[0]),s=t.map(t=>t[1]);return[Math.min(...e),Math.min(...s),Math.max(...e),Math.max(...s)]},Tt=t=>[...t.zones.map(t=>({id:e(),kind:"rect",style:"no-go",points:t.slice(0,4)})),...t.no_mops.map(t=>({id:e(),kind:"rect",style:"no-mop",points:t.slice(0,4)})),...t.walls.map(t=>({id:e(),kind:"line",style:"wall",points:t.slice(0,4)}))],Pt=t=>{const e=Math.round(t.x-t.width/2),s=Math.round(t.y-t.height/2);return[e,s,e+Math.round(t.width),s+Math.round(t.height)]},Rt=t=>({id:t.id,kind:"rect",style:"cleaning-zone",points:Pt(t),label:t.name,meta:{angle:t.angle,show:t.show_name?1:0}}),jt=e=>e.filter(t=>"furniture"===t.style).map(e=>{const[s,i,o,a]=t(e),r=e.meta??{};return[r.furnitureId??-1,r.type??4,r.segmentId??0,o-s,a-i,Math.round((s+o)/2),Math.round((i+a)/2),r.angle??0,r.scale??1,r.editType??0,1]}),Dt=e=>e.filter(t=>"cleaning-zone"===t.style).map(e=>{const[s,i,o,a]=t(e);return{id:e.id,name:(e.label??"").trim(),x:(s+o)/2,y:(i+a)/2,width:o-s,height:a-i,angle:e.meta?.angle??0,show_name:!!e.meta?.show}}),Ot=(e,s)=>({carpets:Mt(e,s),thresholds:e.filter(t=>"threshold"===t.style).map(t),curtains:e.filter(t=>"curtain"===t.style).map(t),furnitures:jt(e),cleaningZones:Dt(e)}),At=e=>{const s=s=>e.filter(t=>t.style===s).map(t);return{walls:s("wall"),zones:s("no-go"),no_mops:s("no-mop")}},Ct=["no-go","no-mop","wall"],Nt=(t,e)=>JSON.stringify(t)===JSON.stringify(e),Lt=9961472,Et=["image/png","image/jpeg","image/gif"];class qt extends Error{}class Ft extends Error{}const Ut=async t=>{const e=URL.createObjectURL(t);try{const s=new Image;s.src=e;try{await s.decode()}catch{throw new qt(t.name)}const i=s.naturalWidth||2e3,o=s.naturalHeight||2e3,[a,r]=((t,e,s=3e3)=>{const i=Math.min(1,s/Math.max(t,e));return[Math.max(1,Math.round(t*i)),Math.max(1,Math.round(e*i))]})(i,o);if(a===i&&r===o&&Et.includes(t.type)&&t.size<=Lt)return{blob:t,width:i,height:o,name:t.name};const n=(t,e,i)=>{const o=document.createElement("canvas");o.width=t,o.height=e;const a=o.getContext("2d");return a&&"image/jpeg"===i&&(a.fillStyle="#fff",a.fillRect(0,0,t,e)),a?.drawImage(s,0,0,t,e),new Promise(t=>o.toBlob(t,i,.85))};return await(async(t,e,s,i,o=9961472)=>{let[a,r]=[e,s];for(let e=0;e<6;e++){for(const s of i&&0===e?["image/png","image/jpeg"]:["image/jpeg"]){const e=await t(a,r,s);if(!e)throw new qt;if(e.size<=o)return{blob:e,width:a,height:r,name:"image/png"===s?"plan.png":"plan.jpg"}}[a,r]=[Math.max(1,Math.round(.75*a)),Math.max(1,Math.round(.75*r))]}throw new Ft})(n,a,r,"image/jpeg"!==t.type)}finally{URL.revokeObjectURL(e)}};class Ht extends Error{}const Jt=[];let Zt=class extends d{constructor(){super(...arguments),this.floor=l,this._aligning=!1,this._busy=!1,this._frame={shapes:Jt}}get _saved(){return this.floor.background}isDirty(){return this._aligning&&!_(this._draft,this._saved)}mapPart(){const t=this._draft;return t?this._aligning?(this._frame.of!==t&&(this._frame={of:t,shapes:[c(t)]}),{shapes:this._frame.shapes,background:t}):{shapes:Jt,background:t}:{shapes:Jt}}onFrameChange(t){this._aligning&&this._draft&&this._setDraft(p(this._draft,t))}willUpdate(t){const e=this.model?.floorId;t.has("model")&&void 0!==e&&void 0!==this._floorId&&e!==this._floorId&&(this.isDirty()&&(this._message={text:this.t("edit_map_changed"),error:!0}),this._aligning=!1,this._setDraft(void 0)),void 0!==e&&(this._floorId=e)}_setDraft(t){t!==this._draft&&(this._draft=t,m(this,"background-change"))}async _save(t){if(!this.hass||!this.device||void 0===this._floorId)return!1;this._busy=!0,this._message=void 0;try{return await u(this.hass,this.device.entry_id,this._floorId,t),!0}catch(t){return this._message=this._failure(t),!1}finally{this._busy=!1}}async _pick(){const t=this._file,e=t?.files?.[0];t&&(t.value="");const{hass:s,device:i,model:o}=this,a=this._floorId;if(!(e&&s&&i&&o&&void 0!==a))return;if(this.isDirty()&&!confirm(this.t("bg_discard_confirm")))return;let r;this._busy=!0,this._message=void 0;try{const t=await Ut(e);if(r=await g(s,t.blob,t.name),this._floorId!==a)throw new Ht;const n=v(o,r,t.width,t.height);if(await u(s,i.entry_id,a,n),this._floorId!==a)return;this._aligning=!0,this._setDraft(n),this._message={text:this.t("bg_added")}}catch(t){r&&f(s,r).catch(()=>{});const e=t instanceof Ht?this.t("edit_map_changed"):t instanceof qt?this.t("bg_unreadable"):t instanceof Ft||"image_too_large"===b(t)?this.t("bg_too_large"):this.t("error_prefix",{error:y(t,s)});this._message={text:e,error:!0}}finally{this._busy=!1}}_startAligning(){this._saved&&(this._aligning=!0,this._message=void 0,this._setDraft({...this._saved}))}_cancel(){this._aligning=!1,this._message=void 0,this._setDraft(void 0)}async _confirmAlign(){this._draft&&await this._save(this._draft)&&(this._aligning=!1,this._setDraft(void 0),this._message={text:this.t("bg_saved")})}async _remove(){confirm(this.t("bg_remove_confirm"))&&await this._save(null)&&(this._aligning=!1,this._setDraft(void 0),this._message=void 0)}_opacity(t,e){const s=this._draft??this._saved;if(!s)return;const i={...s,opacity:Number(t.target.value)/100};this._setDraft(i),e&&!this._aligning&&this._save(i).then(()=>{this._draft!==i||this._aligning||this._setDraft(void 0)})}_adjust(t){this._draft&&this._setDraft(t(this._draft))}_renderOpacity(t){const e=Math.round(100*t.opacity);return $`<div class="row">
      <span class="row-label">${this.t("bg_opacity")} · <b>${e} %</b></span>
      <input
        type="range"
        min="5"
        max="100"
        step="5"
        aria-label=${this.t("bg_opacity")}
        .value=${String(e)}
        ?disabled=${this._busy}
        @input=${t=>this._opacity(t,!1)}
        @change=${t=>this._opacity(t,!0)}
      />
    </div>`}_renderAlign(t){const e=(t,e,s)=>$`<button class="btn icon-only" title=${this.t(t)} aria-label=${this.t(t)} @click=${()=>this._adjust(s)}>${k(e)}</button>`;return $`
      <div class="hint">${this.t("bg_align_hint")}</div>
      <div class="row">
        <span class="row-label">${this.t("bg_rotation")} · <b>${t.angle}°</b></span>
        <div class="rotation">
          ${e("bg_rotate_left",j,t=>R(t,90))}
          <input
            type="range"
            min="-180"
            max="180"
            step="0.5"
            aria-label=${this.t("bg_rotation")}
            .value=${String(t.angle)}
            @input=${t=>this._adjust(e=>({...e,angle:w(Number(t.target.value))}))}
          />
          ${e("bg_rotate_right",D,t=>R(t,-90))}
        </div>
      </div>
      <div class="item">
        <div class="grow title">${this.t("bg_size")}</div>
        ${e("bg_smaller",A,t=>O(t,1/1.02))}
        ${e("bg_larger",C,t=>O(t,1.02))}
        <button
          class="btn outline"
          @click=${()=>this.model&&this._adjust(t=>({...v(this.model,t.image_id,t.width,t.height),opacity:t.opacity}))}
        >
          ${k(S,18)} ${this.t("bg_fit")}
        </button>
      </div>
      ${this._renderOpacity(t)}
      <div class="actions">
        <button class="btn primary big" ?disabled=${this._busy||!this.isDirty()} @click=${this._confirmAlign}>${k(x,18)} ${this.t("save")}</button>
        <button class="btn icon-only" title=${this.t("cancel")} aria-label=${this.t("cancel")} ?disabled=${this._busy} @click=${this._cancel}>${k(I)}</button>
      </div>
    `}render(){const t=this._saved,e=this._draft??t,s=!!this.model&&!this.model.empty&&!this._busy;return $`
      <input type="file" accept="image/*" hidden @change=${this._pick} />
      <div class="hint">${this.t("bg_intro")}</div>
      ${this._aligning&&e?this._renderAlign(e):e?$`${this._renderOpacity(e)}
              <div class="actions">
                <button class="btn outline" ?disabled=${!s} @click=${this._startAligning}>${k(M,18)} ${this.t("bg_adjust")}</button>
                <button class="btn outline" ?disabled=${!s} @click=${()=>this._file?.click()}>${k(z,18)} ${this.t("bg_replace")}</button>
                <button class="btn icon-only" title=${this.t("bg_remove")} aria-label=${this.t("bg_remove")} ?disabled=${!s} @click=${this._remove}>
                  ${k(T)}
                </button>
              </div>`:$`<div class="actions">
              <button class="btn primary" ?disabled=${!s} @click=${()=>this._file?.click()}>${k(z,18)} ${this.t("bg_choose")}</button>
            </div>`}
      ${P(this._message)}
    `}};Zt.styles=[s,i`
      /* Quart de tour, réglage fin, quart de tour : sur une ligne. */
      .rotation {
        display: flex;
        align-items: center;
        gap: 8px;
      }
      .rotation input {
        flex: 1;
        min-width: 0;
      }
    `],o([a({attribute:!1})],Zt.prototype,"device",void 0),o([a({attribute:!1})],Zt.prototype,"model",void 0),o([a({attribute:!1})],Zt.prototype,"floor",void 0),o([r()],Zt.prototype,"_draft",void 0),o([r()],Zt.prototype,"_aligning",void 0),o([r()],Zt.prototype,"_busy",void 0),o([r()],Zt.prototype,"_message",void 0),o([n("input[type=file]")],Zt.prototype,"_file",void 0),Zt=o([h("dc-background-editor")],Zt);const Vt={original:"recovery_original",edited:"recovery_edited",backup:"recovery_backup"},Bt=["cleaning","paused","returning"];let Gt=class extends d{constructor(){super(...arguments),this._name="",this._busy=!1,this._previewing=!1,this._previewSeq=0}connectedCallback(){super.connectedCallback(),this._reload()}disconnectedCallback(){super.disconnectedCallback(),this._emitPreview(void 0)}willUpdate(){const t=this._vacuum()?.attributes.selected_map_id;void 0!==t&&t!==this._floor&&(void 0!==this._floor&&this._reload(),this._floor=t)}async _reload(){if(this.hass&&this.device)try{this._info=await N(this.hass,this.device.entry_id)}catch(t){this._message=this._failure(t)}}_retry(){this._message=void 0,this._reload()}_vacuum(){return L(this.hass,this.device)}_mapName(t){const e=this._vacuum()?.attributes.maps;return e?.find(e=>e.id===t.map_id)?.name??t.custom_name??this.t("map_n",{n:t.map_index})}_date(t){return t?E(this.hass,t,{day:"numeric",month:"short",year:"numeric",hour:"2-digit",minute:"2-digit"}):"—"}_running(t){const e=this._vacuum();return e&&"unavailable"!==e.state?Bt.includes(e.state)||!0===e.attributes.started:t.running}_emitPreview(t){m(this,"preview",t)}clearPreview(){this._preview=void 0,this._emitPreview(void 0)}async _togglePreview(t,e){if(this._preview?.mapId===t.map_id&&this._preview.index===e.index)return void this.clearPreview();this._preview={mapId:t.map_id,index:e.index};const s=++this._previewSeq;this._previewing=!0,this._message=void 0;try{const s=await q(this.hass,this.device.entry_id,t.map_id,e.index,e.name);if(this._preview?.mapId!==t.map_id||this._preview.index!==e.index)return;this._emitPreview({model:new F(s.map,U(s.map,s.names,this._vacuum())),label:`${this._mapName(t)} · ${this._date(e.ts)}`})}catch(s){if(this._preview?.mapId!==t.map_id||this._preview.index!==e.index)return;this._preview=void 0,this._message=this._failure(s),"recovery_changed"===b(s)&&await this._reload()}finally{s===this._previewSeq&&(this._previewing=!1)}}async _wifi(){if(-1===this._preview?.index)return void this.clearPreview();this._preview={mapId:-1,index:-1};const t=++this._previewSeq;this._previewing=!0;try{const t=await H(this.hass,this.device.entry_id);if(-1!==this._preview?.index)return;this._emitPreview({model:new F(t.map,t.names,!1,!0),label:this.t("wifi_map")})}catch(t){if(-1!==this._preview?.index)return;this._preview=void 0,this._message=this._failure(t)}finally{t===this._previewSeq&&(this._previewing=!1)}}async _deleteMap(t,e){if(this._blocked)return;this._busy=!0;let s=0;try{s=wt(await kt(this.hass,this.device),t.map_id).length}catch{}finally{this._busy=!1}s+=(St(this._vacuum())??[]).filter(e=>e.rooms.length>0&&e.mapId===t.map_id).length,await this._do({op:"delete",map_id:t.map_id},s?this.t("delete_map_confirm_schedules",{name:e,count:s}):this.t("delete_map_confirm",{name:e}))}async _fullMapping(){const t=this.device?.entities.button?.start_mapping;if(t&&this.hass&&confirm(this.t("full_mapping_confirm"))){this._busy=!0,this._message=void 0;try{await this.hass.callService("button","press",{entity_id:t}),this._message={text:this.t("full_mapping_started")}}catch(t){this._message=this._failure(t)}finally{this._busy=!1}}}async _do(t,e,s){if(!e||confirm(e)){this._busy=!0,this._message=void 0;try{let e=null;try{e=await J(this.hass,this.device.entry_id,t)}catch(s){const i=b(s);if("restore"!==t.op||"backup_failed"!==i)throw s;if(!confirm(this.t("restore_without_backup_confirm",{error:y(s)})))return;e=await J(this.hass,this.device.entry_id,{...t,skip_backup:!0})}this._message={text:!1===e?.confirmed?this.t("saved_unconfirmed"):s??this.t("room_sent")},this._renaming=void 0,this.clearPreview(),await this._reload()}catch(t){this._message=this._failure(t),"recovery_changed"===b(t)&&(this.clearPreview(),await this._reload())}finally{this._busy=!1}}}get _blocked(){return this._busy||this._previewing}_renderMap(t,e){const s=this._mapName(t),i=this._running(e);return $`
      <div class="item">
        <div class="grow">
          ${this._renaming===t.map_id?$`<input
                type="text"
                aria-label=${this.t("rename")}
                style="width:100%;box-sizing:border-box"
                .value=${this._name}
                @input=${t=>this._name=t.target.value}
              />`:$`<div class="title">${s}</div>`}
          ${t.selected?$`<div class="sub">${this.t("map_active")}</div>`:Z}
        </div>
        ${this._renaming===t.map_id?$`<button class="btn primary" ?disabled=${this._blocked||!this._name.trim()} @click=${()=>this._do({op:"rename",map_id:t.map_id,name:this._name.trim()})}>${this.t("apply")}</button>
              <button class="btn" @click=${()=>this._renaming=void 0}>${this.t("cancel")}</button>`:$`
              ${e.multi_map&&!t.selected?$`<button class="btn" ?disabled=${this._blocked} @click=${()=>this._do({op:"select",map_id:t.map_id})}>${this.t("use_map")}</button>`:Z}
              <button class="btn" @click=${()=>(this._renaming=t.map_id,this._name=s)}>${this.t("rename")}</button>
              ${e.maps.length>1?$`<button class="btn danger" ?disabled=${this._blocked} @click=${()=>this._deleteMap(t,s)}>${this.t("delete")}</button>`:Z}
            `}
      </div>
      ${e.can_recover&&t.recovery.length?$`<div class="row-label">${this.t("recovery_title",{name:s})}</div>
            <div class="list">
              ${t.recovery.map(e=>{const s=this._preview?.mapId===t.map_id&&this._preview.index===e.index;return $`<div class="item ${s?"active":""}">
                  <button class="grow row-button" aria-pressed=${s?"true":"false"} @click=${()=>this._togglePreview(t,e)}>
                    <div class="title">${this._date(e.ts)}</div>
                    <div class="sub">${this.t(Vt[e.type]??"recovery_auto")}</div>
                  </button>
                  ${s?$`<button
                        class="btn primary"
                        ?disabled=${this._blocked||i}
                        @click=${s=>{s.stopPropagation(),this._do({op:"restore",map_id:t.map_id,index:e.index,...e.name?{name:e.name}:{}},this.t("restore_map_confirm"),this.t("map_restored"))}}
                      >
                        ${this.t("restore")}
                      </button>`:$`<span class="hint">${this.t("preview")}</span>`}
                </div>`})}
            </div>`:Z}
    `}render(){const t=this._info;if(!t)return this._message?.error?$`${P(this._message)}
            <button class="btn" @click=${()=>this._retry()}>${this.t("reload")}</button>`:$`<div class="hint center">…</div>`;const e=this._running(t);return $`
      <div class="list">${t.maps.map(e=>this._renderMap(e,t))}</div>
      ${e?$`<div class="hint">${this.t("maps_running")}</div>`:Z}
      ${this.device?.capabilities?.wifi_map?$`<button class="btn ${-1===this._preview?.index?"primary":""}" ?disabled=${this._blocked} @click=${this._wifi}>${this.t("wifi_map")}</button>
            ${-1===this._preview?.index?$`<div class="hint">${this.t("wifi_legend")}</div>`:Z}`:Z}
      <button
        class="btn outline"
        ?disabled=${this._blocked||e}
        @click=${()=>this._do({op:"fast_mapping"},this.t("fast_mapping_confirm"),this.t("fast_mapping_started"))}
      >
        ${this.t("fast_mapping")}
      </button>
      ${this.device?.entities.button?.start_mapping?$`<button class="btn outline" ?disabled=${this._blocked||e} @click=${this._fullMapping}>${this.t("full_mapping")}</button>`:Z}
      ${P(this._message)}
    `}};Gt.styles=[s,i`
      .row-button {
        background: none;
        border: none;
        padding: 0;
        margin: 0;
        text-align: start;
        color: inherit;
        font: inherit;
        cursor: pointer;
        border-radius: 8px;
      }
      .row-button:focus-visible {
        outline: 2px solid var(--primary-color);
        outline-offset: 2px;
      }
    `],o([a({attribute:!1})],Gt.prototype,"device",void 0),o([r()],Gt.prototype,"_info",void 0),o([r()],Gt.prototype,"_preview",void 0),o([r()],Gt.prototype,"_renaming",void 0),o([r()],Gt.prototype,"_name",void 0),o([r()],Gt.prototype,"_busy",void 0),o([r()],Gt.prototype,"_previewing",void 0),o([r()],Gt.prototype,"_message",void 0),Gt=o([h("dc-maps-panel")],Gt);const Qt=t=>"cleaning-zone"===t.style,Wt=t=>JSON.stringify([t.label??"",{...t.meta,carpetType:void 0}]),Xt=(e,s)=>e.style===s.style&&String(t(e))===String(t(s))&&Wt(e)===Wt(s)&&(!Qt(e)||e.id===s.id),Kt=(e,s)=>{if(e.style!==s.style)return!1;if(Qt(e))return e.id===s.id;const i=t(s);return t(e).every((t,e)=>Math.abs(t-i[e])<=50)},Yt=(t,e)=>{const s=new Set(["cleaning-zone",...e.map(t=>t.style)]);return[...e,...t.filter(t=>!s.has(t.style))]},te=(t,e,s)=>{const i=new Map;let o=[...t];for(const t of[Xt,Kt])o=o.filter(e=>{const o=s.find(s=>!i.has(s)&&t(e,s));return o&&i.set(o,e),!o});const a=new Map(e.map(t=>[t.id,t])),r=new Set(t.map(t=>t.id)),n=new Set(e.filter(t=>!r.has(t.id))),h=t=>{const e=a.get(t.id)??[...n].find(e=>Kt(t,e));return e&&n.delete(e),e},d=[];for(const t of s){const e=i.get(t),s=e&&h(e);if(e)if(Xt(e,t))d.push(...s?[s]:[]);else{if(!s&&!Qt(e))continue;if(s&&(Xt(e,s)||Xt(s,t)))d.push(t);else{if(!s||Qt(e)||Wt(e)!==Wt(s))return;d.push({...t,id:s.id,points:s.points})}}else d.push(t)}const l=s.filter(t=>!i.has(t)&&!e.some(e=>Kt(e,t)));for(const t of o){const e=h(t);if(e?!Xt(t,e)&&!s.some(t=>Kt(e,t)):!Qt(t)&&l.some(e=>e.style===t.style))return}const _=[...n].filter(t=>Qt(t)||!d.some(e=>Kt(t,e)));return[...d.filter(t=>!_.some(e=>e.id===t.id)),..._]},ee=(t,e)=>t.reduce((t,s)=>{const i=new Set([...s.before,...s.after].map(t=>t.style)),o=e.some(t=>i.has(t.style))?t:Yt(s.before,t);return te(s.before,s.after,o)??o},[...e]),se=t=>new Map(t.map((t,e)=>[t,e+1])),ie=["suction_level","water_volume","mop_pad_humidity","cleaning_times","cleaning_mode","cleaning_route","custom_mopping_route","mop_pressure","mop_temperature","mop_type","order"],oe=2e4,ae=[],re=()=>({rooms:V,action:void 0,name:"",ordering:!1,picked:[]});class ne{constructor(t,e){this._host=t,this._deps=e,this._s=re(),this._orderMemo={map:new Map,set:V},this._splitShapes={shapes:[]}}_set(t){this._s={...this._s,...t},this._host.requestUpdate()}get _rooms(){return this._s.rooms}set _rooms(t){this._set({rooms:t})}get _roomAction(){return this._s.action}set _roomAction(t){this._set({action:t})}get _name(){return this._s.name}set _name(t){this._set({name:t})}get _splitLine(){return this._s.splitLine}set _splitLine(t){this._set({splitLine:t})}get _ordering(){return this._s.ordering}set _ordering(t){this._set({ordering:t})}get _picked(){return this._s.picked}set _picked(t){this._set({picked:t})}get _orderPending(){return this._s.orderPending}set _orderPending(t){this._set({orderPending:t})}get _roomPending(){return this._s.roomPending}set _roomPending(t){this._set({roomPending:t})}reset(){this._set({rooms:V,action:void 0,splitLine:void 0,ordering:!1,picked:[]})}floorChanged(){this._set({...re(),name:this._s.name,splitLine:void 0,orderPending:void 0,roomPending:void 0})}modelChanged(t){var e,s;this._s.orderPending&&(e=this._s.orderPending.ids,s=t.rooms,e.every((t,e)=>s.find(e=>e.id===t)?.order===e+1))&&(this._s={...this._s,orderPending:void 0})}select(t){this._rooms=new Set([t])}mapState(){if(this._ordering){const t=this._memo(this._picked);return{shapes:ae,selected:t.set,hideRestrictions:!1,order:t.map}}const t=this._splitLine;this._splitShapes.line!==t&&(this._splitShapes={line:t,shapes:t?[t]:ae});const e=this._orderPending&&Date.now()<this._orderPending.until?this._memo(this._orderPending.ids).map:void 0;return{shapes:this._splitShapes.shapes,selected:this._rooms,hideRestrictions:!1,order:e}}_memo(t){return this._orderMemo.ids!==t&&(this._orderMemo={ids:t,map:se(t),set:new Set(t)}),this._orderMemo}onMapTap(t){if(!t.room)return;if(this._ordering)return void(this._room(t.room)?.hidden||(this._picked=(e=this._picked,s=t.room,e.includes(s)?e.filter(t=>t!==s):[...e,s])));var e,s;if("split"===this._roomAction)return;const i=new Set(this._rooms);i.has(t.room)?i.delete(t.room):(i.add(t.room),i.size>2&&i.delete(i.values().next().value)),this._set({rooms:i,action:void 0})}onSplitChange(t){this._splitLine=t}onSplitDelete(){this._set({splitLine:void 0,action:void 0})}_room(t){return this._host.model?.rooms.find(e=>e.id===t)}_startAction(t){this._roomAction=t,this._deps.message(void 0);const[e]=[...this._rooms];if("rename"===t&&(this._name=this._room(e)?.name??""),"split"===t){const t=this._room(e);t&&(this._splitLine={...B(t.x,t.y,2e3,"split"),style:"split"})}else this._splitLine=void 0}async _applyRoom(){if(!this._host.hass||!this._host.device)return;const e=[...this._rooms];let s;if("rename"===this._roomAction&&this._name.trim()&&(s={op:"rename",segment:e[0],name:this._name.trim()}),"merge"===this._roomAction&&2===e.length&&(s={op:"merge",segments:e}),"split"===this._roomAction&&this._splitLine&&(s={op:"split",segment:e[0],line:t(this._splitLine)}),!s)return;const i=this._deps.mapId();let o=!0;const a=await this._deps.act(async()=>{let t;try{t=await G(this._host.hass,this._host.device.entry_id,s,!1,i)}catch(e){if("backup_failed"!==b(e)||!confirm(this._deps.t("backup_failed_confirm",{error:y(e)})))throw e;t=await G(this._host.hass,this._host.device.entry_id,s,!0,i)}o=!1!==t?.confirmed},this._deps.t("room_sent"));a&&!o&&this._deps.message({text:this._deps.t("saved_unconfirmed")}),a&&(this._roomAction=void 0,this._splitLine=void 0,this._rooms=V)}get _orderSupported(){const t=this._host.device?.entities;return!!t?.switch?.cleaning_sequence||Object.keys(t?.select??{}).some(t=>/^room_\d+_order$/.test(t))}_startOrdering(){this._deps.floorSelected()&&(this._ordering=!0,this._picked=[],this._rooms=V,this._roomAction=void 0,this._splitLine=void 0,this._deps.message(void 0))}_cancelOrdering(){this._ordering=!1,this._picked=[]}async _saveOrder(){if(!this._host.model||!this._picked.length||!this._deps.floorSelected())return;const t=((t,e)=>{const s=e.filter(t=>!t.hidden),i=new Set(s.map(t=>t.id)),o=t.filter(t=>i.has(t)),a=t=>t.order>0?t.order:Number.MAX_SAFE_INTEGER,r=s.filter(t=>!o.includes(t.id)).sort((t,e)=>a(t)-a(e)||t.id-e.id).map(t=>t.id);return[...o,...r]})(this._picked,this._host.model.rooms);await this._deps.settingCall({setting:"cleaning_sequence",segments:t})&&(this._deps.message({text:this._deps.t("order_saved")}),this._orderPending={ids:t,until:Date.now()+oe},this._ordering=!1,this._picked=[])}_orderNames(t){return t.map((t,e)=>`${e+1}. ${this._room(t)?.name??`#${t}`}`).join(" → ")}_renderOrdering(){return $`
      <div class="hint">${this._deps.t("order_hint")}</div>
      ${Q(this._host.model?.rooms??[],this._memo(this._picked).set,this._deps.t("order_title"),t=>this.onMapTap(t))}
      <div class="title" role="status" aria-live="polite">${this._picked.length?this._orderNames(this._picked):Z}</div>
      <div class="actions">
        <button class="btn primary big" ?disabled=${this._deps.busy()||!this._picked.length} @click=${()=>this._saveOrder()}>${this._deps.t("save")}</button>
        <button class="btn" @click=${()=>this._cancelOrdering()}>${this._deps.t("cancel")}</button>
      </div>
    `}_renderOrderSummary(){const t=(this._host.model?.rooms??[]).filter(t=>t.order>0).sort((t,e)=>t.order-e.order);return $`<div class="row-label group">${this._deps.t("order_title")}</div>
      <div class="actions" style="align-items:center;justify-content:space-between">
        <span class="hint">${t.length?this._orderNames(t.map(t=>t.id)):this._deps.t("order_none")}</span>
        <button class="btn outline" ?disabled=${this._deps.busy()} @click=${()=>this._startOrdering()}>${this._deps.t("order_set")}</button>
      </div>
      ${this._host.device?.entities.switch?.cleaning_sequence?$`<div class="list">${this._deps.control("switch","cleaning_sequence")}</div>`:Z}`}render(){if(this._ordering)return this._renderOrdering();const t=[...this._rooms],e=t.map(t=>this._room(t)?.name??`#${t}`).join(" + "),s=this._roomAction;return $`
      <div class="hint">${t.length?e:this._deps.t("rooms_hint")}</div>
      ${"split"===s?Z:Q(this._host.model?.rooms??[],this._rooms,this._deps.t("tool_rooms"),t=>this.onMapTap(t))}
      ${t.length?$`<div class="actions">
            ${1===t.length?$`<button class="btn ${"rename"===s?"primary":""}" @click=${()=>this._startAction("rename")}>${this._deps.t("rename")}</button>
                  <button class="btn ${"split"===s?"primary":""}" @click=${()=>this._startAction("split")}>${this._deps.t("split")}</button>`:$`<button class="btn ${"merge"===s?"primary":""}" @click=${()=>this._startAction("merge")}>${this._deps.t("merge")}</button>`}
          </div>`:Z}
      ${"rename"===s?$`<input type="text" aria-label=${this._deps.t("rename")} .value=${this._name} @input=${t=>this._name=t.target.value} />`:Z}
      ${"split"===s?$`<div class="hint">${this._deps.t("split_hint")}</div>`:Z}
      ${"merge"===s?$`<div class="hint">${this._deps.t("merge_hint",{rooms:e})}</div>`:Z}
      ${s?$`<div class="actions">
            <button class="btn primary big" ?disabled=${this._deps.busy()||"rename"===s&&(!this._name.trim()||this._name.trim()===this._room(t[0])?.name)} @click=${()=>this._applyRoom()}>${this._deps.t("apply")}</button>
            <button class="btn" @click=${()=>this._startAction(void 0)}>${this._deps.t("cancel")}</button>
          </div>`:Z}
      ${1!==t.length||s?Z:this._deps.onSelectedFloor()?this._renderRoomSettings(t[0]):$`<div class="hint">${this._deps.t("floor_not_selected")}</div>`}
      ${s?Z:this._renderHiddenRooms()}
      ${t.length?Z:this._renderRoomOptions()}
      <div class="hint">${this._deps.t("rooms_safety")}</div>
    `}_sendRoomSetting(t,e){this._roomPending=t,this._deps.settingCall(e).then(e=>{e||this._roomPending!==t||(this._roomPending=void 0)})}_roomState(){const t=this._roomPending;if(t&&Date.now()<t.until)return t;const e=this._host.model?.rooms??[];return{hidden:new Set(e.filter(t=>t.hidden).map(t=>t.id)),floors:new Map(e.map(t=>[t.id,[t.floorMaterial,t.floorDirection]])),until:0}}_toggleHidden(t){if(!this._deps.floorSelected())return;const e=this._roomState(),s=new Set(e.hidden);s.has(t)?s.delete(t):s.add(t),this._sendRoomSetting({...e,hidden:s,until:Date.now()+oe},{setting:"hidden_segments",segments:[...s]})}_setFloor(t,e,s){if(!this._deps.floorSelected())return;const i=this._roomState(),o=new Map(i.floors);o.set(t,[e,s]);const a={};for(const[t,[e,s]]of o)e&&(a[String(t)]=[e,s??0]);this._sendRoomSetting({...i,floors:o,until:Date.now()+oe},{setting:"floor_material",material:a})}_renderHiddenRooms(){if(!this._deps.cap("segment_visibility"))return Z;const t=this._roomState().hidden,e=(this._host.model?.rooms??[]).filter(e=>t.has(e.id));return e.length?$`<div class="row-label group">${this._deps.t("hidden_rooms")}</div>
      <div class="actions">
        ${e.map(t=>$`<button class="btn outline" ?disabled=${this._deps.busy()} @click=${()=>this._toggleHidden(t.id)}>
              ${this._deps.t("show_room",{room:t.name||`#${t.id}`})}
            </button>`)}
      </div>`:Z}_renderRoomExtras(t){const e=this._host.model?.rooms.find(e=>e.id===t);if(!e)return Z;const s=this._roomState(),i=s.hidden.has(t),[o,a]=s.floors.get(t)??[e.floorMaterial,e.floorDirection];return $`
      <div class="list">
        ${this._deps.control("select",`room_${t}_name`,this._deps.t("room_type"))}
        ${this._deps.cap("segment_visibility")?$`<div class="item">
              <div class="grow title">${this._deps.t("hide_room")}</div>
              ${W(i,()=>this._toggleHidden(t),this._deps.t("hide_room"))}
            </div>`:Z}
      </div>
      ${this._deps.cap("floor_material")?$`${X(Z,this._deps.t("floor_type"),[[0,"floor_none"],[1,"floor_wood"],[2,"floor_tile"]].map(([t,e])=>({value:t,label:this._deps.t(e)})),o,e=>this._setFloor(t,e,a))}
          ${1===o&&this._deps.cap("floor_direction_cleaning")?X(Z,this._deps.t("floor_direction"),[{value:0,label:this._deps.t("floor_horizontal")},{value:90,label:this._deps.t("floor_vertical")}],a??0,e=>this._setFloor(t,1,e)):Z}`:Z}
    `}_renderRoomSettings(t){const e=ie.map(e=>this._deps.control("select",`room_${t}_${e}`)).filter(t=>t!==Z);return $`
      ${this._renderRoomExtras(t)}
      <div class="row-label group">${this._deps.t("room_settings")}</div>
      ${e.length?$`<div class="list">${e}</div>`:$`<div class="hint">${this._deps.t("room_settings_off")}</div>`}
      <div class="list">${this._deps.control("switch","customized_cleaning")}</div>
    `}_renderRoomOptions(){return $`${this._orderSupported?this._renderOrderSummary():Z}<div class="list">
      ${this._deps.control("switch","customized_cleaning")}
      ${this._deps.control("select","selected_map")}
    </div>`}}class he{constructor(t,e){this._host=t,this._deps=e,this._name=""}_setName(t){this._name=t,this._host.requestUpdate()}add(){const t=this._deps.center();if(!t)return;const e=this._name.trim();this._nameProblem(e)||(this._deps.setShapes([...this._deps.shapes(),{...K(t[0],t[1],1200,"cleaning-zone"),label:e,meta:{angle:0,show:0}}]),this._setName(""))}_nameProblem(t,e){const s=Y(t);if(!s)return"zone_name_empty";return this._deps.shapes().some(t=>"cleaning-zone"===t.style&&t.id!==e&&Y(t.label??"")===s)||this._deps.elsewhere().some(({zone:t})=>Y(t.name)===s)?"zone_name_taken":void 0}problem(){return this._deps.shapes().filter(t=>"cleaning-zone"===t.style).map(t=>this._nameProblem(t.label??"",t.id)).find(Boolean)}_update(t,e){this._deps.setShapes(this._deps.shapes().map(s=>s.id===t?{...s,...e,meta:{...s.meta,...e.meta}}:s))}render(){const t=this._deps.t,e=this._deps.shapes().filter(t=>"cleaning-zone"===t.style),s=this._name.trim(),i=s?this._nameProblem(s):void 0;return $`
      <div class="hint">${t("cleaning_zone_hint")}</div>
      <div class="actions" style="align-items:center">
        <input
          type="text"
          style="flex:1;min-width:0"
          maxlength=${tt}
          aria-label=${t("zone_name")}
          placeholder=${t("zone_name")}
          .value=${this._name}
          @input=${t=>this._setName(t.target.value)}
          @keydown=${t=>"Enter"===t.key&&this.add()}
        />
        <button class="btn outline" ?disabled=${!s||!!i} @click=${()=>this.add()}>${k(C,18)} ${t("add_cleaning_zone")}</button>
      </div>
      ${i?$`<div class="hint" role="alert">${t(i)}</div>`:Z}
      ${e.length?$`<div class="list">
            ${e.map(e=>{const s=!!e.meta?.show,i=t(s?"hide_zone_name":"show_zone_name");return $`<div class="item">
                <input
                  type="text"
                  class="grow"
                  maxlength=${tt}
                  aria-label=${t("zone_name")}
                  .value=${e.label??""}
                  @input=${t=>this._update(e.id,{label:t.target.value})}
                />
                <button class="btn icon-only" title=${i} aria-label=${i} aria-pressed=${s?"true":"false"} @click=${()=>this._update(e.id,{meta:{show:s?0:1}})}>
                  ${k(s?et:st)}
                </button>
              </div>`})}
          </div>`:$`<div class="hint">${t("cleaning_zones_none")}</div>`}
      ${this._deps.saveRow()} ${this._renderElsewhere()}
    `}_renderElsewhere(){const t=this._deps.elsewhere();if(!t.length)return Z;const e=this._deps.t("delete");return $`<div class="hint">${this._deps.t("zones_elsewhere")}</div>
      <div class="list elsewhere">
        ${t.map(t=>{const s=this._deps.mapName(t.floor);return $`<div class="item">
            <div class="grow">
              <div class="title">${t.zone.name}</div>
              ${s?$`<div class="sub">${s}</div>`:Z}
            </div>
            <button class="btn icon-only" title=${e} aria-label="${e} ${t.zone.name}" ?disabled=${this._deps.busy()} @click=${()=>this._deps.removeElsewhere(t)}>
              ${k(T)}
            </button>
          </div>`})}
      </div>`}}const de=["rooms","maps","background"],le=t=>de.includes(t)?"map":"zones",_e=[],ce={furnitures:"furniture",curtains:"curtain",carpets:"carpet",thresholds:"threshold"};let pe=class extends ot{constructor(){super(...arguments),this._tool="no-go",this._folded=!1,this._lastTool={zones:"no-go",map:"rooms"},this._shapes=[],this._dirty=!1,this._base=[],this._roomsTool=new ne(this,{t:(t,e)=>this.t(t,e),act:(t,e)=>this._act(t,e),busy:()=>this._busy,message:t=>this._message=t,mapId:()=>this._mapId,floorSelected:()=>this._floorSelected(),onSelectedFloor:()=>it(this.model?.floorId,this.vacuum),settingCall:t=>this._settingCall(t),cap:t=>this._cap(t),control:(t,e,s)=>this._control(t,e,s)}),this._zonesTool=new he(this,{t:(t,e)=>this.t(t,e),shapes:()=>this._shapes,setShapes:t=>this._edit(t),elsewhere:()=>at(this.localFloors,this.model?.floorId),mapName:t=>this.vacuum?.attributes.maps?.find(e=>e.id===t)?.name,removeElsewhere:t=>this._removeZone(t),busy:()=>this._busy,center:()=>this.mapView?.centerMm(),saveRow:()=>this._renderSaveRow()}),this._saves=[],this._savesUntil=0,this._savesSeen=0,this._furnitureType=4}isDirty(){return this._dirty||!!this._background?.isDirty()}willUpdate(t){if(t.has("model")&&this.model&&void 0!==this._mapId&&this.model.floorId!==this._mapId&&(this._dirty&&(this._message={text:this.t("edit_map_changed"),error:!0}),this._dirty=!1,this._forgetSaves(),this._history=void 0,this._shapes=[],this._roomsTool.floorChanged()),t.has("model")&&this.model&&this._roomsTool.modelChanged(this.model),t.has("model")&&this.model&&(this._mapId=this.model.floorId),t.has("model")&&this._noteSeen(),(t.has("model")||t.has("localFloor"))&&this.model&&!this._dirty){const t=this._currentShapes();Nt(At(t),At(this._shapes))&&JSON.stringify(Ot(t,this.model))===JSON.stringify(Ot(this._shapes,this.model))||(this._shapes=t)}}_modelShapes(){return this.model?((t,s=[])=>[...Tt({zones:t.noGo.map(zt),no_mops:t.noMop.map(zt),walls:t.walls}),...(t.carpets??[]).map((s,i)=>({id:e(),kind:"rect",style:"carpet",points:zt(s),meta:xt(t,i)})),...(t.virtualThresholds??[]).map(t=>({id:e(),kind:"line",style:"threshold",points:t.slice(0,4)})),...(t.curtains??[]).map(t=>({id:e(),kind:"line",style:"curtain",points:t.slice(0,4)})),...t.furnitures.map(t=>({id:e(),kind:"rect",style:"furniture",points:[t.x-t.width/2,t.y-t.height/2,t.x+t.width/2,t.y+t.height/2].map(Math.round),meta:{type:t.type,angle:t.angle,scale:t.scale,segmentId:t.segmentId,furnitureId:t.furnitureId,editType:t.editType}})),...s.map(Rt)])(this.model,rt(this.localFloor)):[]}_currentShapes(){return Date.now()>=this._savesUntil&&this._forgetSaves(this._dirty?this._savesSeen:void 0),ee(this._saves,this._modelShapes())}_noteSeen(){this._saves.length&&(this._savesSeen=Math.max(this._savesSeen,((t,e)=>{for(let s=t.length;s>0;s--){const i=ee(t.slice(0,s),e);if(i.length===e.length&&i.every(t=>e.some(e=>Xt(t,e))))return s}return 0})(this._saves,this._modelShapes())))}_forgetSaves(t=this._saves.length){this._saves=this._saves.slice(t),this._savesSeen=0}_saved(t,e,s){const i=e=>e.filter(e=>t.includes(e.style));this._saves.push({before:i(e),after:i(s)}),this._savesUntil=Date.now()+2e4,this._noteSeen()}_edit(t){this._dirty||(this._base=this._shapes),this._shapes=t,this._dirty=!0}get _mopSupported(){return["water_volume","mop_pad","cleaning_mode"].some(t=>void 0!==this.vacuum?.attributes[t])}mapState(){if(this._folded)return{shapes:_e,selected:V,hideRestrictions:!1};if("background"===this._tool){const t=this._background?.mapPart();return{shapes:t?.shapes??_e,selected:V,hideRestrictions:!1,background:t?.background}}return"maps"===this._tool?{shapes:_e,selected:V,hideRestrictions:!1,override:this._preview}:"rooms"===this._tool?this._roomsTool.mapState():{shapes:this._shapes,selected:V,hideRestrictions:!0}}onMapTap(t){this._folded||"rooms"!==this._tool||this._roomsTool.onMapTap(t)}onShapeChange(t){this._folded||("background"!==t.style?"split"!==t.style?this._shapes.some(e=>e.id===t.id)&&this._edit(this._shapes.map(e=>e.id===t.id?t:e)):this._roomsTool.onSplitChange(t):this._background?.onFrameChange(t))}onShapeDelete(t){this._folded||("split"!==t.style?this._shapes.some(e=>e.id===t.id)&&this._edit(this._shapes.filter(e=>e.id!==t.id)):this._roomsTool.onSplitDelete())}onOverrideClose(){this.renderRoot.querySelector("dc-maps-panel")?.clearPreview(),this._preview=void 0}openRoom(t){this._setTool("rooms"),this._roomsTool.select(t)}_setTool(t){t!==this._tool&&this._background?.isDirty()&&!confirm(this.t("bg_discard_confirm"))||(this._tool=t,this._lastTool[le(t)]=t,this._folded=!1,this._preview=void 0,this._roomsTool.reset(),this._message=void 0)}_add(){if(!this.mapView)return;const[t,s]=this.mapView.centerMm();if("furniture"===this._tool){const i=nt.find(t=>t.type===this._furnitureType),[o,a]=this.model?this.model.toScreen(t,s):[0,0],r=this.model?.roomAt(o,a)??0;return void this._edit([...this._shapes,{id:e(),kind:"rect",style:"furniture",points:[t-i.w/2,s-i.h/2,t+i.w/2,s+i.h/2].map(Math.round),meta:{type:i.type,angle:0,scale:1,segmentId:r,furnitureId:-1,editType:0}}])}const i="wall"===this._tool||"threshold"===this._tool||"curtain"===this._tool?B(t,s,1e3,this._tool):K(t,s,1e3,this._tool);this._edit([...this._shapes,i])}_removeZone({floor:t,zone:e}){const{hass:s,device:i}=this;if(!s||!i||!confirm(this.t("delete_zone_confirm",{name:e.name})))return;const o=rt(this.localFloors?.[String(t)]??{}).filter(t=>t.id!==e.id);this._act(()=>ht(s,i.entry_id,t,o))}_discard(){this._dirty=!1,this.model&&(this._shapes=this._currentShapes()),this._message=void 0}async _save(){if(!this.hass||!this.device)return;if(this.model&&this._mapId!==this.model.floorId)return void(this._message={text:this.t("edit_map_changed"),error:!0});const t=this._mapId,e=this._base,s=this._shapes,i=this.model?Yt(e,this._currentShapes()):void 0,o=te(e,s,i??e);if(!o)return void(this._message={text:this.t("edit_changed_elsewhere"),error:!0});const a=At(o),r=((t,e)=>!t||!Nt(At(t),e))(i,a);if(r&&this.model?.angledZones&&!confirm(this.t("angled_zones_confirm")))return;const n=i&&Ot(i,this.model),h=Ot(o,this.model),d=t=>!!n&&JSON.stringify(n[t])!==JSON.stringify(h[t]);if((d("furnitures")||d("curtains"))&&!confirm(this.t("experimental_confirm")))return;const l={...d("furnitures")?{furnitures:h.furnitures}:{},...d("curtains")?{curtains:h.curtains}:{},...d("carpets")?{carpets:h.carpets,...this.model?.deletedCarpets?{deleted_carpets:this.model.deletedCarpets}:{}}:{},...d("thresholds")?{virtual_thresholds:h.thresholds}:{}};this._busy=!0,this._message=void 0;const _=s=>this._mapId===t&&this._saved(s,i??e,o);let c=!1;try{const i=[r?await dt(this.hass,this.device.entry_id,a,t):null];c=r,c&&_(Ct),Object.keys(l).length&&(i.push(await this._saveObjects(l,t)),_(Object.entries(ce).flatMap(([t,e])=>d(t)?[e]:[]))),d("cleaningZones")&&void 0!==t&&await ht(this.hass,this.device.entry_id,t,h.cleaningZones),this._message={text:this.t(i.some(t=>!1===t?.confirmed)?"saved_unconfirmed":"saved")},this._shapes===s?(this._shapes=o,this._dirty=!1):this._base===e&&(this._base=s),this._history=void 0}catch(t){const e=y(t,this.hass);this._message={text:c?this.t("saved_partial",{error:e}):this.t("error_prefix",{error:e}),error:!0}}finally{this._busy=!1}}async _saveObjects(t,e){try{return await lt(this.hass,this.device.entry_id,t,e)}catch(s){if("backup_failed"!==b(s)||!confirm(this.t("backup_failed_confirm",{error:y(s)})))throw s;return await lt(this.hass,this.device.entry_id,t,e,!0)}}async _toggleHistory(){if(this._history)return void(this._history=void 0);if(!this.hass||!this.device)return;await this._act(async()=>{this._history=await _t(this.hass,this.device.entry_id)},"")&&(this._message=void 0)}async _restore(t){if(!this.hass||!this.device)return;if(!confirm(this.t(this._dirty?"restore_discard_confirm":"restore_zones_confirm")))return;const e=t.angled?"restore_angled_confirm":this.model?.angledZones?"angled_zones_confirm":void 0;if(e&&!confirm(this.t(e)))return;const s=this._mapId;let i=!0;const o=await this._act(async()=>{i=!1!==(await ct(this.hass,this.device.entry_id,t.id))?.confirmed},this.t("restored"));if((!o||this._mapId===s)&&o){i||(this._message={text:this.t("saved_unconfirmed")}),this._dirty=!1,this._history=void 0;const e=this.model?this._currentShapes():this._shapes,s=Tt(t.data);this._saved(Ct,e,s),this._shapes=[...s,...e.filter(t=>!Ct.includes(t.style))]}}_control(t,e,s){const i=this.device?.entities[t]?.[e],o=i?this.hass?.states[i]:void 0;return this.hass&&pt(o)?mt(this.hass,o,s??ut(o,this.device)):Z}_cap(t){return!!this.device?.capabilities?.[t]}async _settingCall(t){return!(!this.hass||!this.device)&&this._act(()=>gt(this.hass,this.device.entry_id,t,this.model?.floorId),this.t("room_sent"))}_floorSelected(){return!!it(this.model?.floorId,this.vacuum)||(this._message={text:this.t("floor_not_selected"),error:!0},!1)}_renderRestrictions(){const t=this._shapes.filter(t=>t.style===this._tool).length,e={wall:this.t("add_wall"),"no-mop":this.t("add_no_mop"),carpet:this.t("add_carpet"),threshold:this.t("add_threshold"),curtain:this.t("add_curtain"),furniture:this.t("add_furniture")}[this._tool]??this.t("add_no_go"),s="furniture"===this._tool||"curtain"===this._tool;return $`
      ${s?$`<div class="message">${this.t("experimental_hint")}</div>`:Z}
      ${"furniture"===this._tool?$`<div class="item">
            <div class="grow title">${this.t("furniture_type")}</div>
            <select aria-label=${this.t("furniture_type")} @change=${t=>this._furnitureType=Number(t.target.value)}>
              ${nt.map(t=>$`<option value=${t.type} ?selected=${t.type===this._furnitureType}>${this.t(t.label)}</option>`)}
            </select>
          </div>`:Z}
      <div class="actions" style="align-items:center;justify-content:space-between">
        <span class="hint">${this.t("restrictions_count",{count:t})}</span>
        <button class="btn outline" @click=${this._add}>${k(C,18)} ${e}</button>
      </div>
      ${this._renderSaveRow()}
      ${"carpet"===this._tool?function(t){const{t:e}=t,s=t.model?.carpetInfo??[],i=t.cap("carpet_type"),o=t.cap("carpet_recognition");if(!s.length||!i&&!o)return Z;const a=[5,6,7,...t.cap("floor_mats")?[8]:[]],r=[0,1,2,3,4,5,6],n=async(e,s,i)=>t.floorSelected()&&t.settingCall({setting:e,carpet_id:s.id,object_type:s.objectType,value:i}),h=(s,i,o,a,r)=>$`<label class="item">
      <span class="grow sub">${s}</span>
      <select
        ?disabled=${t.busy}
        @change=${async t=>{const e=t.target;await r(Number(e.value))||(e.value=null==o?"":String(o))}}
      >
        ${null!=o&&i.includes(o)?Z:$`<option value="" selected disabled>—</option>`}
        ${i.map(t=>$`<option value=${t} .selected=${t===o}>${e(`${a}${t}`)}</option>`)}
      </select>
    </label>`;return $`
    <div class="row-label group">${e("carpets_title")}</div>
    ${s.map((s,d)=>$`<div class="list">
        <div class="item">
          <div class="grow title">${e("carpet_n",{n:d+1})}${((t,e)=>{if(!t)return"";const[s,i]=t.toScreen(e.x,e.y),o=t.rooms.find(e=>e.id===t.roomAt(s,i));return o?` · ${o.name}`:""})(t.model,s)}${0===s.objectType?$` <span class="sub">(${e("carpet_detected")})</span>`:Z}</div>
        </div>
        ${i?h(e("carpet_type_label"),a,s.type,"carpet_type_",t=>n("carpet_type",s,t)):Z}
        ${o?h(e("carpet_cleaning_label"),r,s.cleaning,"carpet_cleaning_",t=>n("carpet_cleaning",s,t)):Z}
      </div>`)}
  `}({t:(t,e)=>this.t(t,e),model:this.model,busy:this._busy,cap:t=>this._cap(t),floorSelected:()=>this._floorSelected(),settingCall:t=>this._settingCall(t)}):Z}
    `}_renderSaveRow(){const t=this._zonesTool.problem();return $`${t?$`<div class="hint" role="alert">${this.t(t)}</div>`:Z}
      <div class="actions">
        <button class="btn primary big" ?disabled=${!this._dirty||this._busy||!!t} @click=${this._save}>${k(x,18)} ${this.t("save")}</button>
        <button class="btn icon-only" title=${this.t("discard")} ?disabled=${!this._dirty} @click=${this._discard}>${k(I)}</button>
        <button class="btn icon-only" title=${this.t("history")} @click=${this._toggleHistory}>${k(vt)}</button>
      </div>
      ${this._history?function(t){const{t:e,model:s,mapId:i}=t,o=t.history.filter(t=>null!=t.map_id&&(void 0===i||t.map_id===i||!t.floor_key&&t.map_id===s?.mapId)),a=it(s?.floorId,t.vacuum);return $`
    <div class="row-label">${e("history_title")}</div>
    ${o.length&&!a?$`<div class="hint">${e("floor_not_selected")}</div>`:Z}
    ${o.length?$`<div class="list">
          ${o.map(s=>$`<div class="item">
              <div class="grow">
                <div class="title">${E(t.hass,s.ts,{dateStyle:"medium",timeStyle:"short"})}</div>
                <div class="sub">${e("history_counts",{no_go:s.data.zones.length,no_mop:s.data.no_mops.length,walls:s.data.walls.length})}</div>
              </div>
              <button class="btn" ?disabled=${t.busy||!a} @click=${()=>t.restore(s)}>${e("restore")}</button>
            </div>`)}
        </div>`:$`<div class="hint">${e("history_empty")}</div>`}
  `}({t:(t,e)=>this.t(t,e),hass:this.hass,model:this.model,vacuum:this.vacuum,mapId:this._mapId,history:this._history,busy:this._busy,restore:t=>{this._restore(t)}}):Z}`}render(){if(!ft(this.hass))return $`<div class="hint center">${this.t("admin_only")}</div>`;const t=[["no-go",this.t("tool_no_go")],...this._mopSupported?[["no-mop",this.t("tool_no_mop")]]:[],["wall",this.t("tool_wall")],...this.model?.carpets?[["carpet",this.t("tool_carpet")]]:[],...this.model?.virtualThresholds?[["threshold",this.t("tool_threshold")]]:[],...this.model?.furnituresSupported?[["furniture",this.t("tool_furniture")]]:[],...this.model?[["cleaning-zone",this.t("tool_cleaning_zone")]]:[],...this.model?.curtains?[["curtain",this.t("tool_curtain")]]:[],["rooms",this.t("tool_rooms")],["maps",this.t("tool_maps")],["background",this.t("tool_background")]],e=this._folded?void 0:le(this._tool),s=t=>e===t?this._folded=!0:this._setTool(this._lastTool[t]),i=(i,o,a)=>{const r=t.filter(([t])=>le(t)===i);return $`<div class="block">
        ${bt(this.t(o),void 0,this.t(a),e===i,`dc-edit-${i}`,()=>s(i))}
        ${yt(e===i,`dc-edit-${i}`,$`${$t(r.map(([t,e])=>({value:t,label:e})),this._tool,t=>this._setTool(t),this.t(o))}
            ${i===le(this._tool)?this._renderTool():Z}`)}
        ${i===le(this._tool)?P(this._message):Z}
      </div>`};return $`${i("zones","zone_tools_title","zone_tools_desc")} ${i("map","map_tools_title","map_tools_desc")}`}_renderTool(){return $`${"maps"===this._tool?$`<dc-maps-panel
            .hass=${this.hass}
            .device=${this.device}
            @preview=${t=>this._preview=t.detail}
          ></dc-maps-panel>`:"rooms"===this._tool?this._roomsTool.render():"background"===this._tool?$`<dc-background-editor
                .hass=${this.hass}
                .device=${this.device}
                .model=${this.model}
                .floor=${this.localFloor}
                @background-change=${()=>this.requestUpdate()}
              ></dc-background-editor>`:"cleaning-zone"===this._tool?this._zonesTool.render():this._renderRestrictions()}`}};pe.styles=s,o([r()],pe.prototype,"_tool",void 0),o([r()],pe.prototype,"_folded",void 0),o([n("dc-background-editor")],pe.prototype,"_background",void 0),o([r()],pe.prototype,"_shapes",void 0),o([r()],pe.prototype,"_dirty",void 0),o([r()],pe.prototype,"_history",void 0),o([r()],pe.prototype,"_preview",void 0),o([r()],pe.prototype,"_furnitureType",void 0),pe=o([h("dc-editor-section")],pe);export{pe as DcEditorSection};
