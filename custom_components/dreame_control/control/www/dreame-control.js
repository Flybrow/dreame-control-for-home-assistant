const t=/^(dc-|dreame-control-)/,e=window.customElements,o=e.define.bind(e);function s(t,e,o,s){var i,r=arguments.length,a=r<3?e:null===s?s=Object.getOwnPropertyDescriptor(e,o):s;if("object"==typeof Reflect&&"function"==typeof Reflect.decorate)a=Reflect.decorate(t,e,o,s);else for(var n=t.length-1;n>=0;n--)(i=t[n])&&(a=(r<3?i(a):r>3?i(e,o,a):i(e,o))||a);return r>3&&a&&Object.defineProperty(e,o,a),a}e.define=(s,i,r)=>{t.test(s)&&e.get(s)||o(s,i,r)},"function"==typeof SuppressedError&&SuppressedError;
/**
 * @license
 * Copyright 2019 Google LLC
 * SPDX-License-Identifier: BSD-3-Clause
 */
const i=globalThis,r=i.ShadowRoot&&(void 0===i.ShadyCSS||i.ShadyCSS.nativeShadow)&&"adoptedStyleSheets"in Document.prototype&&"replace"in CSSStyleSheet.prototype,a=Symbol(),n=new WeakMap;let l=class{constructor(t,e,o){if(this._$cssResult$=!0,o!==a)throw Error("CSSResult is not constructable. Use `unsafeCSS` or `css` instead.");this.cssText=t,this.t=e}get styleSheet(){let t=this.o;const e=this.t;if(r&&void 0===t){const o=void 0!==e&&1===e.length;o&&(t=n.get(e)),void 0===t&&((this.o=t=new CSSStyleSheet).replaceSync(this.cssText),o&&n.set(e,t))}return t}toString(){return this.cssText}};const c=(t,...e)=>{const o=1===t.length?t[0]:e.reduce((e,o,s)=>e+(t=>{if(!0===t._$cssResult$)return t.cssText;if("number"==typeof t)return t;throw Error("Value passed to 'css' function must be a 'css' function result: "+t+". Use 'unsafeCSS' to pass non-literal values, but take care to ensure page security.")})(o)+t[s+1],t[0]);return new l(o,t,a)},d=r?t=>t:t=>t instanceof CSSStyleSheet?(t=>{let e="";for(const o of t.cssRules)e+=o.cssText;return(t=>new l("string"==typeof t?t:t+"",void 0,a))(e)})(t):t,{is:h,defineProperty:p,getOwnPropertyDescriptor:u,getOwnPropertyNames:m,getOwnPropertySymbols:_,getPrototypeOf:g}=Object,b=globalThis,f=b.trustedTypes,v=f?f.emptyScript:"",y=b.reactiveElementPolyfillSupport,w=(t,e)=>t,x={toAttribute(t,e){switch(e){case Boolean:t=t?v:null;break;case Object:case Array:t=null==t?t:JSON.stringify(t)}return t},fromAttribute(t,e){let o=t;switch(e){case Boolean:o=null!==t;break;case Number:o=null===t?null:Number(t);break;case Object:case Array:try{o=JSON.parse(t)}catch(t){o=null}}return o}},$=(t,e)=>!h(t,e),k={attribute:!0,type:String,converter:x,reflect:!1,useDefault:!1,hasChanged:$};
/**
 * @license
 * Copyright 2017 Google LLC
 * SPDX-License-Identifier: BSD-3-Clause
 */Symbol.metadata??=Symbol("metadata"),b.litPropertyMetadata??=new WeakMap;let C=class extends HTMLElement{static addInitializer(t){this._$Ei(),(this.l??=[]).push(t)}static get observedAttributes(){return this.finalize(),this._$Eh&&[...this._$Eh.keys()]}static createProperty(t,e=k){if(e.state&&(e.attribute=!1),this._$Ei(),this.prototype.hasOwnProperty(t)&&((e=Object.create(e)).wrapped=!0),this.elementProperties.set(t,e),!e.noAccessor){const o=Symbol(),s=this.getPropertyDescriptor(t,o,e);void 0!==s&&p(this.prototype,t,s)}}static getPropertyDescriptor(t,e,o){const{get:s,set:i}=u(this.prototype,t)??{get(){return this[e]},set(t){this[e]=t}};return{get:s,set(e){const r=s?.call(this);i?.call(this,e),this.requestUpdate(t,r,o)},configurable:!0,enumerable:!0}}static getPropertyOptions(t){return this.elementProperties.get(t)??k}static _$Ei(){if(this.hasOwnProperty(w("elementProperties")))return;const t=g(this);t.finalize(),void 0!==t.l&&(this.l=[...t.l]),this.elementProperties=new Map(t.elementProperties)}static finalize(){if(this.hasOwnProperty(w("finalized")))return;if(this.finalized=!0,this._$Ei(),this.hasOwnProperty(w("properties"))){const t=this.properties,e=[...m(t),..._(t)];for(const o of e)this.createProperty(o,t[o])}const t=this[Symbol.metadata];if(null!==t){const e=litPropertyMetadata.get(t);if(void 0!==e)for(const[t,o]of e)this.elementProperties.set(t,o)}this._$Eh=new Map;for(const[t,e]of this.elementProperties){const o=this._$Eu(t,e);void 0!==o&&this._$Eh.set(o,t)}this.elementStyles=this.finalizeStyles(this.styles)}static finalizeStyles(t){const e=[];if(Array.isArray(t)){const o=new Set(t.flat(1/0).reverse());for(const t of o)e.unshift(d(t))}else void 0!==t&&e.push(d(t));return e}static _$Eu(t,e){const o=e.attribute;return!1===o?void 0:"string"==typeof o?o:"string"==typeof t?t.toLowerCase():void 0}constructor(){super(),this._$Ep=void 0,this.isUpdatePending=!1,this.hasUpdated=!1,this._$Em=null,this._$Ev()}_$Ev(){this._$ES=new Promise(t=>this.enableUpdating=t),this._$AL=new Map,this._$E_(),this.requestUpdate(),this.constructor.l?.forEach(t=>t(this))}addController(t){(this._$EO??=new Set).add(t),void 0!==this.renderRoot&&this.isConnected&&t.hostConnected?.()}removeController(t){this._$EO?.delete(t)}_$E_(){const t=new Map,e=this.constructor.elementProperties;for(const o of e.keys())this.hasOwnProperty(o)&&(t.set(o,this[o]),delete this[o]);t.size>0&&(this._$Ep=t)}createRenderRoot(){const t=this.shadowRoot??this.attachShadow(this.constructor.shadowRootOptions);return((t,e)=>{if(r)t.adoptedStyleSheets=e.map(t=>t instanceof CSSStyleSheet?t:t.styleSheet);else for(const o of e){const e=document.createElement("style"),s=i.litNonce;void 0!==s&&e.setAttribute("nonce",s),e.textContent=o.cssText,t.appendChild(e)}})(t,this.constructor.elementStyles),t}connectedCallback(){this.renderRoot??=this.createRenderRoot(),this.enableUpdating(!0),this._$EO?.forEach(t=>t.hostConnected?.())}enableUpdating(t){}disconnectedCallback(){this._$EO?.forEach(t=>t.hostDisconnected?.())}attributeChangedCallback(t,e,o){this._$AK(t,o)}_$ET(t,e){const o=this.constructor.elementProperties.get(t),s=this.constructor._$Eu(t,o);if(void 0!==s&&!0===o.reflect){const i=(void 0!==o.converter?.toAttribute?o.converter:x).toAttribute(e,o.type);this._$Em=t,null==i?this.removeAttribute(s):this.setAttribute(s,i),this._$Em=null}}_$AK(t,e){const o=this.constructor,s=o._$Eh.get(t);if(void 0!==s&&this._$Em!==s){const t=o.getPropertyOptions(s),i="function"==typeof t.converter?{fromAttribute:t.converter}:void 0!==t.converter?.fromAttribute?t.converter:x;this._$Em=s;const r=i.fromAttribute(e,t.type);this[s]=r??this._$Ej?.get(s)??r,this._$Em=null}}requestUpdate(t,e,o,s=!1,i){if(void 0!==t){const r=this.constructor;if(!1===s&&(i=this[t]),o??=r.getPropertyOptions(t),!((o.hasChanged??$)(i,e)||o.useDefault&&o.reflect&&i===this._$Ej?.get(t)&&!this.hasAttribute(r._$Eu(t,o))))return;this.C(t,e,o)}!1===this.isUpdatePending&&(this._$ES=this._$EP())}C(t,e,{useDefault:o,reflect:s,wrapped:i},r){o&&!(this._$Ej??=new Map).has(t)&&(this._$Ej.set(t,r??e??this[t]),!0!==i||void 0!==r)||(this._$AL.has(t)||(this.hasUpdated||o||(e=void 0),this._$AL.set(t,e)),!0===s&&this._$Em!==t&&(this._$Eq??=new Set).add(t))}async _$EP(){this.isUpdatePending=!0;try{await this._$ES}catch(t){Promise.reject(t)}const t=this.scheduleUpdate();return null!=t&&await t,!this.isUpdatePending}scheduleUpdate(){return this.performUpdate()}performUpdate(){if(!this.isUpdatePending)return;if(!this.hasUpdated){if(this.renderRoot??=this.createRenderRoot(),this._$Ep){for(const[t,e]of this._$Ep)this[t]=e;this._$Ep=void 0}const t=this.constructor.elementProperties;if(t.size>0)for(const[e,o]of t){const{wrapped:t}=o,s=this[e];!0!==t||this._$AL.has(e)||void 0===s||this.C(e,void 0,o,s)}}let t=!1;const e=this._$AL;try{t=this.shouldUpdate(e),t?(this.willUpdate(e),this._$EO?.forEach(t=>t.hostUpdate?.()),this.update(e)):this._$EM()}catch(e){throw t=!1,this._$EM(),e}t&&this._$AE(e)}willUpdate(t){}_$AE(t){this._$EO?.forEach(t=>t.hostUpdated?.()),this.hasUpdated||(this.hasUpdated=!0,this.firstUpdated(t)),this.updated(t)}_$EM(){this._$AL=new Map,this.isUpdatePending=!1}get updateComplete(){return this.getUpdateComplete()}getUpdateComplete(){return this._$ES}shouldUpdate(t){return!0}update(t){this._$Eq&&=this._$Eq.forEach(t=>this._$ET(t,this[t])),this._$EM()}updated(t){}firstUpdated(t){}};C.elementStyles=[],C.shadowRootOptions={mode:"open"},C[w("elementProperties")]=new Map,C[w("finalized")]=new Map,y?.({ReactiveElement:C}),(b.reactiveElementVersions??=[]).push("2.1.2");
/**
 * @license
 * Copyright 2017 Google LLC
 * SPDX-License-Identifier: BSD-3-Clause
 */
const A=globalThis,M=t=>t,S=A.trustedTypes,z=S?S.createPolicy("lit-html",{createHTML:t=>t}):void 0,L="$lit$",T=`lit$${Math.random().toFixed(9).slice(2)}$`,H="?"+T,E=`<${H}>`,D=document,N=()=>D.createComment(""),V=t=>null===t||"object"!=typeof t&&"function"!=typeof t,R=Array.isArray,P="[ \t\n\f\r]",I=/<(?:(!--|\/[^a-zA-Z])|(\/?[a-zA-Z][^>\s]*)|(\/?$))/g,O=/-->/g,j=/>/g,U=RegExp(`>|${P}(?:([^\\s"'>=/]+)(${P}*=${P}*(?:[^ \t\n\f\r"'\`<>=]|("|')|))|$)`,"g"),F=/'/g,W=/"/g,q=/^(?:script|style|textarea|title)$/i,Z=t=>(e,...o)=>({_$litType$:t,strings:e,values:o}),B=Z(1),K=Z(2),G=Symbol.for("lit-noChange"),Y=Symbol.for("lit-nothing"),X=new WeakMap,J=D.createTreeWalker(D,129);function Q(t,e){if(!R(t)||!t.hasOwnProperty("raw"))throw Error("invalid template strings array");return void 0!==z?z.createHTML(e):e}const tt=(t,e)=>{const o=t.length-1,s=[];let i,r=2===e?"<svg>":3===e?"<math>":"",a=I;for(let e=0;e<o;e++){const o=t[e];let n,l,c=-1,d=0;for(;d<o.length&&(a.lastIndex=d,l=a.exec(o),null!==l);)d=a.lastIndex,a===I?"!--"===l[1]?a=O:void 0!==l[1]?a=j:void 0!==l[2]?(q.test(l[2])&&(i=RegExp("</"+l[2],"g")),a=U):void 0!==l[3]&&(a=U):a===U?">"===l[0]?(a=i??I,c=-1):void 0===l[1]?c=-2:(c=a.lastIndex-l[2].length,n=l[1],a=void 0===l[3]?U:'"'===l[3]?W:F):a===W||a===F?a=U:a===O||a===j?a=I:(a=U,i=void 0);const h=a===U&&t[e+1].startsWith("/>")?" ":"";r+=a===I?o+E:c>=0?(s.push(n),o.slice(0,c)+L+o.slice(c)+T+h):o+T+(-2===c?e:h)}return[Q(t,r+(t[o]||"<?>")+(2===e?"</svg>":3===e?"</math>":"")),s]};class et{constructor({strings:t,_$litType$:e},o){let s;this.parts=[];let i=0,r=0;const a=t.length-1,n=this.parts,[l,c]=tt(t,e);if(this.el=et.createElement(l,o),J.currentNode=this.el.content,2===e||3===e){const t=this.el.content.firstChild;t.replaceWith(...t.childNodes)}for(;null!==(s=J.nextNode())&&n.length<a;){if(1===s.nodeType){if(s.hasAttributes())for(const t of s.getAttributeNames())if(t.endsWith(L)){const e=c[r++],o=s.getAttribute(t).split(T),a=/([.?@])?(.*)/.exec(e);n.push({type:1,index:i,name:a[2],strings:o,ctor:"."===a[1]?at:"?"===a[1]?nt:"@"===a[1]?lt:rt}),s.removeAttribute(t)}else t.startsWith(T)&&(n.push({type:6,index:i}),s.removeAttribute(t));if(q.test(s.tagName)){const t=s.textContent.split(T),e=t.length-1;if(e>0){s.textContent=S?S.emptyScript:"";for(let o=0;o<e;o++)s.append(t[o],N()),J.nextNode(),n.push({type:2,index:++i});s.append(t[e],N())}}}else if(8===s.nodeType)if(s.data===H)n.push({type:2,index:i});else{let t=-1;for(;-1!==(t=s.data.indexOf(T,t+1));)n.push({type:7,index:i}),t+=T.length-1}i++}}static createElement(t,e){const o=D.createElement("template");return o.innerHTML=t,o}}function ot(t,e,o=t,s){if(e===G)return e;let i=void 0!==s?o._$Co?.[s]:o._$Cl;const r=V(e)?void 0:e._$litDirective$;return i?.constructor!==r&&(i?._$AO?.(!1),void 0===r?i=void 0:(i=new r(t),i._$AT(t,o,s)),void 0!==s?(o._$Co??=[])[s]=i:o._$Cl=i),void 0!==i&&(e=ot(t,i._$AS(t,e.values),i,s)),e}let st=class{constructor(t,e){this._$AV=[],this._$AN=void 0,this._$AD=t,this._$AM=e}get parentNode(){return this._$AM.parentNode}get _$AU(){return this._$AM._$AU}u(t){const{el:{content:e},parts:o}=this._$AD,s=(t?.creationScope??D).importNode(e,!0);J.currentNode=s;let i=J.nextNode(),r=0,a=0,n=o[0];for(;void 0!==n;){if(r===n.index){let e;2===n.type?e=new it(i,i.nextSibling,this,t):1===n.type?e=new n.ctor(i,n.name,n.strings,this,t):6===n.type&&(e=new ct(i,this,t)),this._$AV.push(e),n=o[++a]}r!==n?.index&&(i=J.nextNode(),r++)}return J.currentNode=D,s}p(t){let e=0;for(const o of this._$AV)void 0!==o&&(void 0!==o.strings?(o._$AI(t,o,e),e+=o.strings.length-2):o._$AI(t[e])),e++}};class it{get _$AU(){return this._$AM?._$AU??this._$Cv}constructor(t,e,o,s){this.type=2,this._$AH=Y,this._$AN=void 0,this._$AA=t,this._$AB=e,this._$AM=o,this.options=s,this._$Cv=s?.isConnected??!0}get parentNode(){let t=this._$AA.parentNode;const e=this._$AM;return void 0!==e&&11===t?.nodeType&&(t=e.parentNode),t}get startNode(){return this._$AA}get endNode(){return this._$AB}_$AI(t,e=this){t=ot(this,t,e),V(t)?t===Y||null==t||""===t?(this._$AH!==Y&&this._$AR(),this._$AH=Y):t!==this._$AH&&t!==G&&this._(t):void 0!==t._$litType$?this.$(t):void 0!==t.nodeType?this.T(t):(t=>R(t)||"function"==typeof t?.[Symbol.iterator])(t)?this.k(t):this._(t)}O(t){return this._$AA.parentNode.insertBefore(t,this._$AB)}T(t){this._$AH!==t&&(this._$AR(),this._$AH=this.O(t))}_(t){this._$AH!==Y&&V(this._$AH)?this._$AA.nextSibling.data=t:this.T(D.createTextNode(t)),this._$AH=t}$(t){const{values:e,_$litType$:o}=t,s="number"==typeof o?this._$AC(t):(void 0===o.el&&(o.el=et.createElement(Q(o.h,o.h[0]),this.options)),o);if(this._$AH?._$AD===s)this._$AH.p(e);else{const t=new st(s,this),o=t.u(this.options);t.p(e),this.T(o),this._$AH=t}}_$AC(t){let e=X.get(t.strings);return void 0===e&&X.set(t.strings,e=new et(t)),e}k(t){R(this._$AH)||(this._$AH=[],this._$AR());const e=this._$AH;let o,s=0;for(const i of t)s===e.length?e.push(o=new it(this.O(N()),this.O(N()),this,this.options)):o=e[s],o._$AI(i),s++;s<e.length&&(this._$AR(o&&o._$AB.nextSibling,s),e.length=s)}_$AR(t=this._$AA.nextSibling,e){for(this._$AP?.(!1,!0,e);t!==this._$AB;){const e=M(t).nextSibling;M(t).remove(),t=e}}setConnected(t){void 0===this._$AM&&(this._$Cv=t,this._$AP?.(t))}}class rt{get tagName(){return this.element.tagName}get _$AU(){return this._$AM._$AU}constructor(t,e,o,s,i){this.type=1,this._$AH=Y,this._$AN=void 0,this.element=t,this.name=e,this._$AM=s,this.options=i,o.length>2||""!==o[0]||""!==o[1]?(this._$AH=Array(o.length-1).fill(new String),this.strings=o):this._$AH=Y}_$AI(t,e=this,o,s){const i=this.strings;let r=!1;if(void 0===i)t=ot(this,t,e,0),r=!V(t)||t!==this._$AH&&t!==G,r&&(this._$AH=t);else{const s=t;let a,n;for(t=i[0],a=0;a<i.length-1;a++)n=ot(this,s[o+a],e,a),n===G&&(n=this._$AH[a]),r||=!V(n)||n!==this._$AH[a],n===Y?t=Y:t!==Y&&(t+=(n??"")+i[a+1]),this._$AH[a]=n}r&&!s&&this.j(t)}j(t){t===Y?this.element.removeAttribute(this.name):this.element.setAttribute(this.name,t??"")}}class at extends rt{constructor(){super(...arguments),this.type=3}j(t){this.element[this.name]=t===Y?void 0:t}}class nt extends rt{constructor(){super(...arguments),this.type=4}j(t){this.element.toggleAttribute(this.name,!!t&&t!==Y)}}class lt extends rt{constructor(t,e,o,s,i){super(t,e,o,s,i),this.type=5}_$AI(t,e=this){if((t=ot(this,t,e,0)??Y)===G)return;const o=this._$AH,s=t===Y&&o!==Y||t.capture!==o.capture||t.once!==o.once||t.passive!==o.passive,i=t!==Y&&(o===Y||s);s&&this.element.removeEventListener(this.name,this,o),i&&this.element.addEventListener(this.name,this,t),this._$AH=t}handleEvent(t){"function"==typeof this._$AH?this._$AH.call(this.options?.host??this.element,t):this._$AH.handleEvent(t)}}class ct{constructor(t,e,o){this.element=t,this.type=6,this._$AN=void 0,this._$AM=e,this.options=o}get _$AU(){return this._$AM._$AU}_$AI(t){ot(this,t)}}const dt=A.litHtmlPolyfillSupport;dt?.(et,it),(A.litHtmlVersions??=[]).push("3.3.3");const ht=globalThis;
/**
 * @license
 * Copyright 2017 Google LLC
 * SPDX-License-Identifier: BSD-3-Clause
 */let pt=class extends C{constructor(){super(...arguments),this.renderOptions={host:this},this._$Do=void 0}createRenderRoot(){const t=super.createRenderRoot();return this.renderOptions.renderBefore??=t.firstChild,t}update(t){const e=this.render();this.hasUpdated||(this.renderOptions.isConnected=this.isConnected),super.update(t),this._$Do=((t,e,o)=>{const s=o?.renderBefore??e;let i=s._$litPart$;if(void 0===i){const t=o?.renderBefore??null;s._$litPart$=i=new it(e.insertBefore(N(),t),t,void 0,o??{})}return i._$AI(t),i})(e,this.renderRoot,this.renderOptions)}connectedCallback(){super.connectedCallback(),this._$Do?.setConnected(!0)}disconnectedCallback(){super.disconnectedCallback(),this._$Do?.setConnected(!1)}render(){return G}};pt._$litElement$=!0,pt.finalized=!0,ht.litElementHydrateSupport?.({LitElement:pt});const ut=ht.litElementPolyfillSupport;ut?.({LitElement:pt}),(ht.litElementVersions??=[]).push("4.2.2");
/**
 * @license
 * Copyright 2017 Google LLC
 * SPDX-License-Identifier: BSD-3-Clause
 */
const mt=t=>(e,o)=>{void 0!==o?o.addInitializer(()=>{customElements.define(t,e)}):customElements.define(t,e)},_t={attribute:!0,type:String,converter:x,reflect:!1,hasChanged:$},gt=(t=_t,e,o)=>{const{kind:s,metadata:i}=o;let r=globalThis.litPropertyMetadata.get(i);if(void 0===r&&globalThis.litPropertyMetadata.set(i,r=new Map),"setter"===s&&((t=Object.create(t)).wrapped=!0),r.set(o.name,t),"accessor"===s){const{name:s}=o;return{set(o){const i=e.get.call(this);e.set.call(this,o),this.requestUpdate(s,i,t,!0,o)},init(e){return void 0!==e&&this.C(s,void 0,t,e),e}}}if("setter"===s){const{name:s}=o;return function(o){const i=this[s];e.call(this,o),this.requestUpdate(s,i,t,!0,o)}}throw Error("Unsupported decorator location: "+s)};
/**
 * @license
 * Copyright 2017 Google LLC
 * SPDX-License-Identifier: BSD-3-Clause
 */function bt(t){return(e,o)=>"object"==typeof o?gt(t,e,o):((t,e,o)=>{const s=e.hasOwnProperty(o);return e.constructor.createProperty(o,t),s?Object.getOwnPropertyDescriptor(e,o):void 0})(t,e,o)}
/**
 * @license
 * Copyright 2017 Google LLC
 * SPDX-License-Identifier: BSD-3-Clause
 */function ft(t){return bt({...t,state:!0,attribute:!1})}
/**
 * @license
 * Copyright 2017 Google LLC
 * SPDX-License-Identifier: BSD-3-Clause
 */
/**
 * @license
 * Copyright 2017 Google LLC
 * SPDX-License-Identifier: BSD-3-Clause
 */
function vt(t,e){return(e,o,s)=>((t,e,o)=>(o.configurable=!0,o.enumerable=!0,Reflect.decorate&&"object"!=typeof e&&Object.defineProperty(t,e,o),o))(e,o,{get(){return(e=>e.renderRoot?.querySelector(t)??null)(this)}})}const yt={title:"Dreame Control",no_device:"No Dreame Control device configured.",loading_map:"Loading map…",view_3d:"3D view",map_native:"Native map (image from the vacuum integration)",map_tools:"Map tools",tab_load_failed:"This tab could not be loaded (connection lost, or Dreame Control was updated).",loading:"Loading…",update_available:"Dreame Control has been updated.",reload:"Reload",backup_failed_confirm:"The robot could not back up its map ({error}). Apply the change anyway, without a backup?",empty_map:"No map available yet.",map_error:"Unable to load the map.",map_stale:"Map not up to date: retrying",mode_all:"Full clean",mode_rooms:"Rooms",mode_zone:"Zone",mode_named_zones:"Named zones",select_named_zones:"Named cleaning zones of this floor (up to 5):",named_zone_missing:"“{zone}” no longer exists on this floor (renamed or deleted): remove it, or the cleaning will be refused.",add_zone:"Add zone",clean_zones:"Clean {count} zone(s)",zone_hint:"Add a zone, then move and resize it on the map, or tap a named zone, a piece of furniture or a rug",passes:"Passes",start:"Start",resume:"Resume",pause:"Pause",stop:"Stop",dock:"Dock",clean_rooms:"Clean {count} room(s)",select_rooms:"Tap rooms on the map",suction:"Suction",battery:"Battery",area:"Area",duration:"Time",device:"Device",card_name:"Dreame Control",card_description:"Live map and full control of a Dreame robot vacuum.",section_clean:"Control",section_edit:"Map & zones",section_schedules:"Schedules",error_prefix:"Error: {error}",error_running:"Not available while the robot is cleaning.",error_already_running:"The switch is already running.",import_zones_no_map:"This backup does not say which map its zones were drawn on: restore them on the current map anyway?",import_done_skipped:"Imported. {count} schedule(s) skipped (already present, edited in Home Assistant, or rooms/zones of another robot).",angled_zones_confirm:"This map has tilted zones: the robot only accepts straight zones from Home Assistant, so saving will straighten them. Continue?",restore_discard_confirm:"Restoring this version discards your unsaved changes. Continue?",restore_zones_confirm:"Replace the robot's current zones and walls with those of this version?",hours_short:"{count} h",unit_hours:"h",schedule_run_other_map:"This schedule cleans rooms of another map: select that map on the robot first.",admin_only_schedules:"Only an administrator can create or edit schedules.",schedule_time:"Start time",schedule_locked_other_map:"Rooms and zones of this schedule belong to another map: only time, days and options can be changed here.",remote_failed:"The robot did not respond to the remote: {error}",remote_label:"Remote control: hold and drag the button, or use the arrow keys (or W A S D)",error_offline:"The robot is offline.",error_busy:"Another map change is in progress, try again in a moment.",error_reloaded:"The integration was reloaded during the change: nothing was sent, try again.",error_refused:"The robot refused the change.",unsaved_confirm:"You have unsaved changes. Leave this tab anyway?",edit_map_changed:"The map changed while you were editing: your unsaved changes were discarded.",error_other_map:"The map changed while you were editing: check it and try again.",floor_not_selected:"The floor shown is not the one selected on the robot: select it on the robot first.",error_other_floor:"This version belongs to another floor: select that floor on the robot first.",error_recovery_gone:"The robot replaced this version with the new backup: choose another one.",error_recovery_changed:"The robot's list of versions has changed since it was displayed: check the list again, then retry.",error_not_found:"Not found (robot, map or version)",error_duplicate_name:"Zone name already used (here or on another floor)",error_map_unavailable:"The robot's map is not loaded yet: try again in a moment",error_invalid_format:"Incomplete or invalid request",error_failed:"The action failed",error_partial:"Only part of the change was applied",error_backup_failed:"The robot could not back up its map",admin_only:"Only an administrator can change this.",admin_only_settings:"Notifications, backups and the switch from Dreame Vacuum are reserved for administrators.",restore_without_backup_confirm:"Backing up the map before restoring failed ({error}). Restore anyway, without a backup?",migration_resume:"The switch from Dreame Vacuum was interrupted. Finish it now ({count} entities to rename)?",hist_shortcut:"Shortcut",hist_summon_clean:"Summoned clean",import_zones_other_robot:"Zones and walls come from another robot: they cannot be imported here.",import_zones_other_map:"Zones and walls were drawn on another map: select that map first.",import_partial:"Import stopped after {done} of {total} schedule(s): {error}",import_skipped:"{count} schedule(s) of the file cannot be read and will be skipped.",saved:"Saved. The map updates within a few seconds.",saved_unconfirmed:"Sent. The robot has not confirmed it yet: the map will show it once it does.",saved_partial:"Zones and walls were saved, but not everything else: {error}",restored:"Restored. The map updates within a few seconds.",room_sent:"Sent to the robot. The map updates within a few seconds.",tool_no_go:"No-go",tool_no_mop:"No-mop",tool_wall:"Walls",tool_rooms:"Rooms",add_no_go:"No-go zone",add_no_mop:"No-mop zone",add_wall:"Wall",restrictions_count:"{count} on the map",save:"Save",discard:"Discard changes",history:"History",history_title:"Previous versions (saved before each change)",history_counts:"{no_go} no-go · {no_mop} no-mop · {walls} walls",history_empty:"No previous version yet.",restore:"Restore",rooms_hint:"Tap one room to rename or split it, two adjacent rooms to merge them.",rename:"Rename",split:"Split",merge:"Merge",split_hint:"Place the dashed line across the room where it must be split.",merge_hint:"Merge {rooms} into one room?",apply:"Apply",cancel:"Cancel",order_title:"Cleaning order",order_set:"Set the order",order_hint:"Tap the rooms in the order you want. Rooms you skip follow, in their current order.",order_none:"No order set: the robot chooses.",order_saved:"Order sent to the robot.",rooms_safety:"The robot keeps previous copies of its map (recovery maps) to undo a change.",every_day:"Every day",zones_count:"{count} zone(s)",run_now:"Run now",edit:"Edit",delete:"Delete",no_schedule:"No schedule yet.",new_schedule:"New schedule",schedule_name:"Name (optional)",what:"What",rooms_selected:"{count} room(s) selected on the map",unchanged:"Unchanged",delete_schedule_confirm:"Delete this schedule?",schedule_started:"Schedule started.",schedule_started_wait:"Schedule started: it waits until the house is empty (up to {hours} h) before cleaning.",section_settings:"Settings",section_maintenance:"Care",back_to_live:"Live",group_dnd:"Do not disturb",group_station:"Station",group_carpet:"Carpets",group_cleaning:"Cleaning",group_sound:"Sound",group_map:"Map",group_security:"Security & lights",group_other:"Other",confirm_action:"Run “{action}”?",consumables:"Consumables",hours_left:"{hours} h left",reset:"Reset",confirm_reset:"Reset “{name}” after replacing it?",statistics:"Statistics",total_area:"Total area",total_time:"Total time",total_count:"Cleanings",first_clean:"First cleaning",today:"Today",yesterday:"Yesterday",hist_week:"Last 7 days",hist_count_one:"clean",hist_count:"cleans",hist_cancelled:"cancelled start",hist_show_cancelled:"Show cancelled starts ({count})",hist_hide_cancelled:"Hide cancelled starts",hist_started_by:"Started by {who}",hist_started_robot:"Started outside Home Assistant (robot or Dreame app)",hist_stopped_by:"stopped by {who}",hist_stopped_robot:"stopped by the robot or outside Home Assistant",hist_script:"the script {name}",hist_a_script:"a script",hist_automation:"the automation {name}",hist_user_script:"{who} ({name})",hist_someone:"a user",hist_pauses_one:"1 pause",hist_pauses:"{count} pauses",hist_reason:"Reason given by the robot: {reason}",history_none:"No cleaning recorded yet.",history_tap:"Tap a cleaning to see its map and path.",hist_cleaning:"Full clean",hist_room_cleaning:"Rooms",hist_zone_cleaning:"Zone",hist_spot_cleaning:"Spot",hist_fast_mapping:"Mapping",hist_cruising:"Patrol",completed:"Completed",interrupted:"Interrupted",room_settings:"Room settings",room_settings_off:"Turn on custom room settings to set suction and passes per room.",tool_maps:"Maps",map_n:"Map {n}",map_active:"Active map",use_map:"Use",delete_map_confirm:"Delete the map “{name}”? This cannot be undone: its rooms, zones, walls and recovery versions will be lost.",delete_map_confirm_schedules:"Delete the map “{name}”? This cannot be undone: its rooms, zones, walls and recovery versions will be lost. {count} room or zone schedule(s) of this map will never run again: delete or change them afterwards.",recovery_title:"Previous versions kept by the robot — {name}",recovery_edited:"After an edit",recovery_backup:"Backup",recovery_original:"Original",preview:"Preview",restore_map_confirm:"Replace the current map with this version? Zones, walls and rooms of that version come back.",map_restored:"Map restored. It updates within a few seconds.",maps_running:"Map actions are unavailable while the robot is cleaning.",fast_mapping:"New fast mapping",fast_mapping_confirm:"Start a fast mapping? The robot explores the home to build a new map. Without multi-floor maps, the new map will REPLACE the current one (rooms, zones, walls) once you keep it: this cannot be undone, and the old map's recovery versions will be lost.",fast_mapping_started:"Fast mapping started.",shortcuts:"Shortcuts",remote_control:"Remote control",remote_hint:"Hold and drag the button: up/down to move, left/right to turn. Release to stop. The robot does not report its position while driven by hand: the map updates again at the next cleaning.",no_photo:"No photo for this obstacle.",obstacle_ignore:"Ignore this obstacle",obstacle_unignore:"Stop ignoring it",obstacle_ignored_auto:"Ignored automatically by the robot",carpets_title:"Carpets",carpet_n:"Carpet {n}",carpet_detected:"detected",carpet_type_label:"Type",carpet_cleaning_label:"Cleaning",carpet_type_5:"Medium pile",carpet_type_6:"Low pile",carpet_type_7:"Carpet",carpet_type_8:"Thin floor mat",carpet_cleaning_0:"Default",carpet_cleaning_1:"Avoid",carpet_cleaning_2:"Adapt",carpet_cleaning_3:"Remove the mop",carpet_cleaning_4:"Adapt without route",carpet_cleaning_5:"Vacuum and mop",carpet_cleaning_6:"Ignore",shortcut_rename_prompt:"New name for “{name}”:",shortcut_delete_confirm:"Delete the shortcut “{name}”?",full_mapping:"New map (full mapping)",full_mapping_confirm:"Start a full mapping? The robot cleans the whole home to build a new map. Without multi-floor maps, the new map will REPLACE the current one (rooms, zones, walls) once you keep it: this cannot be undone, and the old map's recovery versions will be lost.",full_mapping_started:"Full mapping started.",router_here:"The Wi-Fi router is here",settings_search:"Search settings",settings_no_match:"No setting matches “{text}”.",obstacle_label:"Detected obstacle",tool_carpet:"Carpets",tool_threshold:"Thresholds",add_carpet:"Carpet",add_threshold:"Threshold",obs_scale:"Scale",obs_thread:"Thread",obs_wire:"Cable",obs_toy:"Toy",obs_shoes:"Shoes",obs_sock:"Sock",obs_pet_waste:"Pet waste",obs_trash_can:"Trash can",obs_fabric:"Fabric",obs_power_strip:"Power strip",obs_stain:"Liquid stain",obs_pet:"Pet",obs_food_bowl:"Food bowl",obs_pet_bed:"Pet bed",obs_other:"Obstacle",how_to_fix:"How to fix",clear_warning:"Clear",recovery_auto:"Automatic copy",temp_map_title:"New map created",temp_map_text:"The mapping is finished. The robot is waiting for your choice: keep this new map (shown below) or go back to the previous one.",temp_map_keep:"Keep the new map",temp_map_discard:"Back to the previous map",temp_map_keep_confirm:"Keep the new map? It replaces the previous map for good (rooms, names, zones and walls must be set again).",temp_map_discard_confirm:"Discard the new map and go back to the previous one?",migration_title:"Replace Dreame Vacuum",migration_text:"“{source}” still controls this robot. Switching removes it and gives its {count} entity IDs that have an equivalent (with names, icons, areas and labels) to Dreame Control: the states, attributes and services of these entities stay available under the same ID (not the dreame_vacuum_* events). Entities without an equivalent disappear with it. The switch also updates the robot's automations that use the current Dreame Control IDs, dreame_vacuum.* actions (replaced with dreame_control.*) or this robot's dreame_vacuum_* events (replaced with dreame_control_*). To change by hand: automations that go through the Dreame Vacuum device (device triggers, conditions or actions), those written in YAML, and scripts and dashboards that use these actions, these events or the current Dreame Control IDs.",migration_automations:"{count} automation(s) use the current Dreame Control IDs or dreame_vacuum* actions and events: the switch will update them.",migration_automations_manual:"{count} automation(s) must be checked and changed by hand (written in YAML, or going through the Dreame Vacuum device, or through a dreame_vacuum* action or event the switch cannot carry over):",migration_automations_unreadable:"The robot's automations could not be read ({error}): the switch will not be able to fix them.",migration_confirm_without_automations:"The robot's automations could not be read: schedules targeting the renamed entities will not be fixed. Switch anyway?",migration_automations_done:"Automations updated: {count} ({failed} failure(s), {manual} to change by hand).",migration_repair_title:"Automations to fix",migration_repair_text:"Some automations still use Dreame Vacuum (dreame_vacuum.* actions) or the entity IDs from before the switch: they no longer work.",migration_repair_run:"Fix the automations",migration_repair_dismiss:"Dismiss",migration_repair_nothing:"Nothing left to fix in the automations.",automation_not_found_yet:"the automation has not appeared in Home Assistant yet",hist_other:"Other ({status})",schedule_time_server:"Home Assistant time ({zone}), not this device's time.",run_advanced_confirm:"Run “{name}” now? Its conditions will be skipped.",import_versions_failed:"Zones restored, but the saved versions could not be imported: {error}",export_angled_confirm:"This map has angled zones: the file will only keep their straight rectangle. Export anyway?",temp_map_admin_only:"Only an administrator can keep or discard this new map.",migration_unmatched:"{count} entity(ies) of Dreame Vacuum have no equivalent and will disappear: automations, scripts or dashboards that use them will stop working.",migration_show:"Show the entities",migration_hide:"Hide the entities",migration_run:"Switch to Dreame Control",migration_confirm:"Remove the Dreame Vacuum integration for this robot and give its entity IDs to Dreame Control? To go back, you would have to add Dreame Vacuum again.",migration_done:"Switch done: {count} entities renamed ({failed} failure(s)). You can now uninstall Dreame Vacuum from HACS / the Marketplace.",robot_name:"Robot vacuum",saved_automation:"Saved as a Home Assistant automation.",advanced_automation:"Custom automation: edit it in Home Assistant",open_in_ha:"Open in the Home Assistant editor",schedules_hint_automations:"These schedules are stored in Home Assistant and available from the Automations menu, under the “Dreame Control” category and label.",presence:"Presence",presence_any:"Always",presence_skip:"Skip if someone is home",presence_wait:"Wait until home is empty",wait_up_to:"Wait at most",not_today:"Skip if already cleaned today",cond_away:"if nobody is home",cond_wait:"waits until home is empty",cond_not_today:"not twice a day",schedule_other_map:"other map: runs only when it is selected",passes_count:"{count} passes",passes_all_rooms:"Several passes: the rooms of the floor shown when saving are cleaned, in their order (a full cleaning cannot be repeated). Save again after changing the rooms.",passes_all_now:"Several passes: all the rooms of the floor shown are cleaned, in their order (the robot does not repeat a full cleaning; areas outside rooms are not cleaned).",schedule_rooms_outdated:"rooms changed since: save again",settings_count:"{count} setting(s)",keep_setting:"Don't change",schedule_settings:"Robot settings",schedule_settings_hint:"Applied just before cleaning, as from the Control tab: they then stay on the robot. Those the robot cannot apply at that moment (mop removed…) are skipped, and cleaning still starts.",object_furniture:"Furniture",object_carpet:"Rug",zone_objects:"Zones, furniture and rugs",variant_full:"Full: map and every tab",variant_compact:"Compact: map and main buttons",variant_map:"Map only",editor_device:"Robot",editor_selector:"Robot selector",editor_selector_help:"Pills at the top of the card to switch robot (shown only with several robots). The robot above is the default one.",editor_variant:"Layout",editor_tabs:"Tabs",editor_tabs_help:"Empty = every tab.",editor_height:"Height",editor_height_help:"For example 600px (empty = automatic).",mode_point:"Point",point_hint:"Tap the map where the robot should go.",point_ready:"Move the marker if needed, then choose.",go_here:"Go here",replace_task_confirm:"A cleaning is in progress: replace it with this action?",clean_spot:"Clean around",clean_this_room:"Clean this room",add_to_selection:"Add to selection",room_menu_settings:"Room settings",progress_title:"Progress",progress_remaining:"{area} m² left",progress_pass:"Pass {pass}/{passes}",progress_passes:"{passes} passes",progress_extra_pass:"Extra pass in progress",hide_room:"Hide this room",hidden_rooms:"Hidden rooms",show_room:"Show {room}",floor_type:"Floor",floor_none:"Not set",floor_wood:"Wood",floor_tile:"Tile",floor_direction:"Board direction",floor_horizontal:"Horizontal",floor_vertical:"Vertical",room_type:"Room type",activity:"Activity",per_week:"Per week",per_month:"Per month",last_12_weeks:"last 12 weeks",last_12_months:"last 12 months",no_stats:"No statistics yet: Home Assistant builds them over time.",backup_title:"Backup",backup_hint:"Dreame Control data is already included in Home Assistant backups. You can also export it to a file: zones and walls, saved versions, schedules.",export:"Export",import:"Import",export_done:"File exported ({count} schedule(s)).",import_invalid:"This file is not a Dreame Control backup.",category_not_applied:'Schedule saved, but the "Dreame Control" category could not be applied: {error}',import_other_device:"This backup comes from another robot: only its full-clean schedules can be created for this robot; zones, walls and saved versions are not imported.",import_other_robot_rooms:"{count} room or zone schedule(s) of the other robot will not be imported: its room numbers and zones do not match this robot.",device_not_found:"Robot not found. Check the card settings.",import_summary:"Backup of {date} — {device}",import_zones:"Restore zones and walls ({count})",import_automations:"Restore schedules ({count})",import_zones_confirm:"Replace the robot's zones and walls with those of the file? The current ones are saved in the history first.",import_automations_confirm:"Create or update the schedules of the file as Home Assistant automations?",import_done:"Restored.",import_done_history:"Imported, with {count} saved version(s) added to the history.",notifications_title:"Notifications",notify_targets:"Send to:",notify_none:"No notification service: install the Home Assistant app on your phone.",notify_finished:"Cleaning finished (with the map)",notify_error:"Errors (with Resume / Dock buttons)",notify_consumable:"Worn consumables",todo_list:"Add worn parts to",todo_none:"No list",wear_threshold:"Warn at",assist_title:"Voice commands (Assist)",assist_hint:"Examples: “Clean the kitchen”, “Vacuum the living room and the kitchen twice”, “Start the vacuum”, “Stop the vacuum”, “Send the vacuum home”. In French: « Nettoie la cuisine », « Aspire le salon deux fois », « Renvoie l'aspirateur à la base ».",wifi_map:"Wi-Fi coverage",wifi_legend:"Green = excellent, yellow = average, orange = weak, red = poor, grey = not reached.",tool_cleaning_zone:"Cleaning zone",tool_furniture:"Furniture",cleaning_zone_hint:"Named rectangles kept in Home Assistant (the robot does not know them). Tap one in Zone mode to clean it, or start it with its button, a schedule or Assist (“Clean the … zone”).",zone_name:"Zone name",add_cleaning_zone:"Add",zone_name_empty:"Give every zone a name.",zone_name_taken:"Another zone already has this name.",show_zone_name:"Show the name on the map",hide_zone_name:"Hide the name on the map",cleaning_zones_none:"No cleaning zone on this floor.",zone_tools_title:"Zone management",zone_tools_desc:'No-go zones, no-mop zones, virtual walls and named cleaning zones to draw on the map, then "Save".',map_tools_title:"Map management",map_tools_desc:"Rooms (rename, split, merge, hide, order), floors and map versions, background image (to save). The other actions apply right away.",tool_curtain:"Curtains",add_furniture:"Furniture",add_curtain:"Curtain",furniture_type:"Type to add",experimental_hint:"Experimental: not yet tested on a real robot. Move, resize or delete, then save.",experimental_confirm:"Furniture and curtain editing is experimental and not yet tested on a real robot. Send the changes anyway?",fur_single_bed:"Single bed",fur_double_bed:"Double bed",fur_armchair:"Armchair",fur_sofa2:"Two-seat sofa",fur_sofa3:"Three-seat sofa",fur_dining_table:"Dining table",fur_coffee_table:"Coffee table",fur_toilet:"Toilet",fur_pet_bed:"Pet bed",fur_food_bowl:"Food bowl",fur_fridge:"Fridge",fur_washing_machine:"Washing machine",fur_tv_cabinet:"TV cabinet",fur_wardrobe:"Wardrobe",fur_table:"Table",hint_two_fingers:"Use two fingers to move the map",hint_ctrl_wheel:"Ctrl + scroll to zoom the map",locate_robot:"Locate the robot (tap again: whole map)",lock_map:"Lock the map",close:"Close",locate_sound:"Locate (sound)",editor_name:"Name",editor_buttons:"Buttons",tile_card_name:"Dreame Control (tile)",tile_card_description:"Compact tile with buttons; tap it to open the full view.",next_clean:"Next cleaning",last_clean:"Last cleaning",none:"None",all_good:"Maintenance: all good",block_clean:"Cleaning",block_clean_settings:"Cleaning settings",agenda:"Agenda",live_map:"Live map",label_value:"{label}: {value}",info_model:"Model",info_firmware:"Firmware",info_wifi:"Wi-Fi network",info_signal:"Wi-Fi signal",info_ip:"IP address",info_timezone:"Time zone",info_voice:"Voice language",signal_excellent:"excellent",signal_good:"good",signal_fair:"fair",signal_weak:"weak",hist_blocked:"Rooms not reached: {rooms}",room_n:"Room {n}",block_virtual_wall:"virtual wall",block_door:"closed door",block_threshold:"threshold",block_obstacle:"obstacle",block_carpet:"carpet",block_low_passage:"passage too low",block_step:"step",method_customized:"Customised cleaning",method_cleangenius:"CleanGenius",method_water_stain:"Water stain cleaning",presence_basis_zone:"Based on Home Assistant's Home zone: the people (person entities) at home, placed there by their tracked devices (Home Assistant app, router…). If presence is unknown, no cleaning.",presence_basis_entities:"Based on the entities below: the home is empty when none of them shows a presence (person or tracker at home, sensor detected). An unavailable entity counts as a presence.",presence_custom:"Presence condition changed in Home Assistant: kept as it is. Edit it in the Home Assistant editor, or choose again here.",presence_reset:"Choose the entities here",presence_now_present:"Right now, presence detected: {names}",presence_now_empty:"Right now: nobody, the home is empty",presence_choose:"Use other entities…",presence_add:"Add an entity…",tool_background:"Background image",bg_intro:"A plan of your home shown on the map, for this floor. It is kept in Home Assistant: the robot does not see it.",bg_choose:"Choose an image",bg_replace:"Change image",bg_remove:"Remove image",bg_remove_confirm:"Remove the background image from this floor?",bg_adjust:"Adjust",bg_align_hint:"Drag the centre handle to move the image, pull a corner to resize it. The map can still be moved and zoomed.",bg_opacity:"Opacity",bg_rotation:"Rotation",bg_rotate_left:"Quarter turn left",bg_rotate_right:"Quarter turn right",bg_size:"Size",bg_smaller:"Smaller",bg_larger:"Larger",bg_fit:"Fit to map",bg_added:"Image added: line it up with the map, then save.",bg_saved:"Background image saved.",bg_discard_confirm:"Discard the changes to the background image?",bg_unreadable:"This image cannot be read. Choose a PNG, JPEG, GIF, WebP or SVG image.",bg_too_large:"This image is too large to send. Choose a smaller or lighter image.",ha_schedules:"Home Assistant schedules",ha_schedules_desc:"Native HA automation, more trigger, condition and cleaning options (passes, zones, presence, settings), but HA must be running.",robot_schedules_desc:"Schedule stored in the robot: it runs even when Home Assistant is off, with the basic options (time, rooms, suction, water).",more_in_ha_hint:"Saves the schedule, then opens its editor in Home Assistant. Triggers and conditions added there stay shown here and are kept; other changes (actions…) make it custom, to edit in Home Assistant.",more_settings:"More settings",added_in_ha:"Added in HA: {list}",robot_schedules:"Robot schedules",new_robot_schedule:"New robot schedule",edit_robot_schedule:"Robot schedule",no_robot_schedule:"No schedule stored in the robot.",once:"Once",weekly:"Every week",repeat:"Repeat",robot_schedule_invalid:"invalid for the robot",robot_schedule_off:"off",robot_time_zone:"Robot time (time zone {zone}).",robot_schedule_saved:"Schedule saved in the robot.",robot_schedule_deleted:"Schedule deleted from the robot.",robot_schedule_other_map:"rooms of another map",triggers_title:"Triggers",conditions_title:"Conditions",fixed_time:"At a set time",days:"Days",days_condition_hint:"The days also apply to the other triggers.",no_trigger:"Add at least one trigger.",trigger_kind_time:"Another time",trigger_kind_away:"When everyone leaves",trigger_kind_state:"When an entity changes state",trigger_away_hint:"Based on the same rule as presence (Home zone or the chosen entities).",cond_kind_state:"Entity state",cond_kind_numeric:"Numeric value",cond_kind_time:"Time range",cond_kind_workday:"Workday",cond_kind_calendar:"Calendar free",field_entity:"Entity",field_state:"State",field_operator:"Comparison",field_to:"Changes to",field_for_minutes:"For (min)",field_after_minutes:"After (min)",field_above:"Above",field_below:"Below",field_after:"After",field_before:"Before",no_workday_sensor:"No workday sensor: add the Workday integration in Home Assistant.",no_calendar:"No calendar in Home Assistant.",custom_short:"Custom",minutes_short:"{count} min",desc_triggers:"Triggers: {list}",desc_conditions:"Conditions: {list}",desc_or:"or",desc_and:"and",desc_for:"{text} for {duration}",desc_at:"at {times}",desc_sunrise:"sunrise",desc_sunset:"sunset",desc_trigger_state:"when {entity} changes to {state}",desc_trigger_changes:"when {entity} changes",desc_trigger_above:"when {entity} goes above {value}",desc_trigger_below:"when {entity} goes below {value}",desc_trigger_between:"when {entity} is between {above} and {below}",desc_trigger_away:"when the home becomes empty",desc_trigger_template:"when a template becomes true",desc_trigger_sun:"at {event}",desc_trigger_zone_enter:"when {entity} enters {zone}",desc_trigger_zone_leave:"when {entity} leaves {zone}",desc_trigger_ha_start:"when Home Assistant starts",desc_trigger_ha_stop:"when Home Assistant stops",desc_trigger_other:"trigger “{type}”",desc_cond_state:"if {entity} is {state}",desc_cond_above:"if {entity} > {value}",desc_cond_below:"if {entity} < {value}",desc_cond_between:"if {entity} is between {above} and {below}",desc_cond_time_between:"between {after} and {before}",desc_cond_time_after:"after {time}",desc_cond_time_before:"before {time}",desc_cond_sun_after:"after {event}",desc_cond_sun_before:"before {event}",desc_cond_zone:"if {entity} is in {zone}",desc_cond_template:"if a template is true",desc_cond_not:"unless ({text})",desc_cond_other:"condition “{type}”",desc_cond_workday:"if {entity} says it is a workday",desc_cond_calendar:"if {entity} has no event now",desc_cond_map:"if its map is selected",extra_off:"Disabled in Home Assistant: kept as is, not used.",extra_incomplete:"To complete.",desc_cond_state_not:"if {entity} is not {state}",away_custom_presence:"“When everyone leaves” follows the presence rule, which was changed in Home Assistant: choose the presence again or remove this trigger."},wt={fr:()=>import("./chunks/fr-Bv0UWxpY.js").then(t=>t.fr),de:()=>import("./chunks/de-U3vwSqlW.js").then(t=>t.de),es:()=>import("./chunks/es-RussV7-M.js").then(t=>t.es),it:()=>import("./chunks/it-BECPNW_h.js").then(t=>t.it),nl:()=>import("./chunks/nl-CUSbpPbu.js").then(t=>t.nl)},xt=globalThis.__dreameControlLanguages??={en:yt},$t=new Set,kt=new Map,Ct=t=>(t?.locale?.language||t?.language||"en").split("-")[0],At=t=>{const e=Ct(t);return!wt[e]||e in xt||$t.has(e)},Mt=new WeakSet,St=(t,e)=>At(e)?(Mt.add(t),!0):((t=>{const e=Ct(t);if(At(t))return Promise.resolve();let o=kt.get(e);return o||(o=wt[e]().then(t=>{xt[e]=t}).catch(()=>{$t.add(e)}).finally(()=>kt.delete(e)),kt.set(e,o)),o})(e).then(()=>t.requestUpdate()),Mt.has(t)),zt=(t,e,o)=>{let s=xt[Ct(t)]?.[e]??yt[e];if(o)for(const[t,e]of Object.entries(o))s=s.replace(`{${t}}`,()=>String(e));return s},Lt="dreame_control",Tt=t=>t.callWS({type:`${Lt}/devices`}),Ht=async(t,e)=>{for(;;)try{return await Tt(t)}catch{if(await new Promise(t=>setTimeout(t,1e4)),!e())return}},Et="dc-devices-changed",Dt=(t,e,o)=>!e.length||!!o&&!e.some(t=>t.entry_id===o)||e.some(e=>{const o=jt(e);return!o||!t.states[o]}),Nt=(t,e,o,s)=>t.callWS({type:`${Lt}/local_map/background`,entry_id:e,floor:o,background:s}),Vt=(t,e,o,s)=>t.callWS({type:`${Lt}/local_map/zones`,entry_id:e,floor:o,zones:s}),Rt=async(t,e,o)=>{if(!t.fetchWithAuth)throw new Error("upload unavailable");const s=new FormData;s.append("file",e,"dreame_control_"+o);const i=await t.fetchWithAuth("/api/image/upload",{method:"POST",body:s});if(!i.ok)throw Object.assign(new Error(`HTTP ${i.status}`),{code:413===i.status?"image_too_large":"upload_failed"});return(await i.json()).id},Pt=(t,e)=>t.callWS({type:"image/delete",image_id:e}),It=(t,e,o,s)=>t.callWS({type:`${Lt}/map/history`,entry_id:e,index:o,...s?{ts:s}:{}}),Ot=(t,e,o,s=!1)=>{const i=t.entities[e];if(i)return o&&i[o]?i[o]:s?Object.values(i)[0]:void 0},jt=t=>Ot(t,"vacuum",void 0,!0),Ut=(t,e)=>{const o=e&&jt(e);return o?t?.states[o]:void 0},Ft=t=>{const e=t?.attributes.rooms,o=Object.entries(e??{}),s=t?.attributes.selected_map,i=o.find(([t])=>t===s)?.[1]??(1===o.length?o[0][1]:[]),r={};for(const t of i??[])r[String(t.id)]=t.name;return r},Wt=(t,e,o)=>{const s=t.saved_map_id||t.map_id,i=o?.attributes.selected_map_id;return null!=s&&null!=i&&Number(i)===Number(s)?{...e,...Ft(o)}:e},qt=(t,e)=>{const o=e?.attributes.selected_map_id;return void 0===t||null==o||""===o||Number(o)===t},Zt=(t,e,o)=>{t.callService("select","select_option",{entity_id:e,option:o}).catch(()=>{})},Bt=(t,e,o)=>t.callService("vacuum",e,{entity_id:o}),Kt=(t,e,o,s={})=>t.callService(Lt,e,{entity_id:o,...s}),Gt=(t,e,o,s)=>t.callWS({type:`${Lt}/restrictions/save`,entry_id:e,...o,...void 0!==s?{map_id:s}:{}}),Yt=(t,e,o,s,i=!1)=>t.callWS({type:`${Lt}/map_objects/save`,entry_id:e,...o,...void 0!==s?{map_id:s}:{},...i?{skip_backup:!0}:{}}),Xt=(t,e)=>t.callWS({type:`${Lt}/history/list`,entry_id:e}),Jt=(t,e,o)=>t.callWS({type:`${Lt}/history/import`,entry_id:e,snapshots:o}),Qt=(t,e,o)=>t.callWS({type:`${Lt}/history/restore`,entry_id:e,snapshot_id:o}),te=(t,e,o,s=!1,i)=>t.callWS({type:`${Lt}/rooms/edit`,entry_id:e,...o,...s?{skip_backup:!0}:{},...void 0!==i?{map_id:i}:{}}),ee=(t,e,o,s)=>t.callWS({type:`${Lt}/rooms/settings`,entry_id:e,...o,...void 0!==s?{map_id:s}:{}}),oe={offline:"error_offline",busy:"error_busy",reloaded:"error_reloaded",refused:"error_refused",other_map:"error_other_map",other_floor:"error_other_floor",recovery_gone:"error_recovery_gone",recovery_changed:"error_recovery_changed",running:"error_running",already_running:"error_already_running",map_unavailable:"error_map_unavailable",unauthorized:"admin_only"},se=t=>!1!==t?.user?.is_admin,ie=(t,e)=>t.callWS({type:`${Lt}/settings/get`,entry_id:e}),re=(t,e,o)=>t.callWS({type:`${Lt}/settings/set`,entry_id:e,settings:o}),ae=(t,e)=>t.callWS({type:`${Lt}/migration/plan`,entry_id:e}),ne=(t,e)=>t.callWS({type:`${Lt}/map/wifi`,entry_id:e}),le=t=>t.callWS({type:"config/entity_registry/list"}),ce=new Map,de=(t,e)=>{if(!se(t))return Promise.resolve(void 0);let o=ce.get(e);return o||(o=ie(t,e).then(t=>t.settings.consumable_threshold).catch(()=>{ce.delete(e)}),ce.set(e,o)),o},he="dc-wear-threshold-changed",pe=t=>{ce.delete(t),"undefined"!=typeof window&&window.dispatchEvent(new CustomEvent(he,{detail:t}))},ue={backup_failed:"error_backup_failed",partial:"error_partial",failed:"error_failed",invalid_format:"error_invalid_format",not_found:"error_not_found",duplicate_name:"error_duplicate_name"},me=t=>{const e=t;return"string"==typeof e?.message?e.message:"string"==typeof e?.body?.message?e.body.message:"string"==typeof e?.error?e.error:"string"==typeof t?t:JSON.stringify(t)},_e=t=>t?.code,ge=(t,e)=>{const o=_e(t)??"",s=oe[o];if(s&&e)return zt(e,s);const i=ue[o];if(i&&e){const s=me(t);return s&&s!==o?`${zt(e,i)} (${s})`:zt(e,i)}return me(t)},be=(t,e)=>t.callWS({type:`${Lt}/maps/list`,entry_id:e}),fe=(t,e,o,s,i)=>t.callWS({type:`${Lt}/map/recovery`,entry_id:e,map_id:o,index:s,...i?{name:i}:{}}),ve=(t,e,o)=>t.callWS({type:`${Lt}/maps/action`,entry_id:e,...o});class ye{constructor(t,e){this._kind=t,this._onChange=e}get _key(){return`dreame_control.${this._kind}.robot.${this._default??"default"}`}load(t,e=!0){this._default=t,this._chosen=e?localStorage.getItem(this._key)??void 0:void 0}choose(t){this._chosen=t,localStorage.setItem(this._key,t),this._onChange()}pick(t){return t.find(t=>t.entry_id===this._chosen)??((t,e)=>e?t.find(t=>t.entry_id===e):t[0])(t,this._default)}}let we=!1,xe=null,$e=!1;const ke=async()=>{const t=await fetch("/dreame_control_static/dreame-control.js",{cache:"no-cache"});return t.body?.cancel().catch(()=>{}),t.headers.get("etag")},Ce=t=>{if(we)return;we=!0,ke().then(t=>xe=t).catch(()=>{});const e=async()=>{try{const s=(e=xe,(o=await ke())?e?{loaded:e,update:o!==e}:{loaded:o,update:!1}:{loaded:e,update:!1});xe=s.loaded,s.update&&(t=>{if($e)return;$e=!0;const e=document.createElement("div");e.setAttribute("role","status"),e.style.cssText=["position:fixed","left:50%","bottom:24px","transform:translateX(-50%)","z-index:10000","display:flex","align-items:center","gap:16px","padding:10px 10px 10px 18px","border-radius:12px","font:14px/1.4 var(--paper-font-body1_-_font-family, Roboto, sans-serif)","color:var(--text-primary-color, #fff)","background:var(--secondary-background-color-dark, #323232)","box-shadow:0 4px 16px rgba(0,0,0,.35)"].join(";");const o=document.createElement("span");o.textContent=zt(t,"update_available");const s=document.createElement("button");s.textContent=zt(t,"reload"),s.style.cssText="border:none;border-radius:8px;padding:8px 14px;font:inherit;font-weight:500;cursor:pointer;color:var(--text-primary-color,#fff);background:var(--primary-color,#03a9f4)",s.addEventListener("click",()=>location.reload()),e.append(o,s),document.body.append(e)})(t)}catch{}var e,o};window.setInterval(e,3e5),t.connection.addEventListener("ready",()=>window.setTimeout(e,5e3)),document.addEventListener("visibilitychange",()=>{document.hidden||e()})},Ae=15e3;class Me{constructor(t,e){this._host=t,this._wanted=e,this._loading=!1,this._reloadAgain=!1,this._loadedAt=0,this._staleDelay=Ae,this._reload=()=>{this._staleDelay=Ae,this._loading?this._reloadAgain=!0:this._load()},t.addController(this)}hostConnected(){this._host.addEventListener(Et,this._reload)}hostDisconnected(){this._host.removeEventListener(Et,this._reload),this._conn?.removeEventListener("ready",this._reload),this._conn=void 0}hostUpdate(){const t=this._host.hass;t&&Ce(t),t&&this._conn!==t.connection&&(this._conn?.removeEventListener("ready",this._reload),this._conn=t.connection,this._conn.addEventListener("ready",this._reload)),t&&!this._loading&&(!this.devices||Date.now()-this._loadedAt>this._staleDelay&&Dt(t,this.devices,this._wanted?.()))&&this._load()}async _load(){const t=this._host.hass;if(!t)return;this._loading=!0,this._loadedAt=Date.now();const e=await Ht(t,()=>this._host.isConnected);var o;this._loading=!1,this._loadedAt=Date.now(),e&&(this.devices=e,this._staleDelay=(o=this._staleDelay,Dt(t,e,this._wanted?.())?Math.min(6e5,2*o):Ae),this._host.requestUpdate()),this._reloadAgain&&this._host.isConnected&&(this._reloadAgain=!1,this._staleDelay=Ae,await this._load())}}var Se="M13,13H11V7H13M13,17H11V15H13M12,2A10,10 0 0,0 2,12A10,10 0 0,0 12,22A10,10 0 0,0 22,12A10,10 0 0,0 12,2Z",ze="M19.36,2.72L20.78,4.14L15.06,9.85C16.13,11.39 16.28,13.24 15.38,14.44L9.06,8.12C10.26,7.22 12.11,7.37 13.65,8.44L19.36,2.72M5.93,17.57C3.92,15.56 2.69,13.16 2.35,10.92L7.23,8.83L14.67,16.27L12.58,21.15C10.34,20.81 7.94,19.58 5.93,17.57Z",Le="M12,2A10,10 0 0,0 2,12A10,10 0 0,0 12,22A10,10 0 0,0 22,12A10,10 0 0,0 12,2M12,4A8,8 0 0,1 20,12A8,8 0 0,1 12,20A8,8 0 0,1 4,12A8,8 0 0,1 12,4M12,6A6,6 0 0,0 6,12A6,6 0 0,0 12,18A6,6 0 0,0 18,12A6,6 0 0,0 12,6M12,8A4,4 0 0,1 16,12A4,4 0 0,1 12,16A4,4 0 0,1 8,12A4,4 0 0,1 12,8M12,10A2,2 0 0,0 10,12A2,2 0 0,0 12,14A2,2 0 0,0 14,12A2,2 0 0,0 12,10Z",Te="M15,13H16.5V15.82L18.94,17.23L18.19,18.53L15,16.69V13M19,8H5V19H9.67C9.24,18.09 9,17.07 9,16A7,7 0 0,1 16,9C17.07,9 18.09,9.24 19,9.67V8M5,21C3.89,21 3,20.1 3,19V5C3,3.89 3.89,3 5,3H6V1H8V3H16V1H18V3H19A2,2 0 0,1 21,5V11.1C22.24,12.36 23,14.09 23,16A7,7 0 0,1 16,23C14.09,23 12.36,22.24 11.1,21H5M16,11.15A4.85,4.85 0 0,0 11.15,16C11.15,18.68 13.32,20.85 16,20.85A4.85,4.85 0 0,0 20.85,16C20.85,13.32 18.68,11.15 16,11.15Z",He="M7.41,8.58L12,13.17L16.59,8.58L18,10L12,16L6,10L7.41,8.58Z",Ee="M8.59,16.58L13.17,12L8.59,7.41L10,6L16,12L10,18L8.59,16.58Z",De="M19,6.41L17.59,5L12,10.59L6.41,5L5,6.41L10.59,12L5,17.59L6.41,19L12,13.41L17.59,19L19,17.59L13.41,12L19,6.41Z",Ne="M12,15.5A3.5,3.5 0 0,1 8.5,12A3.5,3.5 0 0,1 12,8.5A3.5,3.5 0 0,1 15.5,12A3.5,3.5 0 0,1 12,15.5M19.43,12.97C19.47,12.65 19.5,12.33 19.5,12C19.5,11.67 19.47,11.34 19.43,11L21.54,9.37C21.73,9.22 21.78,8.95 21.66,8.73L19.66,5.27C19.54,5.05 19.27,4.96 19.05,5.05L16.56,6.05C16.04,5.66 15.5,5.32 14.87,5.07L14.5,2.42C14.46,2.18 14.25,2 14,2H10C9.75,2 9.54,2.18 9.5,2.42L9.13,5.07C8.5,5.32 7.96,5.66 7.44,6.05L4.95,5.05C4.73,4.96 4.46,5.05 4.34,5.27L2.34,8.73C2.21,8.95 2.27,9.22 2.46,9.37L4.57,11C4.53,11.34 4.5,11.67 4.5,12C4.5,12.33 4.53,12.65 4.57,12.97L2.46,14.63C2.27,14.78 2.21,15.05 2.34,15.27L4.34,18.73C4.46,18.95 4.73,19.03 4.95,18.95L7.44,17.94C7.96,18.34 8.5,18.68 9.13,18.93L9.5,21.58C9.54,21.82 9.75,22 10,22H14C14.25,22 14.46,21.82 14.5,21.58L14.87,18.93C15.5,18.67 16.04,18.34 16.56,17.94L19.05,18.95C19.27,19.03 19.54,18.95 19.66,18.73L21.66,15.27C21.78,15.05 21.73,14.78 21.54,14.63L19.43,12.97Z",Ve="M15,9H5V5H15M12,19A3,3 0 0,1 9,16A3,3 0 0,1 12,13A3,3 0 0,1 15,16A3,3 0 0,1 12,19M17,3H5C3.89,3 3,3.9 3,5V19A2,2 0 0,0 5,21H19A2,2 0 0,0 21,19V7L17,3Z",Re="M19,4H15.5L14.5,3H9.5L8.5,4H5V6H19M6,19A2,2 0 0,0 8,21H16A2,2 0 0,0 18,19V7H6V19Z",Pe="M12,9A3,3 0 0,0 9,12A3,3 0 0,0 12,15A3,3 0 0,0 15,12A3,3 0 0,0 12,9M12,17A5,5 0 0,1 7,12A5,5 0 0,1 12,7A5,5 0 0,1 17,12A5,5 0 0,1 12,17M12,4.5C7,4.5 2.73,7.61 1,12C2.73,16.39 7,19.5 12,19.5C17,19.5 21.27,16.39 23,12C21.27,7.61 17,4.5 12,4.5Z",Ie="M11.83,9L15,12.16C15,12.11 15,12.05 15,12A3,3 0 0,0 12,9C11.94,9 11.89,9 11.83,9M7.53,9.8L9.08,11.35C9.03,11.56 9,11.77 9,12A3,3 0 0,0 12,15C12.22,15 12.44,14.97 12.65,14.92L14.2,16.47C13.53,16.8 12.79,17 12,17A5,5 0 0,1 7,12C7,11.21 7.2,10.47 7.53,9.8M2,4.27L4.28,6.55L4.73,7C3.08,8.3 1.78,10 1,12C2.73,16.39 7,19.5 12,19.5C13.55,19.5 15.03,19.2 16.38,18.66L16.81,19.08L19.73,22L21,20.73L3.27,3M12,7A5,5 0 0,1 17,12C17,12.64 16.87,13.26 16.64,13.82L19.57,16.75C21.07,15.5 22.27,13.86 23,12C21.27,7.61 17,4.5 12,4.5C10.6,4.5 9.26,4.75 8,5.2L10.17,7.35C10.74,7.13 11.35,7 12,7Z",Oe="M12,11A1,1 0 0,0 11,12A1,1 0 0,0 12,13A1,1 0 0,0 13,12A1,1 0 0,0 12,11M12.5,2C17,2 17.11,5.57 14.75,6.75C13.76,7.24 13.32,8.29 13.13,9.22C13.61,9.42 14.03,9.73 14.35,10.13C18.05,8.13 22.03,8.92 22.03,12.5C22.03,17 18.46,17.1 17.28,14.73C16.78,13.74 15.72,13.3 14.79,13.11C14.59,13.59 14.28,14 13.88,14.34C15.87,18.03 15.08,22 11.5,22C7,22 6.91,18.42 9.27,17.24C10.25,16.75 10.69,15.71 10.89,14.79C10.4,14.59 9.97,14.27 9.65,13.87C5.96,15.85 2,15.07 2,11.5C2,7 5.56,6.89 6.74,9.26C7.24,10.25 8.29,10.68 9.22,10.87C9.41,10.39 9.73,9.97 10.14,9.65C8.15,5.96 8.94,2 12.5,2Z",je="M20,2H4C2.89,2 2,2.89 2,4V20C2,21.11 2.89,22 4,22H20C21.11,22 22,21.11 22,20V4C22,2.89 21.11,2 20,2M20,20H4V4H20M13,8V10H11V8H9L12,5L15,8M16,15V13H14V11H16V9L19,12M10,13H8V15L5,12L8,9V11H10M15,16L12,19L9,16H11V14H13V16",Ue="M13.5,8H12V13L16.28,15.54L17,14.33L13.5,12.25V8M13,3A9,9 0 0,0 4,12H1L4.96,16.03L9,12H6A7,7 0 0,1 13,5A7,7 0 0,1 20,12A7,7 0 0,1 13,19C11.07,19 9.32,18.21 8.06,16.94L6.64,18.36C8.27,20 10.5,21 13,21A9,9 0 0,0 22,12A9,9 0 0,0 13,3",Fe="M15 13L11 17V14H2V12H11V9L15 13M5 20V16H7V18H17V10.19L12 5.69L7.21 10H4.22L12 3L22 12H19V20H5Z",We="M18 15V18H15V20H18V23H20V20H23V18H20V15H18M13.3 21H5C3.9 21 3 20.1 3 19V5C3 3.9 3.9 3 5 3H19C20.1 3 21 3.9 21 5V13.3C20.4 13.1 19.7 13 19 13C17.9 13 16.8 13.3 15.9 13.9L14.5 12L11 16.5L8.5 13.5L5 18H13.1C13 18.3 13 18.7 13 19C13 19.7 13.1 20.4 13.3 21Z",qe="M12,11.5A2.5,2.5 0 0,1 9.5,9A2.5,2.5 0 0,1 12,6.5A2.5,2.5 0 0,1 14.5,9A2.5,2.5 0 0,1 12,11.5M12,2A7,7 0 0,0 5,9C5,14.25 12,22 12,22C12,22 19,14.25 19,9A7,7 0 0,0 12,2Z",Ze="M18,15A3,3 0 0,1 21,18A3,3 0 0,1 18,21C16.69,21 15.58,20.17 15.17,19H14V17H15.17C15.58,15.83 16.69,15 18,15M18,17A1,1 0 0,0 17,18A1,1 0 0,0 18,19A1,1 0 0,0 19,18A1,1 0 0,0 18,17M18,8A1.43,1.43 0 0,0 19.43,6.57C19.43,5.78 18.79,5.14 18,5.14C17.21,5.14 16.57,5.78 16.57,6.57A1.43,1.43 0 0,0 18,8M18,2.57A4,4 0 0,1 22,6.57C22,9.56 18,14 18,14C18,14 14,9.56 14,6.57A4,4 0 0,1 18,2.57M8.83,17H10V19H8.83C8.42,20.17 7.31,21 6,21A3,3 0 0,1 3,18C3,16.69 3.83,15.58 5,15.17V14H7V15.17C7.85,15.47 8.53,16.15 8.83,17M6,17A1,1 0 0,0 5,18A1,1 0 0,0 6,19A1,1 0 0,0 7,18A1,1 0 0,0 6,17M6,3A3,3 0 0,1 9,6C9,7.31 8.17,8.42 7,8.83V10H5V8.83C3.83,8.42 3,7.31 3,6A3,3 0 0,1 6,3M6,5A1,1 0 0,0 5,6A1,1 0 0,0 6,7A1,1 0 0,0 7,6A1,1 0 0,0 6,5M11,19V17H13V19H11M7,13H5V11H7V13Z",Be="M19,13H5V11H19V13Z",Ke="M14,3V5H17.59L7.76,14.83L9.17,16.24L19,6.41V10H21V3M19,19H5V5H12V3H5C3.89,3 3,3.9 3,5V19A2,2 0 0,0 5,21H19A2,2 0 0,0 21,19V12H19V19Z",Ge="M14,19H18V5H14M6,19H10V5H6V19Z",Ye="M20.71,7.04C21.1,6.65 21.1,6 20.71,5.63L18.37,3.29C18,2.9 17.35,2.9 16.96,3.29L15.12,5.12L18.87,8.87M3,17.25V21H6.75L17.81,9.93L14.06,6.18L3,17.25Z",Xe="M8,5.14V19.14L19,12.14L8,5.14Z",Je="M12,20C7.59,20 4,16.41 4,12C4,7.59 7.59,4 12,4C16.41,4 20,7.59 20,12C20,16.41 16.41,20 12,20M12,2A10,10 0 0,0 2,12A10,10 0 0,0 12,22A10,10 0 0,0 22,12A10,10 0 0,0 12,2M10,16.5L16,12L10,7.5V16.5Z",Qe="M19,13H13V19H11V13H5V11H11V5H13V11H19V13Z",to="M17,17H7V14L3,18L7,22V19H19V13H17M7,7H17V10L21,6L17,2V5H5V11H7V7Z",eo="M12,2C14.65,2 17.19,3.06 19.07,4.93L17.65,6.35C16.15,4.85 14.12,4 12,4C9.88,4 7.84,4.84 6.35,6.35L4.93,4.93C6.81,3.06 9.35,2 12,2M3.66,6.5L5.11,7.94C4.39,9.17 4,10.57 4,12A8,8 0 0,0 12,20A8,8 0 0,0 20,12C20,10.57 19.61,9.17 18.88,7.94L20.34,6.5C21.42,8.12 22,10.04 22,12A10,10 0 0,1 12,22A10,10 0 0,1 2,12C2,10.04 2.58,8.12 3.66,6.5M12,6A6,6 0 0,1 18,12C18,13.59 17.37,15.12 16.24,16.24L14.83,14.83C14.08,15.58 13.06,16 12,16C10.94,16 9.92,15.58 9.17,14.83L7.76,16.24C6.63,15.12 6,13.59 6,12A6,6 0 0,1 12,6M12,8A1,1 0 0,0 11,9A1,1 0 0,0 12,10A1,1 0 0,0 13,9A1,1 0 0,0 12,8Z",oo="M13,4.07V1L8.45,5.55L13,10V6.09C15.84,6.57 18,9.03 18,12C18,14.97 15.84,17.43 13,17.91V19.93C16.95,19.44 20,16.08 20,12C20,7.92 16.95,4.56 13,4.07M7.1,18.32C8.26,19.22 9.61,19.76 11,19.93V17.9C10.13,17.75 9.29,17.41 8.54,16.87L7.1,18.32M6.09,13H4.07C4.24,14.39 4.79,15.73 5.69,16.89L7.1,15.47C6.58,14.72 6.23,13.88 6.09,13M7.11,8.53L5.7,7.11C4.8,8.27 4.24,9.61 4.07,11H6.09C6.23,10.13 6.58,9.28 7.11,8.53Z",so="M16.89,15.5L18.31,16.89C19.21,15.73 19.76,14.39 19.93,13H17.91C17.77,13.87 17.43,14.72 16.89,15.5M13,17.9V19.92C14.39,19.75 15.74,19.21 16.9,18.31L15.46,16.87C14.71,17.41 13.87,17.76 13,17.9M19.93,11C19.76,9.61 19.21,8.27 18.31,7.11L16.89,8.53C17.43,9.28 17.77,10.13 17.91,11M15.55,5.55L11,1V4.07C7.06,4.56 4,7.92 4,12C4,16.08 7.05,19.44 11,19.93V17.91C8.16,17.43 6,14.97 6,12C6,9.03 8.16,6.57 11,6.09V10L15.55,5.55Z",io="M18,18H6V6H18V18Z",ro="M12.5,8C9.85,8 7.45,9 5.6,10.6L2,7V16H11L7.38,12.38C8.77,11.22 10.54,10.5 12.5,10.5C16.04,10.5 19.05,12.81 20.1,16L22.47,15.22C21.08,11.03 17.15,8 12.5,8Z",ao="M12,20A6,6 0 0,1 6,14C6,10 12,3.25 12,3.25C12,3.25 18,10 18,14A6,6 0 0,1 12,20Z",no="M22.7,19L13.6,9.9C14.5,7.6 14,4.9 12.1,3C10.1,1 7.1,0.6 4.7,1.7L9,6L6,9L1.6,4.7C0.4,7.1 0.9,10.1 2.9,12.1C4.8,14 7.5,14.5 9.8,13.6L18.9,22.7C19.3,23.1 19.9,23.1 20.3,22.7L22.6,20.4C23.1,20 23.1,19.3 22.7,19Z";const lo=(t,e=20)=>K`<svg class="icon" width=${e} height=${e} viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" d=${t}></path></svg>`,co=[[0,0,44,54],[47,0,53,34],[47,37,31,63],[0,57,44,43],[81,37,19,30]];function ho(t){return B`<div class="skeleton-lines" role="status" aria-label=${t}>
    ${[78,56,68].map((t,e)=>B`<span class="skeleton-block" aria-hidden="true" style="width:${t}%;--i:${e}"></span>`)}
  </div>`}const po=c`
  .skeleton-map {
    position: absolute;
    inset: 0;
    display: flex;
    align-items: center;
    justify-content: center;
    /* Place des puces d'état et du bouton menu, en haut de la carte. */
    padding: 56px 24px 24px;
    box-sizing: border-box;
  }
  .skeleton-plan {
    position: relative;
    height: min(100%, 320px);
    max-width: 100%;
    aspect-ratio: 4 / 3;
  }
  .skeleton-plan .skeleton-block {
    position: absolute;
    box-sizing: border-box;
    border: 3px solid transparent;
    background-clip: padding-box;
    border-radius: 10px;
  }
  .skeleton-lines {
    display: flex;
    flex-direction: column;
    gap: 12px;
    padding: 20px 16px;
  }
  .skeleton-lines .skeleton-block {
    height: 14px;
    border-radius: 7px;
  }
  .skeleton-block {
    display: block;
    background-color: rgba(127, 127, 127, 0.16);
    animation: dc-skeleton-pulse 1.6s ease-in-out infinite;
    animation-delay: calc(var(--i, 0) * 120ms);
  }
  @keyframes dc-skeleton-pulse {
    0%,
    100% {
      opacity: 0.55;
    }
    50% {
      opacity: 1;
    }
  }
  /* Onglet qui s'affiche : léger fondu montant. */
  .section {
    /* Sans remplissage : aucune transformation ne reste après l'animation (fenêtres fixes). */
    animation: dc-section-in 0.22s ease-out;
  }
  @keyframes dc-section-in {
    from {
      opacity: 0;
      transform: translateY(6px);
    }
  }
  @media (prefers-reduced-motion: reduce) {
    .skeleton-block,
    .section {
      animation: none;
    }
  }
`,uo=t=>!!t&&!["unavailable","unknown"].includes(t.state),mo=t=>{const e=uo(t),o=t?.state,s="cleaning"===o||"returning"===o,i="paused"===o||"error"===o;return{main:s?{service:"pause",label:"pause",icon:Ge,enabled:e}:{service:"start",label:go(t)?"resume":"start",icon:Xe,enabled:e},stop:{visible:!0,enabled:e&&(s||i)},dock:{visible:"docked"!==o,enabled:e&&"returning"!==o},locate:{visible:!0,enabled:e}}},_o=t=>"cleaning"===t?.state||!0===t?.attributes.started,go=t=>"paused"===t?.state||"error"===t?.state&&!1!==t.attributes.started;function bo(t,e=window){e.dispatchEvent(new CustomEvent("haptic",{detail:t}))}const fo=(t,e)=>`dreame_control.${e}.${t}`;function vo(t,e){return"1"===localStorage.getItem(fo(t,e))}function yo(t,e,o){bo("selection"),localStorage.setItem(fo(t,e),o?"1":"0")}const wo={capture:!0};class xo{constructor(t,e,o=window){this._onChange=t,this._element=e,this._target=o,this.open=!1,this.outside=t=>{const e=this._element();e&&t.composedPath().includes(e)||this.set(!1)}}set(t){t!==this.open&&(this.open=t,t?this._target.addEventListener("pointerdown",this.outside,wo):this._target.removeEventListener("pointerdown",this.outside,wo),this._onChange())}}const $o=c`
  dc-map-view {
    position: absolute;
    inset: 0;
  }
  .message {
    position: absolute;
    inset: 0;
    display: flex;
    align-items: center;
    justify-content: center;
    color: var(--secondary-text-color);
    padding: 16px;
    text-align: center;
  }
  .top {
    position: absolute;
    top: 8px;
    left: 8px;
    right: 56px;
    display: flex;
    flex-direction: column;
    gap: 8px;
    z-index: 2;
    pointer-events: none;
  }
  .top.full {
    right: 8px;
  }
  dc-error-banner,
  dc-temp-map-banner {
    pointer-events: auto;
    max-width: 460px;
  }
  .status {
    display: flex;
    flex-wrap: wrap;
    gap: 6px;
    pointer-events: none;
  }
  .chip {
    display: inline-flex;
    align-items: center;
    gap: 4px;
    padding: 4px 10px;
    border-radius: 16px;
    font-size: 13px;
    background: var(--card-background-color, #fff);
    background: color-mix(in srgb, var(--card-background-color, #fff) 85%, transparent);
    box-shadow: 0 1px 3px rgba(0, 0, 0, 0.15);
  }
  .chip.state {
    font-weight: 500;
  }
  .chip.stale {
    position: absolute;
    bottom: 12px;
    left: 50%;
    transform: translateX(-50%);
    z-index: 2;
    color: var(--warning-color, #ffa600);
  }
  .banner {
    position: absolute;
    top: 8px;
    left: 8px;
    right: 56px;
    display: flex;
    align-items: center;
    gap: 8px;
    flex-wrap: wrap;
    padding: 6px 6px 6px 12px;
    border-radius: 18px;
    font-size: 13px;
    font-weight: 500;
    background: var(--card-background-color, #fff);
    background: color-mix(in srgb, var(--card-background-color, #fff) 90%, transparent);
    box-shadow: 0 1px 3px rgba(0, 0, 0, 0.18);
    z-index: 2;
  }
  .banner span {
    flex: 1;
  }
  .banner-close {
    display: inline-flex;
    align-items: center;
    gap: 4px;
    padding: 4px 10px;
    border-radius: 14px;
    border: none;
    background: var(--primary-color);
    color: var(--text-primary-color, #fff);
    font: inherit;
    font-size: 13px;
    cursor: pointer;
  }
  .popup {
    position: absolute;
    left: 50%;
    bottom: 12px;
    transform: translateX(-50%);
    width: min(320px, calc(100% - 24px));
    padding: 10px;
    border-radius: 14px;
    background: var(--card-background-color, #fff);
    box-shadow: 0 4px 16px rgba(0, 0, 0, 0.35);
    display: flex;
    flex-direction: column;
    gap: 8px;
    z-index: 3;
  }
  .popup-head {
    display: flex;
    align-items: center;
    justify-content: space-between;
  }
  .popup img {
    width: 100%;
    border-radius: 10px;
  }
  .obstacle-ignore {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    gap: 6px;
    padding: 8px 12px;
    border: 1px solid var(--divider-color);
    border-radius: 18px;
    background: transparent;
    color: var(--primary-text-color);
    font: inherit;
    font-size: 13px;
    cursor: pointer;
  }
  .obstacle-ignore:disabled {
    opacity: 0.5;
    cursor: default;
  }
  .chip.error {
    color: var(--error-color);
  }
  .hold-backdrop {
    position: absolute;
    inset: 0;
    z-index: 4;
  }
  .hold-menu {
    position: absolute;
    z-index: 5;
    width: 220px;
    padding: 6px;
    border-radius: 14px;
    background: var(--card-background-color, #fff);
    box-shadow: 0 6px 24px rgba(0, 0, 0, 0.35);
    display: flex;
    flex-direction: column;
  }
  .hold-title {
    padding: 6px 10px 4px;
    font-size: 13px;
    font-weight: 600;
    color: var(--secondary-text-color);
  }
  .hold-menu button {
    display: flex;
    align-items: center;
    gap: 10px;
    padding: 9px 10px;
    border: none;
    border-radius: 10px;
    background: transparent;
    color: var(--primary-text-color);
    font: inherit;
    font-size: 14px;
    text-align: left;
    cursor: pointer;
  }
  .hold-menu button:hover {
    background: rgba(127, 127, 127, 0.12);
    background: color-mix(in srgb, var(--primary-text-color) 8%, transparent);
  }
  .hold-menu button[disabled] {
    opacity: 0.4;
    cursor: default;
  }
  .hold-menu .icon {
    color: var(--secondary-text-color);
  }
  .hold-sep {
    height: 1px;
    margin: 4px 6px;
    background: var(--divider-color);
  }
  .section-failed {
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 12px;
    padding: 24px 16px;
    text-align: center;
    color: var(--secondary-text-color);
  }
  .tilt-text {
    font-size: 13px;
    font-weight: 700;
    letter-spacing: 0.5px;
  }
  ${c`
  .tools {
    position: absolute;
    top: 8px;
    right: 8px;
    z-index: 2;
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 8px;
    /* Cadre transparent : seuls les boutons visibles prennent les appuis, la carte reçoit le reste. */
    pointer-events: none;
    --tools-ease: cubic-bezier(0.2, 0.9, 0.3, 1.2);
  }
  .fab {
    width: 40px;
    height: 40px;
    border-radius: 50%;
    border: none;
    padding: 0;
    display: flex;
    align-items: center;
    justify-content: center;
    color: var(--primary-text-color);
    background: var(--card-background-color, #fff);
    box-shadow: 0 1px 4px rgba(0, 0, 0, 0.25);
    cursor: pointer;
    transition:
      background-color 0.2s,
      color 0.2s,
      box-shadow 0.2s;
  }
  .fab:hover {
    box-shadow: 0 2px 8px rgba(0, 0, 0, 0.3);
  }
  .fab.menu {
    position: relative;
    z-index: 1;
    pointer-events: auto;
  }
  /* Trois barres qui se croisent en « × » à l'ouverture. */
  .bars {
    position: relative;
    width: 18px;
    height: 14px;
  }
  .bars i {
    position: absolute;
    left: 0;
    width: 100%;
    height: 2px;
    border-radius: 1px;
    background: currentColor;
    transition:
      transform 0.28s var(--tools-ease),
      opacity 0.2s;
  }
  .bars i:nth-child(1) {
    top: 0;
  }
  .bars i:nth-child(2) {
    top: 6px;
  }
  .bars i:nth-child(3) {
    top: 12px;
  }
  .open .bars i:nth-child(1) {
    transform: translateY(6px) rotate(45deg);
  }
  .open .bars i:nth-child(2) {
    opacity: 0;
    transform: scaleX(0.2);
  }
  .open .bars i:nth-child(3) {
    transform: translateY(-6px) rotate(-45deg);
  }
  .dot {
    position: absolute;
    top: 6px;
    right: 6px;
    width: 8px;
    height: 8px;
    border-radius: 50%;
    background: var(--primary-color);
    box-shadow: 0 0 0 2px var(--card-background-color, #fff);
  }
  .tools-items {
    display: flex;
    flex-direction: column;
    gap: 8px;
    visibility: hidden;
    transition: visibility 0s linear 0.3s;
  }
  .open .tools-items {
    visibility: visible;
    transition-delay: 0s;
    pointer-events: auto;
  }
  /* Chaque bouton sort de derrière le bouton menu, en cascade ; il y rentre dans l'ordre inverse. */
  .tool {
    opacity: 0;
    transform: translateY(calc((var(--i) + 1) * -48px)) scale(0.5);
    transition:
      transform 0.26s var(--tools-ease),
      opacity 0.18s;
    transition-delay: calc((var(--n) - 1 - var(--i)) * 25ms);
  }
  .open .tool {
    opacity: 1;
    transform: none;
    transition-delay: calc(var(--i) * 40ms);
  }
  @media (prefers-reduced-motion: reduce) {
    .bars i,
    .tool {
      transition: none;
    }
  }
  .fab.native.on,
  .fab.tilt.on,
  .fab.lock.on {
    background: var(--primary-color);
    color: var(--text-primary-color, #fff);
  }
`}
  ${po}
`,ko=Object.freeze({}),Co=Object.freeze([]),Ao=(t,e,o,s)=>{const i=t.bounds,[r,a]=t.toMm(i.x+i.w/2,i.y+i.h/2),n=Math.min(i.w*t.grid/o,i.h*t.grid/s);return{image_id:e,width:o,height:s,x:r,y:a,scale:Mo(n,3),angle:0,opacity:.5}},Mo=(t,e=0)=>Math.round(t*10**e)/10**e,So=t=>{const e=t.angle*Math.PI/180,o=Math.abs(Math.cos(e)),s=Math.abs(Math.sin(e));return[t.width*o+t.height*s,t.width*s+t.height*o]},zo=(t,e="background")=>{const[o,s]=So(t),i=o*t.scale/2,r=s*t.scale/2;return{id:e,kind:"rect",style:"background",points:[t.x-i,t.y-r,t.x+i,t.y+r].map(t=>Math.round(t))}},Lo=(t,e)=>{const[o,s,i,r]=e.points,[a,n]=So(t),l=Math.sqrt(Math.abs(i-o)/a*(Math.abs(r-s)/n));return{...t,x:Math.round((o+i)/2),y:Math.round((s+r)/2),scale:Mo(l,3)||t.scale}},To=t=>{const e=Mo((t%360+540)%360-180,1);return-180===e?180:e},Ho=(t,e)=>({...t,angle:To(t.angle+e)}),Eo=(t,e)=>({...t,scale:Mo(t.scale*e,3)}),Do=(t,e)=>JSON.stringify(t??null)===JSON.stringify(e??null),No=(t,e)=>void 0!==e&&t?.[String(e)]||ko,Vo=t=>t.zones??Co,Ro=t=>t.toLowerCase().normalize("NFD").replace(/\p{Mn}/gu,"").replace(/[^\p{L}\p{N}]+/gu," ").trim(),Po=40;class Io{constructor(t){this._onChange=t}start(t){this.stop();const e={};this._token=e;const o=t(t=>{this._token===e&&(this.floors=t.floors??{},this._onChange())});this._unsub=o,o.catch(()=>{this._token===e&&(this._token=void 0,this._unsub=void 0)})}stop(){const t=this._unsub;this._unsub=void 0,this._token=void 0,t?.then(t=>t()).catch(()=>{})}clear(){this.floors&&(this.floors=void 0,this._onChange())}}const Oo=(t=document)=>{let e=t.activeElement;for(;e?.shadowRoot?.activeElement;)e=e.shadowRoot.activeElement;return e&&"function"==typeof e.focus?e:void 0};
/**
 * @license
 * Copyright 2017 Google LLC
 * SPDX-License-Identifier: BSD-3-Clause
 */let jo=class{constructor(t){}get _$AU(){return this._$AM._$AU}_$AT(t,e,o){this._$Ct=t,this._$AM=e,this._$Ci=o}_$AS(t,e){return this.update(t,e)}update(t,e){return this.render(...e)}};
/**
 * @license
 * Copyright 2018 Google LLC
 * SPDX-License-Identifier: BSD-3-Clause
 */const Uo={},Fo=(t=>(...e)=>({_$litDirective$:t,values:e}))(class extends jo{constructor(){super(...arguments),this.ot=Uo}render(t,e){return e()}update(t,[e,o]){if(Array.isArray(e)){if(Array.isArray(this.ot)&&this.ot.length===e.length&&e.every((t,e)=>t===this.ot[e]))return G}else if(this.ot===e)return G;return this.ot=Array.isArray(e)?Array.from(e):e,this.render(e,o)}}),Wo=t=>"number"==typeof t&&Number.isFinite(t)?t:null,qo=t=>{const e=(t=>{if(!Array.isArray(t))return null;const e=[];for(const o of t){const t=Wo(o?.vacuum?.x),s=Wo(o?.vacuum?.y),i=Wo(o?.map?.x),r=Wo(o?.map?.y);if(null===t||null===s||null===i||null===r)return null;if(e.push([t,s,i,r]),3===e.length)return e}return null})(t);if(!e)return null;const[[o,s,i,r],[a,n,l,c],[d,h,p,u]]=e,m=a-o,_=n-s,g=d-o,b=h-s,f=m*b-g*_;if(!f)return null;const v=l-i,y=p-i,w=c-r,x=u-r,$=(v*b-y*_)/f,k=(y*m-v*g)/f,C=(w*b-x*_)/f,A=(x*m-w*g)/f;return[$,C,k,A,i-$*o-k*s,r-C*o-A*s]},Zo=([t,e,o,s,i,r])=>{const a=t*s-e*o;return a?[s/a,-e/a,-o/a,t/a,(o*r-s*i)/a,(e*i-t*r)/a]:null},Bo=t=>{const e=Math.round(t.rotation/90)%2!=0;return Math.max(3,Math.min(12,.027*(e?t.height:t.width)))};class Ko{constructor(t,e){this._onChange=t,this._onReload=e}sync(t,e){if(!t)return void this.stop();if(this._unsub)return;const o={};this._token=o;const s=e(t=>{if(this._token!==o)return;if(t?.reload)return this._onReload();const e=(t=>{const e=t;if(!e||"string"!=typeof e.image||!e.image)return null;const o=Wo(e.map_id),s=qo(e.calibration);if(null===o||!s||!Zo(s))return null;const i=Array.isArray(e.hidden)?e.hidden:[];return{src:`data:image/png;base64,${e.image}`,toImage:s,mapId:o,hideRobot:i.includes("robot"),hidePath:i.includes("path")}})(t);e&&(this.frame=e,this._onChange())});this._token===o?(this._unsub=s,s.catch(()=>{this._token===o&&(this._token=void 0,this._unsub=void 0)})):s.then(t=>t()).catch(()=>{})}stop(){const t=this._unsub;this._unsub=void 0,this._token=void 0,t?.then(t=>t()).catch(()=>{})}clear(){this.frame&&(this.frame=void 0,this._onChange())}}const Go=(t,e)=>t===e||!!t&&!!e&&t.src===e.src&&!!t.hideRobot==!!e.hideRobot&&!!t.hidePath==!!e.hidePath&&t.toImage.every((t,o)=>t===e.toImage[o]),Yo=(t,e)=>{const o=new Image;o.onload=()=>e(!0),o.onerror=()=>e(!1),o.src=t};class Xo{constructor(t,e=Yo){this._onChange=t,this._load=e}request(t){return t?t.src===this.shown?.src?(this._pending=void 0,void(Go(t,this.shown)||(this.shown=t,this._onChange()))):void(t.src!==this._failed?t.src!==this._pending?.src?(this._pending=t,this._load(t.src,e=>{if(this._pending?.src!==t.src)return;const o=this._pending;this._pending=void 0,e?this.shown=o:(this._failed=t.src,this.shown=void 0),this._onChange()})):this._pending=t:this._pending=void 0):(this._pending=void 0,void(this.shown&&(this.shown=void 0,this._onChange())))}}class Jo{constructor(t,e){this._onChange=t,this._ms=e}track(t,e=!1){t||e?(this._cancel(),this.leaving=void 0):this._last&&(this.leaving={src:this._last.src,transform:this._last.transform},this._cancel(),this._timer=setTimeout(()=>{this._timer=void 0,this.leaving=void 0,this._onChange()},this._ms)),this._last=t?{src:t.src,transform:t.transform}:void 0}stop(){this._cancel(),this.leaving=this._last=void 0}_cancel(){void 0!==this._timer&&clearTimeout(this._timer),this._timer=void 0}}const Qo=t=>1===t||2===t||3===t,ts=12e6;let es=ts,os=-1/0;const ss=(t,e,o)=>Math.max(1,Math.min(6,Math.floor(Math.sqrt(o/(t*e))))),is=512,rs=t=>t>=1&&t<100?t:t>100&&t<200?t-100:0,as=t=>t>=1&&t<100?"room":t>100&&t<200?"wall":t>200&&t<232?"none":255===t||251===t?"wall":t===is?"carpet":254===t||253===t||252===t||t>0&&t<250?"floor":"none",ns=(t,e=0)=>{if(t.length>=8){const o=[[t[0],t[1]],[t[2],t[3]],[t[4],t[5]],[t[6],t[7]]];if(!e)return o;const s=-e*Math.PI/180,i=Math.cos(s),r=Math.sin(s),a=o.reduce((t,e)=>t+e[0],0)/4,n=o.reduce((t,e)=>t+e[1],0)/4;return o.map(([t,e])=>{const o=t-a,s=e-n;return[o*i+s*r+a,-o*r+s*i+n]})}const[o,s,i,r]=t;return[[o,s],[i,s],[i,r],[o,r]]};class ls{constructor(t,e,o=!1,s=!1){this._raw=t,this._names=e,this._robotAtDock=o;const i=t,r=e,a=o,n=i.size;this.empty=!!i.empty_map||!n||!i.data;const[l,c,,,d,h,p,u,m,_]=n??[0,0,0,0,1,1,50,0,[0,0,0,0],null],g=t=>!1===t[10]||0===t[10],b=new Set((i.segments??[]).filter(g).map(t=>Number(t[0])));this.left=l,this.top=c,this.width=d,this.height=h,this.grid=p||50,this.rotation=u||0;const f=b.size&&4===_?.length?_:m,[v,y,w,x]=4===f?.length?f:[0,0,0,0];this.bounds={x:v,y:y,w:Math.max(1,d-v-w),h:Math.max(1,h-y-x)},this.wifi=s,this.scale=ss(this.bounds.w,this.bounds.h,es),this.mapId=i.map_id??0,this.floorId=i.saved_map_id||i.map_id||0,this.frameId=i.frame_id??0,this.docked=!!i.docked,this.layers=new Map,this.roomGrid=new Uint8Array(d*h);let $=0;for(const[t,e]of Object.entries(i.data??{})){$=31*$+Number(t)|0;for(let t=0;t<e.length;t++)$=31*$+e[t]|0}this.layersKey=`${d}x${h}:${l},${c}:${$}:${[...b].join(",")}`;const k=new Map;for(const[t,e]of Object.entries(i.data??{})){const o=Number(t),i=s?0:rs(o);if(!b.has(i)&&(this.layers.set(o,e),i))for(let t=0;t+2<e.length;t+=3){k.set(i,(k.get(i)??0)+e[t+2]);const o=h-1-e[t+1];if(o<0||o>=h||e[t]<0||e[t]>=d)continue;const s=o*d+e[t];this.roomGrid.fill(i,s,Math.min(s+e[t+2],(o+1)*d))}}this.rooms=(i.segments??[]).map(t=>{const e=Number(t[0]);return{id:e,name:r[String(e)]??`#${e}`,x:Number(t[1]),y:Number(t[2]),colorIndex:Number(t[6]??e),order:Number(t[12]??0),hidden:g(t),floorMaterial:Number(t[8]??0),floorDirection:null==t[9]?null:Number(t[9]),area:(k.get(e)??0)*this.grid*this.grid/1e6}});const C=t=>t&&t.length>=2?{x:t[0],y:t[1],angle:t[2]??0}:null;this.charger=C(i.charger_position),this.robot=C(i.robot_position)??(a&&this.charger?{...this.charger}:null),this.walls=i.virtual_walls??[];const A=t=>ns(t.slice(0,8),t.length>=9&&Number(t[8])||0);this.noGo=(i.no_go??[]).map(A),this.noMop=(i.no_mop??[]).map(A),this.noMopHidden=(i.no_mop??[]).map(t=>t.length>=10&&!!Number(t[9])),this.angledZones=[...i.no_go??[],...i.no_mop??[]].some(t=>t.length>=9&&0!==Number(t[8])&&!!t[8]),this.activeAreas=(i.active_areas??[]).map(t=>ns(t)),this.activeSegments=i.active_segments??[],this.activePoints=(i.active_points??[]).filter(t=>t.length>=2),this.completedSegments=i.completed_segments??[],this.path=(i.path??[]).map(t=>({type:t[0],points:t.slice(1)})),this.obstacles=(i.obstacles??[]).map(t=>({key:String(t[0]),x:Number(t[1]),y:Number(t[2]),type:Number(t[3]),hasPicture:2===Number(t[6]),ignoreStatus:null==t[5]?null:Number(t[5])})),this.carpets=i.carpets?i.carpets.map(t=>ns(t.slice(0,8))):null,this.carpetEllipses=(i.carpets??[]).map(t=>!!t[9]),this.deletedCarpets=i.deleted_carpets?(t=>{const e=t.filter(t=>Array.isArray(t)&&t.length>=6).map(t=>({rect:[t[0],t[1],t[4],t[5]].map(t=>Math.round(Number(t))),id:t[8]})),o=e.length>0&&e.every(t=>"number"==typeof t.id&&Number.isInteger(t.id)&&t.id>=0);return e.map(t=>o?[...t.rect,t.id]:t.rect)})(i.deleted_carpets):null,this.carpetHidden=(i.carpets??[]).map(t=>!!t[13]);const M=(t,e)=>{if(t.length<9||null==t[8])return null;const o=[0,2,4,6].map(e=>Number(t[e])),s=[1,3,5,7].map(e=>Number(t[e]));return{id:Number(t[8]),objectType:e,type:null==t[12]?null:Number(t[12]),cleaning:null==t[10]?null:Number(t[10]),x:o.reduce((t,e)=>t+e,0)/4,y:s.reduce((t,e)=>t+e,0)/4}};this.carpetInfo=[...(i.carpets??[]).map(t=>M(t,1)),...(i.detected_carpets??[]).filter(t=>!0!==t[13]).map(t=>M(t,0))].filter(t=>!!t),this.detectedCarpets=(i.detected_carpets??[]).filter(t=>!0!==t[13]&&t.length>=8&&t.slice(0,8).every(t=>"number"==typeof t)).map(t=>ns(t.slice(0,8)));const S=i.router_position;this.router=S&&S.length>=2?{x:Number(S[0]),y:Number(S[1]),angle:0}:null,this.virtualThresholds=i.virtual_thresholds??null,this.passableThresholds=i.passable_thresholds??[],this.impassableThresholds=i.impassable_thresholds??[],this.ramps=(i.ramps??[]).map(A),this.furnitures=(i.furnitures??[]).map(t=>({x:t[0],y:t[1],width:t[2],height:t[3],type:t[4],editType:t[5]??0,angle:t[6]??0,scale:t[7]??1,segmentId:t[8]??0,furnitureId:t[9]??-1})),this.furnituresSupported=null!=i.furnitures,this.curtains=i.curtains??null}rebuilt(){return new ls(this._raw,this._names,this._robotAtDock,this.wifi)}toScreen(t,e){return[(t-this.left)/this.grid,this.height-(e-this.top)/this.grid]}toMm(t,e){return[Math.round(this.left+t*this.grid),Math.round(this.top+(this.height-e)*this.grid)]}roomAt(t,e){const o=Math.floor(t),s=Math.floor(e);return o<0||s<0||o>=this.width||s>=this.height?0:this.roomGrid[s*this.width+o]}screenAngle(t){return-t}}const cs=["#b9d4ee","#c4dfc0","#d5c9ee","#f5cdb3","#ecdfb4","#b7e0d6","#f1c4d1","#dbe6b4"],ds=["#3f6188","#43705a","#5e548c","#85594a","#7a6c44","#3b706d","#7c4c66","#5f7244"],hs=(t,e,o)=>t.getPropertyValue(e).trim()||o;let ps=null;const us=(t,e)=>{t.fillStyle="#000",t.fillStyle=e;const o=(t=>{if(/^#[0-9a-f]{6}$/i.test(t)){const e=parseInt(t.slice(1),16);return[e>>16&255,e>>8&255,255&e,255]}const e=t.match(/^rgba?\(([^)]+)\)$/);if(!e)return;const o=e[1].split(/[\s,/]+/).filter(Boolean);if(o.length<3)return;const[s,i,r]=o.slice(0,3).map(Number),a=o[3],n=void 0===a?1:a.endsWith("%")?Number(a.slice(0,-1))/100:Number(a);return[s,i,r,n].every(Number.isFinite)?[s,i,r,Math.round(255*n)]:void 0})(String(t.fillStyle));if(o)return o;t.save(),t.setTransform(1,0,0,1,0,0),t.globalCompositeOperation="copy",t.fillRect(0,0,1,1),t.restore();const s=t.getImageData(0,0,1,1).data,i=s[3];return i?[Math.round(255*s[0]/i),Math.round(255*s[1]/i),Math.round(255*s[2]/i),i]:[0,0,0,0]},ms=(t,e)=>{if(ps??=document.createElement("canvas").getContext("2d",{willReadFrequently:!0}),!ps)return t;const[o,s,i,r]=us(ps,t);return`rgba(${o}, ${s}, ${i}, ${r/255*e})`},_s=t=>t?-t:0,gs=(t,e,o)=>{const s=-_s(t)*Math.PI/180,i=Math.cos(s),r=Math.sin(s),a=t=>Math.round(1e6*t)/1e6+0;return[a(e*i-o*r),a(e*r+o*i)]},bs=(t,e,o,s)=>{if(e.wifi){return{2:o.wall,10:"#9e9e9e",11:"#e53935",12:"#fb8c00",13:"#c0ca33",14:"#43a047"}[t]??null}switch(as(t)){case"room":{const e=s.get(t)??t;return o.rooms[e%o.rooms.length]}case"floor":return o.floor;default:return null}},fs=t=>{const e=[],o=[];for(const s of t.layers.keys()){if(t.wifi){s!==is&&e.push(s);continue}const i=as(s);"wall"===i?o.push(s):"room"!==i&&"floor"!==i||e.push(s)}return{floors:e,walls:o}};class vs extends Error{}const ys=t=>{const{width:e,height:o}=t.canvas;if(e<1||o<1)return!0;const s=e-1,i=o-1;t.save(),t.setTransform(1,0,0,1,0,0),t.globalCompositeOperation="source-over",t.globalAlpha=1,t.filter="none",t.fillStyle="#fff",t.fillRect(s,i,1,1);const r=255===t.getImageData(s,i,1,1).data[3];return t.clearRect(s,i,1,1),t.restore(),r},ws=(t,e)=>{const o=t.getContext("2d",e);if(!o||!ys(o))throw new vs;return o};let xs;const $s=(t,e,o,s)=>{const{x:i,y:r}=o.bounds;let a=1/0,n=1/0,l=-1/0,c=-1/0;for(const t of e)for(let e=0;e+2<t.length;e+=3){const s=o.height-1-t[e+1]-r,d=t[e]-i;a=Math.min(a,d),l=Math.max(l,d+t[e+2]),n=Math.min(n,s),c=Math.max(c,s+1)}if(a===1/0)return;a-=1,n-=1,l+=1,c+=1;const d=l-a,h=c-n,p=document.createElement("canvas"),u=document.createElement("canvas");try{ks(t,e,o,s,p,u,{x0:a,y0:n,w:d,h:h})}finally{p.width=p.height=0,u.width=u.height=0}},ks=(t,e,o,s,i,r,{x0:a,y0:n,w:l,h:c})=>{const{x:d,y:h}=o.bounds,p=o.scale;i.width=l,i.height=c;const u=ws(i);u.fillStyle="#fff";for(const t of e)for(let e=0;e+2<t.length;e+=3){const s=o.height-1-t[e+1]-h;u.fillRect(t[e]-d-a,s-n,t[e+2],1)}r.width=l*p,r.height=c*p;const m=ws(r,{willReadFrequently:!0});m.imageSmoothingEnabled=!0,m.imageSmoothingQuality="high",m.drawImage(i,0,0,l*p,c*p);const[_,g,b,f]=(t=>{xs||(xs=document.createElement("canvas"),xs.width=xs.height=1);const e=xs.getContext("2d",{willReadFrequently:!0});if(!e)throw new vs;return us(e,t)})(s),v=m.getImageData(0,0,r.width,r.height),y=v.data;for(let t=0;t<y.length;t+=4)y[t+3]>=128?(y[t]=_,y[t+1]=g,y[t+2]=b,y[t+3]=f):y[t+3]=0;m.putImageData(v,0,0),t.drawImage(r,a*p,n*p)},Cs=(t,e)=>e>0?Math.ceil(e*t.scale)+3*t.scale:0,As=(t,e,o)=>{const{w:s,h:i}=e.bounds,r=Cs(e,o);t.width=s*e.scale+2*r,t.height=i*e.scale+2*r;const a=t.getContext("2d");return a&&ys(a)?(a.clearRect(0,0,t.width,t.height),a.translate(r,r),a):null},Ms=new WeakMap,Ss=(t,e,o,s,i=!1)=>{const{structure:r,specks:a}=(t=>{let e=Ms.get(t);if(!e){const o=(t.wifi?[255,251]:fs(t).walls).map(e=>t.layers.get(e)).filter(t=>!!t);e=Ts(o,t),Ms.set(t,e)}return e})(e);a.length&&(t.save(),i&&(t.globalCompositeOperation="source-atop"),$s(t,[a],e,o.speck),t.restore()),r.length&&s>0?Es(t,[r],e,o,s):r.length&&$s(t,[r],e,o.wall)},zs=t=>{try{return t(),!0}catch(t){if(t instanceof vs)return!1;throw t}},Ls=(t,e,o,s)=>{const i=As(t,e,s);if(!i)throw new vs;const r=new Map(e.rooms.map(t=>[t.id,t.colorIndex])),a=new Map;for(const t of fs(e).floors){const s=e.layers.get(t),i=bs(t,e,o,r);i&&(a.has(i)||a.set(i,[]),a.get(i).push(s))}for(const[t,o]of a)$s(i,o,e,t);s>0&&Hs(i,e,o);const n=e.layers.get(is);n&&Ds(i,n,e,o.carpet),Ss(i,e,o,s)},Ts=(t,e)=>{const{x:o,y:s,w:i,h:r}=e.bounds,a=new Uint8Array(i*r);for(const n of t)for(let t=0;t+2<n.length;t+=3){const l=e.height-1-n[t+1]-s;if(!(l<0||l>=r))for(let e=0;e<n[t+2];e++){const s=n[t]+e-o;s>=0&&s<i&&(a[l*i+s]=1)}}const n=[],l=[];for(let t=0;t<a.length;t++){if(1!==a[t])continue;for(l.length=0,n.push(t),a[t]=4;n.length;){const t=n.pop();l.push(t);const e=t%i,o=(t-e)/i;for(let t=-1;t<=1;t++)for(let s=-1;s<=1;s++){const l=e+s,c=o+t;if(l<0||c<0||l>=i||c>=r)continue;const d=c*i+l;1===a[d]&&(a[d]=4,n.push(d))}}const e=l.length<=12?3:2;for(const t of l)a[t]=e}const c=t=>{const n=[];for(let l=0;l<r;l++){let r=0;for(;r<i;){if(a[l*i+r]!==t){r++;continue}const c=r;for(;r<i&&a[l*i+r]===t;)r++;n.push(c+o,e.height-1-(l+s),r-c)}}return n};return{structure:c(2),specks:c(3)}},Hs=(t,e,o)=>{const s=document.createElement("canvas");try{s.width=t.canvas.width,s.height=t.canvas.height;const i=ws(s);i.drawImage(t.canvas,0,0),i.globalCompositeOperation="source-in",i.fillStyle=o.slab,i.fillRect(0,0,s.width,s.height);const r=Math.max(2,Math.round(1.5*e.scale)),[a,n]=gs(e.rotation,0,1);t.save(),t.setTransform(1,0,0,1,0,0),t.globalCompositeOperation="destination-over";for(let e=1;e<=r;e++)t.drawImage(s,a*e,n*e);t.restore()}finally{s.width=s.height=0}},Es=(t,e,o,s,i)=>{const r=document.createElement("canvas"),a=document.createElement("canvas");try{r.width=t.canvas.width,r.height=t.canvas.height;const n=ws(r);$s(n,e,o,s.wallSide);const l=Math.round(i*o.scale),[c,d]=gs(o.rotation,0,-1),[h,p]=gs(o.rotation,o.scale,1.5*o.scale);if(((t=("undefined"==typeof CanvasRenderingContext2D?void 0:CanvasRenderingContext2D.prototype))=>!!t&&"filter"in t)()){t.save(),t.filter=`blur(${Math.max(1,o.scale)}px)`,t.globalAlpha=.35,t.globalCompositeOperation="source-atop",a.width=r.width,a.height=r.height;const e=ws(a);e.drawImage(r,0,0),e.globalCompositeOperation="source-in",e.fillStyle="#000",e.fillRect(0,0,a.width,a.height),t.drawImage(a,h,p),t.restore(),a.width=a.height=0}for(let e=0;e<l;e++)t.drawImage(r,c*e,d*e);n.globalCompositeOperation="source-in",n.fillStyle=s.wall,n.fillRect(0,0,r.width,r.height),t.drawImage(r,c*l,d*l)}finally{r.width=r.height=0,a.width=a.height=0}},Ds=(t,e,o,s)=>{const{x:i,y:r}=o.bounds,a=o.scale;t.strokeStyle=s,t.lineWidth=1,t.beginPath();for(let s=0;s+2<e.length;s+=3){const n=(o.height-1-e[s+1]-r)*a;for(let o=0;o<e[s+2];o++){const r=(e[s]+o-i)*a;t.moveTo(r,n+a),t.lineTo(r+a,n)}}t.stroke()},Ns=400;let Vs=0;const Rs=()=>`s${Date.now().toString(36)}${(Vs++).toString(36)}`,Ps=(t,e,o,s)=>({id:Rs(),kind:"rect",style:s,points:[Math.round(t-o/2),Math.round(e-o/2),Math.round(t+o/2),Math.round(e+o/2)]}),Is=(t,e,o,s)=>({id:Rs(),kind:"line",style:s,points:[Math.round(t-o/2),Math.round(e),Math.round(t+o/2),Math.round(e)]}),Os=t=>{const[e,o,s,i]=t.points.map(Math.round);return"line"===t.kind?[e,o,s,i]:[Math.min(e,s),Math.min(o,i),Math.max(e,s),Math.max(o,i)]},js=c`
    :host {
      display: block;
      position: relative;
      overflow: hidden;
      touch-action: none;
      user-select: none;
      -webkit-user-select: none;
      -webkit-touch-callout: none;
    }
    /* Page qui défile ou carte verrouillée : le navigateur garde le défilement à un doigt. */
    :host([cooperative]),
    :host([locked]) {
      touch-action: pan-x pan-y;
    }
    :host([locked]) .viewport {
      cursor: default;
    }
    .shapes .body,
    .shapes .handle,
    .shapes .target,
    .shapes .delete {
      touch-action: none;
    }
    .shapes .delete:focus-visible {
      outline: 2px solid var(--primary-color);
    }
    .hint {
      position: absolute;
      inset: 0;
      display: flex;
      align-items: center;
      justify-content: center;
      padding: 16px;
      text-align: center;
      font-size: 16px;
      font-weight: 500;
      color: #fff;
      background: rgba(0, 0, 0, 0.45);
      pointer-events: none;
      z-index: 4;
    }
    .viewport {
      position: absolute;
      inset: 0;
      cursor: grab;
    }
    .viewport.gesture {
      cursor: grabbing;
    }
    .world {
      position: absolute;
      inset: 0;
      transform-origin: 0 0;
      transition: transform 0.35s ease;
    }
    .stage {
      position: absolute;
      left: 0;
      top: 0;
      transform-origin: 0 0;
    }
    canvas,
    .overlay {
      position: absolute;
      inset: 0;
      width: 100%;
      height: 100%;
    }
    /* Carte native : image posée par sa matrice de calage (pixels de l'image → plateau). */
    img.native {
      position: absolute;
      left: 0;
      top: 0;
      transform-origin: 0 0;
      max-width: none;
      pointer-events: none;
      user-select: none;
    }
    /* Passage carte native ↔ dessin : fondu enchaîné (le dessin passe au-dessus de l'image). */
    canvas.base,
    canvas.selection {
      transition: opacity 0.3s ease;
    }
    canvas.base.under-native {
      opacity: 0;
    }
    /* Pièces choisies : teinte par-dessus l'image, qui reste visible. */
    canvas.selection.over-native {
      opacity: 0.55;
    }
    @media (prefers-reduced-motion: reduce) {
      canvas.base,
      canvas.selection {
        transition: none;
      }
    }
    .overlay {
      overflow: visible;
      pointer-events: none;
    }
    .no-go {
      fill: rgba(var(--rgb-error-color, 219, 68, 55), 0.18);
      stroke: var(--error-color, #db4437);
      stroke-width: 1.5;
      vector-effect: non-scaling-stroke;
    }
    .no-mop {
      fill: rgba(var(--rgb-info-color, 3, 155, 229), 0.18);
      stroke: var(--info-color, #039be5);
      stroke-width: 1.5;
      vector-effect: non-scaling-stroke;
    }
    .active {
      fill: rgba(var(--rgb-primary-color, 3, 169, 244), 0.15);
      stroke: var(--primary-color);
      stroke-width: 1.5;
      stroke-dasharray: 5 4;
      vector-effect: non-scaling-stroke;
    }
    .carpet {
      fill: rgba(127, 127, 127, 0.12);
      stroke: var(--secondary-text-color);
      stroke-width: 1;
      stroke-dasharray: 2 2;
      vector-effect: non-scaling-stroke;
    }
    .ramp {
      fill: rgba(var(--rgb-warning-color, 255, 166, 0), 0.15);
      stroke: var(--warning-color, #ffa600);
      stroke-width: 1;
      vector-effect: non-scaling-stroke;
    }
    .furniture {
      fill: rgba(127, 127, 127, 0.18);
      stroke: var(--secondary-text-color);
      stroke-width: 1;
      vector-effect: non-scaling-stroke;
    }
    .cleaning-zone {
      fill: rgba(var(--rgb-primary-color, 3, 169, 244), 0.12);
      stroke: var(--primary-color);
      stroke-width: 1;
      stroke-dasharray: 3 2;
      vector-effect: non-scaling-stroke;
    }
    .label.zone-name {
      font-style: italic;
      color: var(--primary-color);
    }
    .threshold {
      stroke: var(--warning-color, #ffa600);
      stroke-width: 3;
      stroke-dasharray: 4 3;
      stroke-linecap: round;
      vector-effect: non-scaling-stroke;
    }
    .threshold.passable {
      stroke: var(--success-color, #43a047);
      stroke-dasharray: none;
    }
    .threshold.impassable {
      stroke: var(--error-color, #db4437);
      stroke-dasharray: none;
    }
    .hint-live {
      display: contents;
    }
    .obstacle {
      position: absolute;
      left: 0;
      top: 0;
      width: 14px;
      height: 14px;
      padding: 0;
      border-radius: 50%;
      border: 2px solid var(--card-background-color, #fff);
      background: var(--warning-color, #ffa600);
      pointer-events: auto;
      cursor: pointer;
    }
    .obstacle.photo {
      width: 18px;
      height: 18px;
      background: var(--error-color, #db4437);
    }
    /* Cible tactile d'au moins 24 px (le point reste petit à l'écran). */
    .obstacle::before {
      content: "";
      position: absolute;
      inset: -7px;
      border-radius: 50%;
    }
    .wall {
      stroke: var(--error-color, #db4437);
      stroke-width: 3;
      stroke-linecap: round;
      vector-effect: non-scaling-stroke;
    }
    .markers {
      position: absolute;
      inset: 0;
      pointer-events: none;
    }
    .labels {
      transition: opacity 0.15s ease;
    }
    .labels.tilting {
      opacity: 0;
      transition: none;
    }
    .label,
    .marker {
      position: absolute;
      left: 0;
      top: 0;
      will-change: transform;
    }
    .label {
      padding: 2px 8px;
      border-radius: 10px;
      font-size: 12px;
      font-weight: 500;
      white-space: nowrap;
      color: var(--primary-text-color);
      background: var(--card-background-color, #fff);
      background: color-mix(in srgb, var(--card-background-color, #fff) 80%, transparent);
      box-shadow: 0 1px 3px rgba(0, 0, 0, 0.18);
    }
    .order {
      display: inline-flex;
      align-items: center;
      justify-content: center;
      min-width: 16px;
      height: 16px;
      margin-right: 5px;
      border-radius: 8px;
      font-size: 11px;
      background: var(--primary-color);
      color: var(--text-primary-color, #fff);
    }
    /* Étiquette sélectionnée (déjà de la couleur principale) : rang en couleurs inversées. */
    .label.selected .order {
      background: var(--text-primary-color, #fff);
      color: var(--primary-color);
      font-weight: 700;
    }
    .label.done .done-mark {
      margin-right: 4px;
      color: var(--success-color, #43a047);
      font-weight: 700;
    }
    .label.current {
      box-shadow: 0 0 0 2px var(--primary-color), 0 1px 3px rgba(0, 0, 0, 0.18);
    }
    .label.out {
      opacity: 0.5;
    }
    .pulse {
      display: inline-block;
      width: 8px;
      height: 8px;
      margin-right: 6px;
      border-radius: 50%;
      background: var(--primary-color);
      animation: pulse 1.4s ease-out infinite;
    }
    @media (prefers-reduced-motion: reduce) {
      .pulse {
        animation: none;
      }
    }
    @keyframes pulse {
      0% {
        box-shadow: 0 0 0 0 rgba(3, 169, 244, 0.6);
        box-shadow: 0 0 0 0 color-mix(in srgb, var(--primary-color) 60%, transparent);
      }
      100% {
        box-shadow: 0 0 0 8px transparent;
      }
    }
    .label.selected {
      color: var(--text-primary-color, #fff);
      background: var(--primary-color);
    }
    .marker {
      width: 0;
      height: 0;
    }
    /* Cible discrète : anneau pointillé centré sur le point visé. */
    .marker.target span {
      position: absolute;
      left: -9px;
      top: -9px;
      width: 14px;
      height: 14px;
      border: 2px dashed var(--primary-color, #03a9f4);
      border-radius: 50%;
      pointer-events: none;
    }
    .shapes {
      position: absolute;
      inset: 0;
      width: 100%;
      height: 100%;
      pointer-events: none;
      overflow: visible;
    }
    .shapes .body,
    .shapes .handle,
    .shapes .delete {
      pointer-events: auto;
      cursor: move;
    }
    .shapes .body {
      stroke-width: 2;
    }
    .shapes polygon.zone {
      fill: rgba(var(--rgb-primary-color, 3, 169, 244), 0.22);
      stroke: var(--primary-color);
    }
    .shapes polygon.no-go {
      fill: rgba(var(--rgb-error-color, 219, 68, 55), 0.22);
      stroke: var(--error-color, #db4437);
    }
    .shapes polygon.no-mop {
      fill: rgba(var(--rgb-info-color, 3, 155, 229), 0.22);
      stroke: var(--info-color, #039be5);
    }
    .shapes line.body {
      stroke: var(--error-color, #db4437);
      stroke-width: 5;
      stroke-linecap: round;
    }
    .shapes polygon.carpet {
      fill: rgba(127, 127, 127, 0.25);
      stroke: var(--secondary-text-color);
    }
    .shapes polygon.frame {
      fill: none;
      stroke: var(--primary-color);
      stroke-width: 2;
      stroke-dasharray: 8 5;
      pointer-events: none;
    }
    .shapes .move-handle {
      pointer-events: auto;
      cursor: move;
      touch-action: none;
    }
    .shapes .move-handle circle {
      fill: var(--primary-color);
      stroke: var(--card-background-color, #fff);
      stroke-width: 2.5;
    }
    .shapes .move-handle path {
      fill: none;
      stroke: var(--text-primary-color, #fff);
      stroke-width: 2;
      stroke-linecap: round;
      stroke-linejoin: round;
    }
    .shapes polygon.furniture {
      fill: rgba(127, 127, 127, 0.3);
      stroke: var(--primary-text-color);
    }
    .shapes polygon.cleaning-zone {
      fill: rgba(var(--rgb-primary-color, 3, 169, 244), 0.2);
      stroke: var(--primary-color);
      stroke-dasharray: 6 4;
    }
    .shapes text.shape-label {
      fill: var(--primary-text-color);
      font-size: 12px;
      font-style: italic;
      text-anchor: middle;
      dominant-baseline: middle;
      pointer-events: none;
      paint-order: stroke;
      stroke: var(--card-background-color, #fff);
      stroke-width: 3px;
    }
    .shapes line.curtain {
      stroke: var(--info-color, #039be5);
    }
    .shapes line.threshold {
      stroke: var(--warning-color, #ffa600);
    }
    .shapes line.split {
      stroke: var(--primary-color);
      stroke-dasharray: 10 6;
    }
    .shapes .handle {
      fill: var(--card-background-color, #fff);
      stroke: var(--primary-color);
      stroke-width: 2.5;
      cursor: nwse-resize;
    }
    .shapes .delete {
      cursor: pointer;
    }
    .shapes .target {
      pointer-events: auto;
      cursor: move;
    }
    .target-halo {
      fill: rgba(var(--rgb-primary-color, 3, 169, 244), 0.22);
      stroke: var(--primary-color);
      stroke-width: 2;
      stroke-dasharray: 4 3;
    }
    .target-dot {
      fill: var(--primary-color);
      stroke: var(--card-background-color, #fff);
      stroke-width: 3;
    }
    .shapes .delete circle {
      fill: var(--error-color, #db4437);
    }
    .shapes .delete path {
      stroke: #fff;
      stroke-width: 2;
      stroke-linecap: round;
    }
    .marker svg {
      position: absolute;
      transform: translate(-50%, -50%);
    }
    .robot {
      z-index: 2;
    }
`,Us=t=>(e,o)=>{const[s,i]=t.toScreen(e,o);return`${s-t.bounds.x},${i-t.bounds.y}`},Fs=t=>{if(t.length<3)return`M${t.map(t=>t.join(",")).join(" L")}`;let e=`M${t[0][0]},${t[0][1]}`;for(let o=1;o<t.length-1;o++)e+=` Q${t[o][0]},${t[o][1]} ${(t[o][0]+t[o+1][0])/2},${(t[o][1]+t[o+1][1])/2}`;const o=t[t.length-1];return`${e} L${o[0]},${o[1]}`},Ws=(t,e)=>e.map(([e,o])=>Us(t)(e,o)).join(" "),qs=(t,e,o,s="furniture")=>{const i=t.grid,[r,a]=e(o.x,o.y).split(",").map(Number),n=o.width/i,l=o.height/i;return K`<rect class=${s} x=${r-n/2} y=${a-l/2} width=${n} height=${l} rx="0.6"
      transform="rotate(${-o.angle} ${r} ${a})" />`},Zs=(t,e,o,s,i,r=[])=>{const a=((t,e)=>{let o,s=e;for(const e of t.path){const t=Math.min(Math.floor(e.points.length/2),s);if(t>0&&(o=[e.points[2*(t-1)],e.points[2*(t-1)+1]]),s-=t,s<=0)break}return o})(t,i),n=a?e(a[0],a[1]):"",l=[n,...r.map(([t,o])=>e(t,o)),e(s.x,s.y)].filter(Boolean).join(" ");return K`<polyline class="tail" data-start=${n} points=${l} fill="none" stroke=${o}
      stroke-width="1.5" vector-effect="non-scaling-stroke" stroke-linecap="round" stroke-linejoin="round" />`},Bs=(t,e,o,s,i)=>{const r=((t,e,o)=>{let s=o;const i=[];for(const o of t.path){const t=[];for(let i=0;i+1<o.points.length&&s>0;i+=2,s--)t.push(e(o.points[i],o.points[i+1]).split(",").map(Number));t.length&&i.push({cleaning:Qo(o.type),pts:t})}return i})(t,o,i),a=r.reduce((t,e)=>t+e.pts.length,0),n=240/t.grid,l=K`<g opacity=${e.cleanedOpacity}>
      ${r.filter(t=>t.cleaning&&t.pts.length>1).map(t=>K`<path d=${Fs(t.pts)} fill="none" stroke=${e.cleaned} stroke-width=${n}
          stroke-linejoin="round" stroke-linecap="round" />`)}
    </g>`;let c=0;const d=Math.max(8,Math.ceil(a/6)),h=r.flatMap(t=>{const e=[];for(let o=0;o<t.pts.length-1;o+=d){const i=t.pts.slice(o,o+d+1),r=.3+.7*Math.min(1,(c+o+i.length)/Math.max(1,a));e.push(K`<path d=${Fs(i)} fill="none" stroke=${s} stroke-opacity=${r.toFixed(2)}
          stroke-width="1.5" vector-effect="non-scaling-stroke" stroke-linejoin="round" stroke-linecap="round"
          stroke-dasharray=${t.cleaning?"none":"4 3"} />`)}return c+=t.pts.length,e});return K`${l}${h}`},Ks=(t,e)=>({x:(t.x+e.x)/2,y:(t.y+e.y)/2}),Gs=(t,e)=>Math.hypot(t.x-e.x,t.y-e.y),Ys=(t,e,o)=>t.dispatchEvent(new CustomEvent(e,void 0===o?{bubbles:!0,composed:!0}:{detail:o,bubbles:!0,composed:!0})),Xs=3e3,Js=(t,e)=>((e-t)%360+540)%360-180,Qs=(t,e)=>180*Math.atan2(e.y-t.y,e.x-t.x)/Math.PI,ti=t=>t.path.reduce((t,e)=>t+Math.floor(e.points.length/2),0);class ei{constructor(t,e){this._frame=t,this._redraw=e,this.pathShown=1/0,this.passed=[],this._interval=2500,this._lastPoseAt=0,this._raf=0}get animating(){return!!this._anim}resume(){this._anim&&this._settle({...this._anim.to})}stop(){cancelAnimationFrame(this._raf)}update(t,e){const o=t.robot,s=performance.now();if(!o||!this.pose||!e)return void this._settle(o??void 0);if(o.x===this._anim?.to.x&&o.y===this._anim?.to.y&&o.angle===this._anim?.to.angle)return;if(o.x===this.pose.x&&o.y===this.pose.y&&o.angle===this.pose.angle)return;const i=s-this._lastPoseAt;if(this._lastPoseAt&&i<1e4&&(this._interval=.6*this._interval+.4*i),this._lastPoseAt=s,Math.hypot(o.x-this.pose.x,o.y-this.pose.y)>Xs)return void this._settle(o);const r=ti(e),a=Math.min(r,this._anim?this._reachedShown(this._anim):1/0),n=[{x:this.pose.x,y:this.pose.y,shown:a,onPath:!1,angle:this.pose.angle}];this._anim&&n.push(...this._remaining(this._anim)),n.push(...this._newPoints(t,r,this.pose,o)),n.push({x:o.x,y:o.y,shown:Math.max(r,...n.map(t=>t.shown)),onPath:!1,angle:o.angle});const l=[0];for(let t=1;t<n.length;t++)l.push(l[t-1]+Math.hypot(n[t].x-n[t-1].x,n[t].y-n[t-1].y));const c=this._orient(n,l);this._anim={route:n,cum:l,to:{x:o.x,y:o.y,angle:n[n.length-1].angle},follows:c,t0:s,dur:Math.min(6e3,Math.max(800,this._interval))},this.pathShown=a,this.passed=[],cancelAnimationFrame(this._raf),this._raf=requestAnimationFrame(()=>this._tick())}_settle(t){this.pose=t,this._anim=void 0,this.pathShown=1/0,this.passed=[]}_orient(t,e){const o=t.length-1,s=e[o],i=t[0].angle,r=i+Js(i,t[o].angle),a=t.slice(0,o).reverse().find(e=>Math.hypot(t[o].x-e.x,t[o].y-e.y)>=50),n=!!a&&Math.abs(Js(Qs(a,t[o]),t[o].angle))<=60;let l=i;for(let a=1;a<o;a++){const o=n&&e[a+1]-e[a]>=1?Qs(t[a],t[a+1]):null;l=null===o?n?l:i+(r-i)*e[a]/Math.max(s,1):l+Js(l,o),t[a].angle=l}return t[o].angle=n?l+Js(l,t[o].angle):r,n}_newPoints(t,e,o,s){if(ti(t)<e)return[];const i=((t,e)=>{const o=[];let s=0;for(const i of t.path)for(let t=0;t+1<i.points.length;t+=2,s++)s>=e&&o.push([i.points[t],i.points[t+1]]);return o})(t,e);return i.length>60||!i.every(([t,e])=>((t,e)=>Math.hypot(t-o.x,e-o.y)<=Xs&&Math.hypot(t-s.x,e-s.y)<=Xs)(t,e))?[]:i.map(([t,o],s)=>({x:t,y:o,shown:e+s+1,onPath:!0,angle:0}))}_reachedShown(t){const e=this._distance(t);return Math.max(t.route[0].shown,...t.route.filter((o,s)=>t.cum[s]<=e).map(t=>t.shown))}_remaining(t){const e=this._distance(t);return t.route.filter((o,s)=>s>0&&t.cum[s]>e)}_distance(t){return Math.min(1,(performance.now()-t.t0)/t.dur)*t.cum[t.cum.length-1]}_tick(){const t=this._anim;if(!t)return;const e=Math.min(1,(performance.now()-t.t0)/t.dur);if(e>=1)return this._settle({...t.to}),void this._redraw();const o=e*t.cum[t.cum.length-1];let s=0;for(;s+1<t.route.length-1&&t.cum[s+1]<=o;)s++;const i=t.route[s],r=t.route[s+1],a=t.cum[s+1]-t.cum[s],n=o-t.cum[s],l=a>0?Math.min(1,n/a):1,c=t.follows?a>0?Math.min(1,Math.max(0,(n-Math.max(0,a-150))/Math.min(150,a))):1:l;this.pose={x:i.x+(r.x-i.x)*l,y:i.y+(r.y-i.y)*l,angle:i.angle+(r.angle-i.angle)*c},this.passed=t.route.slice(1,s+1).filter(t=>t.onPath&&t.shown>this.pathShown).map(t=>[t.x,t.y]),this._frame(),this._raf=requestAnimationFrame(()=>this._tick())}}class oi{constructor(t){this._host=t,this._drawnKey="",this._selectionKey="",this._selectionRetryAt=0,this._paletteSerial=0}draw(t){const{canvas:e,model:o}=t;t.palette!==this._paletteRef&&(this._paletteRef=t.palette,this._paletteSerial++);const s=`${o.layersKey}:${this._paletteSerial}:${t.tilted}:${o.rotation}:${o.scale}`,i=`${s}:${o.rooms.map(t=>t.colorIndex).join(",")}`;if(void 0!==this._retryTimer||t.gaveUp===o)return;let r=!1,a=!1,n=!1;const l=this._host.nativeActive();if(l?e.width&&void 0===this._clearTimer&&(this._clearTimer=window.setTimeout(()=>{this._clearTimer=void 0;const t=this._host.canvas();this._host.nativeActive()&&t&&(t.width=t.height=0,this._drawnKey="")},t.fadeMs+50)):(window.clearTimeout(this._clearTimer),this._clearTimer=void 0),!l&&(i!==this._drawnKey||e.width<=1)){n=!0;const s=((t,e,o,s=0)=>zs(()=>Ls(t,e,o,s)))(e,o,t.palette,t.relief);this._drawnKey=s?i:"",r=!s}const c=`${s}:${[...t.selected].join(",")}`;if(t.selectionCanvas&&c!==this._selectionKey&&Date.now()>=this._selectionRetryAt){n=!0;const e=((t,e,o,s,i=0)=>!s.size||e.wifi?(t.width=t.height=0,!0):zs(()=>{const r=As(t,e,i);if(!r)throw new vs;const a=fs(e).floors.filter(t=>"room"===as(t)&&s.has(t)).map(t=>e.layers.get(t));a.length&&$s(r,a,e,o.selected),Ss(r,e,o,i,!0)}))(t.selectionCanvas,o,t.palette,t.selected,t.relief);this._selectionKey=e?c:"",a=!e,e||(t.selectionCanvas.width=t.selectionCanvas.height=0)}if(r||a){const t=((t,e)=>t||"give-up"!==e?e:"selection-later")(r,((t,e,o)=>t.scale>ss(t.bounds.w,t.bounds.h,o)?"rebuild":o<e?"retry":"give-up")(o,es,((t=Date.now())=>(os=t,es=Math.max(15e5,Math.floor(es/2))))()));if("selection-later"===t)return this._selectionRetryAt=Date.now()+3e4,window.clearTimeout(this._selectionTimer),void(this._selectionTimer=window.setTimeout(()=>{this._selectionTimer=void 0,this._host.requestUpdate()},3e4));if("give-up"===t)return void this._host.gaveUp(o);"rebuild"===t&&this._host.tooLarge(),this._retryTimer=window.setTimeout(()=>{this._retryTimer=void 0,this._host.requestUpdate()},1e3)}else n&&((t=Date.now())=>{es<ts&&t-os>=6e5&&(os=t,es=Math.min(ts,2*es))})()}release(t){window.clearTimeout(this._retryTimer),this._retryTimer=void 0,window.clearTimeout(this._selectionTimer),this._selectionTimer=void 0,this._selectionRetryAt=0,window.clearTimeout(this._clearTimer),this._clearTimer=void 0;for(const e of t)e&&(e.width=e.height=0);this._drawnKey=this._selectionKey=""}}const si=K`
  <svg width="26" height="26" viewBox="-13 -13 26 26">
    <circle r="11.5" fill="var(--card-background-color, #fff)" stroke="var(--primary-color)" stroke-width="2" />
    <circle r="4" fill="var(--primary-color)" />
    <path d="M6 -4 L10.5 0 L6 4 Z" fill="var(--primary-color)" />
  </svg>`,ii=K`
  <svg width="22" height="22" viewBox="-11 -11 22 22">
    <circle r="10" fill="var(--info-color, #039be5)" />
    <rect x="-5.5" y="1" width="11" height="4" rx="1" fill="#fff" />
    <path d="M-3 1 V-3 M3 1 V-3" stroke="#fff" stroke-width="1.6" stroke-linecap="round" />
    <path d="M-6 -4.5 A7 7 0 0 1 6 -4.5" fill="none" stroke="#fff" stroke-width="1.4" stroke-linecap="round" />
  </svg>`,ri=K`
  <svg width="22" height="22" viewBox="-11 -11 22 22">
    <circle r="10" fill="var(--success-color, #43a047)" />
    <path d="M1.5 -6 L-4 1 H-0.5 L-1.5 6 L4 -1 H0.5 Z" fill="#fff" />
  </svg>`,ai=(t,e,o)=>{if(!t)return[e,o];const s=t.transformPoint(new DOMPoint(e,o,0,1));return[s.x/s.w,s.y/s.w]};let ni=class extends pt{constructor(){super(...arguments),this.selected=new Set,this.shapes=[],this.hideRestrictions=!1,this.showOrder=!1,this.cooperative=!1,this.locked=!1,this.tilted=!1,this.insetBottom=0,this.preview=!1,this.native=null,this.background=null,this.cleaningZones=Co,this._nativeLoader=new Xo(()=>this.requestUpdate()),this._tilting=!1,this._fade=new Jo(()=>this.requestUpdate(),350),this._held=0,this._located=!1,this._scale=1,this._tx=0,this._ty=0,this._gesture=!1,this._fit=1,this._userMoved=!1,this._pointers=new Map,this._pinchDist=0,this._layers=new oi({requestUpdate:()=>this.requestUpdate(),canvas:()=>this._canvas,nativeActive:()=>!!this._nativeActive,tooLarge:()=>Ys(this,"map-too-large"),gaveUp:t=>this._renderGaveUp=t}),this._robot=new ei(()=>this._applyRobot(),()=>this.requestUpdate()),this._touchHandler={passive:!1,handleEvent:t=>{const e=t.target;if("touchmove"===t.type&&this._drag&&t.cancelable&&t.touches.length<2&&e?.closest?.(".shapes"))return void t.preventDefault();if(!this.cooperative||this.locked)return;const o=this._mapTouches(t);if("touchend"===t.type||"touchcancel"===t.type||o.length<2)return this._touch=void 0,void(0===o.length&&(this._gesture=!1));t.preventDefault();const s=this._touchInfo(o);this._touch&&(this._gesture=!0,this._located=!1,this._tx+=s.mid.x-this._touch.mid.x,this._ty+=s.mid.y-this._touch.mid.y,this._touch.dist>0&&this._zoomAt(s.dist/this._touch.dist,s.mid.x,s.mid.y),this._userMoved=!0),this._touch=s}},this.hintTouch="Use two fingers to move the map",this.hintWheel="Ctrl + scroll to zoom the map",this.renderFailedLabel="Unable to draw the map",this.obstacleLabel="Obstacle",this.deleteLabel="Delete"}connectedCallback(){super.connectedCallback(),this._robot.resume(),this._resize=new ResizeObserver(()=>this._refit(!this._userMoved)),this._resize.observe(this),this._renderGaveUp=void 0,this.requestUpdate()}disconnectedCallback(){super.disconnectedCallback(),this._resize?.disconnect(),this._robot.stop(),window.clearTimeout(this._hintTimer),window.clearTimeout(this._holdTimer),this._drag=void 0,window.clearTimeout(this._tiltTimer),this._tilting=!1,this._fade.stop(),this._pointers.clear(),this._touch=void 0,this._layers.release([this._canvas,this._selectionCanvas])}locate(){const t=this._robot.pose??this.model?.robot;if(!t||this._located)return this._located=!1,void this.resetView();const e=Math.max(this._scale,2.5*this._fit);this._scale=e;const[o,s]=this._project(this._matrix(),t.x,t.y),i=this._toFlat(this.clientWidth/2,(this.clientHeight+48)/2);this._tx+=i.x-o,this._ty+=i.y-s,this._userMoved=!0,this._located=!0}resetView(){this._userMoved=!1,this._refit(!0)}centerMm(){if(!this.model)return[0,0];const t=this._toFlat(this.clientWidth/2,this.clientHeight/2),[e,o]=this._unproject(t.x,t.y);return this.model.toMm(e,o)}get _stageSize(){const t=this.model?.bounds;return t?[t.w*this.model.scale,t.h*this.model.scale]:[1,1]}_computeFit(){const[t,e]=this._stageSize,o=Math.round((this.model?.rotation??0)/90)%2!=0,[s,i]=o?[e,t]:[t,e],r=this.clientWidth||1,a=Math.max(1,(this.clientHeight||1)-48-this.insetBottom);return{fit:.92*Math.min(r/s,a/i),vw:r,vh:a,top:48}}_keepView(t,e){const[o,s]=t.toMm(t.bounds.x,t.bounds.y),i=this._projectWith(t,this._matrixFor(t),o,s);this._scale*=t.scale/e.scale,this._fit=this._computeFit().fit;const r=this._projectWith(e,this._matrixFor(e),o,s);this._tx+=i[0]-r[0],this._ty+=i[1]-r[1]}_refit(t){if(!this.model)return;const{fit:e,vw:o,vh:s,top:i}=this._computeFit(),r={x:o/2,y:i+s/2};if(t)this._scale=e,this._tx=r.x,this._ty=r.y;else{const t=((t,e,o,s)=>({scale:t.scale*e,tx:s.x-(o.x-t.tx)*e,ty:s.y-(o.y-t.ty)*e}))({scale:this._scale,tx:this._tx,ty:this._ty},e/this._fit,this._viewCenter??r,r);this._scale=t.scale,this._tx=t.tx,this._ty=t.ty}this._fit=e,this._viewCenter=r}_matrix(){return this._matrixFor(this.model)}_matrixFor(t){const[e,o]=t?[t.bounds.w*t.scale,t.bounds.h*t.scale]:[1,1];return(new DOMMatrix).translate(this._tx,this._ty).scale(this._scale).rotate(_s(t?.rotation??0)).translate(-e/2,-o/2)}_project(t,e,o){return this._projectWith(this.model,t,e,o)}_projectWith(t,e,o,s){const[i,r]=t.toScreen(o,s),a=e.transformPoint(new DOMPoint((i-t.bounds.x)*t.scale,(r-t.bounds.y)*t.scale));return[a.x,a.y]}_unproject(t,e){const o=this.model,s=this._matrix().inverse().transformPoint(new DOMPoint(t,e));return[s.x/o.scale+o.bounds.x,s.y/o.scale+o.bounds.y]}_local(t){const e=this.getBoundingClientRect();return this._toFlat(t.clientX-e.left,t.clientY-e.top)}_tiltMatrix(){if(!this.tilted)return;const t=this.clientWidth/2,e=this.clientHeight/2,o=new DOMMatrix;return o.m34=-1/Math.max(600,1.6*this.clientHeight),(new DOMMatrix).translate(t,e-.07*this.clientHeight).multiply(o).rotate(42,0,0).scale(.86,.86).translate(-t,-e)}_toFlat(t,e){const o=this._tiltMatrix();if(!o)return{x:t,y:e};const[s,i,r,a,n,l,c,d,h]=[o.m11,o.m21,o.m41,o.m12,o.m22,o.m42,o.m14,o.m24,o.m44],p=(a*d-n*c)*t-(s*d-i*c)*e+(s*n-i*a);return{x:((n*h-l*d)*t-(i*h-r*d)*e+(i*l-r*n))/p,y:(-(a*h-l*c)*t+(s*h-r*c)*e-(s*l-r*a))/p}}_zoomAt(t,e,o){const s=((t,e,o,s,i,r)=>{const a=Math.min(r,Math.max(i,t.scale*e)),n=a/t.scale;return{scale:a,tx:o-(o-t.tx)*n,ty:s-(s-t.ty)*n}})({scale:this._scale,tx:this._tx,ty:this._ty},t,e,o,.6*this._fit,14*this._fit);this._scale=s.scale,this._tx=s.tx,this._ty=s.ty,this._userMoved=!0}_tapOnly(t){return this.locked||this.cooperative&&("touch"===t.pointerType||"pen"===t.pointerType)}_showHint(t){this._hint=t,window.clearTimeout(this._hintTimer),this._hintTimer=window.setTimeout(()=>this._hint=void 0,1600)}_onPointerDown(t){if("mouse"===t.pointerType&&0!==t.button)return;this._tapOnly(t)||t.currentTarget.setPointerCapture(t.pointerId);const e=this._local(t);if(this._pointers.set(t.pointerId,e),window.clearTimeout(this._holdTimer),this._holdPointer=void 0,1===this._pointers.size){this._tapStart={...e,t:Date.now()};const o=this.getBoundingClientRect(),s={x:t.clientX-o.left,y:t.clientY-o.top};this._holdTimer=window.setTimeout(()=>{this._tapStart&&(this._tapStart=void 0,this._held=Date.now(),this._holdPointer=t.pointerId,this._hold(e,s))},550)}else if(2===this._pointers.size){this._tapStart=void 0;const[t,e]=[...this._pointers.values()];this._pinchDist=Gs(t,e)}}_onPointerMove(t){const e=this._pointers.get(t.pointerId);if(!e)return;const o=this._local(t);if(this._tapStart&&Math.hypot(o.x-this._tapStart.x,o.y-this._tapStart.y)>8&&(this._tapStart=void 0,window.clearTimeout(this._holdTimer)),this._tapOnly(t))return this._pointers.set(t.pointerId,o),void(this._tapStart||!this.cooperative||this.locked||1!==this._pointers.size||this._showHint(this.hintTouch));if(s=this._holdPointer,i=t.pointerId,1!==this._pointers.size||s!==i){var s,i;if(this._gesture=!0,this._located=!1,1===this._pointers.size)this._tx+=o.x-e.x,this._ty+=o.y-e.y,this._userMoved=!0;else if(2===this._pointers.size){const[e,s]=[...this._pointers.values()],i=Ks(e,s);this._pointers.set(t.pointerId,o);const[r,a]=[...this._pointers.values()],n=Ks(r,a);this._tx+=n.x-i.x,this._ty+=n.y-i.y,this._userMoved=!0;const l=Gs(r,a);return this._pinchDist>0&&this._zoomAt(l/this._pinchDist,n.x,n.y),void(this._pinchDist=l)}this._pointers.set(t.pointerId,o)}else this._pointers.set(t.pointerId,o)}_hold(t,e){if(!this.model)return;const[o,s]=this._unproject(t.x,t.y),i={room:this.model.roomAt(o,s),mm:this.model.toMm(o,s),...e};Ys(this,"map-hold",i)}_onContextMenu(t){if(t.preventDefault(),window.clearTimeout(this._holdTimer),this._tapStart=void 0,Date.now()-this._held<1e3)return;this._held=Date.now();const e=this.getBoundingClientRect();this._hold(this._local(t),{x:t.clientX-e.left,y:t.clientY-e.top})}_onPointerUp(t){if(!this._pointers.has(t.pointerId))return;if(window.clearTimeout(this._holdTimer),this._pointers.delete(t.pointerId),this._holdPointer===t.pointerId&&(this._holdPointer=void 0),0===this._pointers.size&&(this._gesture=!1),2===this._pointers.size){const[t,e]=[...this._pointers.values()];this._pinchDist=Gs(t,e)}const e=this._tapStart;if(this._tapStart=void 0,"pointerup"!==t.type)return;if(!e||!this.model||Date.now()-e.t>600)return;const[o,s]=this._unproject(e.x,e.y),i={room:this.model.roomAt(o,s),mm:this.model.toMm(o,s)};Ys(this,"map-tap",i)}_mapTouches(t){const e=t.currentTarget;return[...t.touches].filter(t=>!e||e.contains(t.target))}_touchInfo(t){const e=this.getBoundingClientRect(),[o,s]=[t[0],t[1]].map(t=>({x:t.clientX,y:t.clientY})),i=Ks(o,s);return{mid:this._toFlat(i.x-e.left,i.y-e.top),dist:Gs(o,s)}}_mmAt(t){const e=this._local(t),[o,s]=this._unproject(e.x,e.y);return this.model.toMm(o,s)}_onShapeDown(t,e,o){"mouse"===t.pointerType&&0!==t.button||(t.stopPropagation(),t.currentTarget.setPointerCapture(t.pointerId),this._drag={pointerId:t.pointerId,mode:o,start:this._mmAt(t),startPx:{x:t.clientX,y:t.clientY},slop:"mouse"===t.pointerType?2:8,moved:!1,t:Date.now(),original:e,current:e})}_onShapeMove(t){const e=this._drag;if(!e||e.pointerId!==t.pointerId)return;if(t.stopPropagation(),!e.moved&&Math.hypot(t.clientX-e.startPx.x,t.clientY-e.startPx.y)<e.slop)return;const[o,s]=this._mmAt(t),i="move"===e.mode?((t,e,o)=>({...t,points:[t.points[0]+e,t.points[1]+o,t.points[2]+e,t.points[3]+o]}))(e.original,o-e.start[0],s-e.start[1]):((t,e,o,s)=>{const i=[...t.points];if("rect"===t.kind){const r=0===e?i[2]:i[0],a=0===e?i[3]:i[1],n=Math.abs(o-r)<Ns?r+Math.sign(o-r||1)*Ns:o,l=Math.abs(s-a)<Ns?a+Math.sign(s-a||1)*Ns:s;return{...t,points:0===e?[n,l,r,a]:[r,a,n,l]}}return 0===e?(i[0]=o,i[1]=s):(i[2]=o,i[3]=s),{...t,points:i}})(e.original,e.mode,o,s);this._drag={...e,moved:!0,current:i}}_onShapeUp(t){const e=this._drag;if(e&&e.pointerId===t.pointerId&&(t.stopPropagation(),this._drag=void 0,"pointercancel"!==t.type)){if(!e.moved){if(Date.now()-e.t>600)return;const t={shape:e.original,mm:e.start};return void Ys(this,"shape-tap",t)}Ys(this,"shape-change",e.current)}}_deleteShape(t,e){t.stopPropagation(),Ys(this,"shape-delete",e)}_renderShapes(){if(!this.shapes.length)return Y;const t=this._matrix(),e=this.shapes.map(t=>this._drag?.original.id===t.id?this._drag.current:t);return((t,e)=>B`<svg
    class="shapes"
    @pointermove=${e.onMove}
    @pointerup=${e.onUp}
    @pointercancel=${e.onUp}
  >
    ${t.map(t=>{const[o,s,i,r]=t.points,a=e.project(o,s),n=e.project(i,r),l=o=>s=>e.onDown(s,t,o),c=(t,e)=>K`
        <circle class="handle" cx=${t[0]} cy=${t[1]} r="11" @pointerdown=${l(e)} />`;if("point"===t.kind)return K`<g class="target" transform="translate(${a[0]} ${a[1]})" @pointerdown=${l("move")}>
          <circle class="target-halo" r="22" /><circle class="target-dot" r="9" />
        </g>`;let d,h;if("rect"===t.kind){const c=e.project(i,s),p=e.project(o,r);d="background"===t.style?K`<polygon class="frame ${t.style}" points="${a} ${c} ${n} ${p}" />`:K`<polygon class="body ${t.style}" points="${a} ${c} ${n} ${p}" @pointerdown=${l("move")} />`,h=c}else d=K`<line class="body ${t.style}" x1=${a[0]} y1=${a[1]} x2=${n[0]} y2=${n[1]} @pointerdown=${l("move")} />`,h=[(a[0]+n[0])/2,(a[1]+n[1])/2-22];if("background"===t.style){const t=[(a[0]+n[0])/2,(a[1]+n[1])/2];return K`<g>${d}${c(a,0)}${c(n,1)}
          <g class="move-handle" transform="translate(${t[0]} ${t[1]})" @pointerdown=${l("move")}>
            <circle r="16" /><path d="M0 -10 L0 10 M-10 0 L10 0 M-3 -7 L0 -10 L3 -7 M-3 7 L0 10 L3 7 M-7 -3 L-10 0 L-7 3 M7 -3 L10 0 L7 3" />
          </g>
        </g>`}const p=t.label&&t.meta?.show?K`<text class="shape-label" x=${(a[0]+n[0])/2} y=${(a[1]+n[1])/2}>${t.label}</text>`:Y;return K`<g>
        ${d}${p}${c(a,0)}${c(n,1)}
        <g class="delete" transform="translate(${h[0]} ${h[1]})" role="button" tabindex="0" aria-label=${e.deleteLabel}
          @pointerdown=${t=>t.stopPropagation()} @click=${o=>e.onDelete(o,t)}
          @keydown=${o=>{["Enter"," ","Delete","Backspace"].includes(o.key)&&(o.preventDefault(),e.onDelete(o,t))}}>
          <circle r="11" /><path d="M-4 -4 L4 4 M4 -4 L-4 4" />
        </g>
      </g>`})}
  </svg>`)(e,{project:(e,o)=>this._project(t,e,o),onDown:(t,e,o)=>this._onShapeDown(t,e,o),onMove:t=>this._onShapeMove(t),onUp:t=>this._onShapeUp(t),onDelete:(t,e)=>this._deleteShape(t,e),deleteLabel:this.deleteLabel})}_onWheel(t){if(this.locked)return;if(this.cooperative&&!t.ctrlKey)return void this._showHint(this.hintWheel);t.preventDefault(),this._located=!1;const e=this._local(t);this._zoomAt(Math.exp(.0015*-t.deltaY),e.x,e.y)}willUpdate(t){t.has("model")&&(this._renderGaveUp=void 0),t.has("native")&&this._nativeLoader.request(this.native),t.has("tilted")&&void 0!==t.get("tilted")&&this.isConnected&&(this._tilting=!0,window.clearTimeout(this._tiltTimer),this._tiltTimer=window.setTimeout(()=>this._tilting=!1,350)),t.has("insetBottom")&&void 0!==t.get("insetBottom")&&!this._userMoved&&this._refit(!0);const e=t.get("model"),o=!!e&&e.floorId!==this.model?.floorId||t.has("preview");if(this._fade.track(this._nativeActive,o||!this.isConnected),t.has("model")&&this.model){const e=t.get("model"),o=this.model,s=!!e&&e.floorId===o.floorId&&e.rotation===o.rotation,i=e?.bounds,r=!!e&&(i.x!==o.bounds.x||i.y!==o.bounds.y||i.w!==o.bounds.w||i.h!==o.bounds.h||e.left!==o.left||e.top!==o.top||e.height!==o.height||e.scale!==o.scale);s?r&&(this._userMoved?this._keepView(e,o):this._refit(!0)):(this._userMoved=!1,this._located=!1,this._refit(!0));const a=s&&!this.preview&&!t.has("preview");this._robot.update(o,a?e:void 0)}else t.has("preview")&&this.model&&this._robot.update(this.model,void 0)}_applyRobot(){const t=this._robot.pose,e=this.model;if(!t||!e)return;const o=this.renderRoot.querySelector(".robot");o&&(o.style.transform=this._robotTransform(t));const s=this.renderRoot.querySelector(".tail");if(s){const o=Us(e),i=[s.dataset.start,...this._robot.passed.map(([t,e])=>o(t,e)),o(t.x,t.y)];s.setAttribute("points",i.filter(Boolean).join(" "))}}_robotTransform(t){const e=this.model,[o,s]=this._project(this._matrix(),t.x,t.y);return`translate(${o}px, ${s}px) rotate(${e.screenAngle(t.angle)+_s(e.rotation)}deg)`}get _nativeActive(){const t=this.native&&this.model?this._nativeLoader.shown:void 0,e=t&&((t,e)=>{const o=Zo(e);if(!o)return null;const s=((t,e)=>{const[o,s,i,r,a,n]=t,[l,c,d,h,p,u]=e;return[o*l+i*c,s*l+r*c,o*d+i*h,s*d+r*h,o*p+i*u+a,s*p+r*u+n]})((t=>{const e=t.scale/t.grid;return[e,0,0,-e,(-t.left/t.grid-t.bounds.x)*t.scale,(t.height+t.top/t.grid-t.bounds.y)*t.scale]})(t),o);return s.every(Number.isFinite)?`matrix(${s.map(t=>+t.toFixed(6)).join(",")})`:null})(this.model,t.toImage);return t&&e?{src:t.src,transform:e,hideRobot:!!t.hideRobot,hidePath:!!t.hidePath}:void 0}updated(){this.isConnected&&this.model&&this.palette&&this._canvas&&this._layers.draw({canvas:this._canvas,selectionCanvas:this._selectionCanvas,model:this.model,palette:this.palette,relief:this.tilted?220/this.model.grid:0,tilted:this.tilted,selected:this.selected,gaveUp:this._renderGaveUp,fadeMs:300})}_overlay(){const t=this.model,e=this.palette,{bounds:o}=t,s=Us(t),i=this._nativeActive;return K`
      <svg class="overlay" viewBox="0 0 ${o.w} ${o.h}" preserveAspectRatio="none">
        ${this.background?((t,e)=>{const o=((t,e)=>{const[o,s]=t.toScreen(e.x,e.y),i=e.width*e.scale/t.grid,r=e.height*e.scale/t.grid,a=o-t.bounds.x,n=s-t.bounds.y;return{x:a-i/2,y:n-r/2,w:i,h:r,cx:a,cy:n,rotate:-e.angle}})(t,e);return K`<image class="background" href=${(t=>`/api/image/serve/${t.image_id}/original`)(e)} x=${o.x} y=${o.y} width=${o.w} height=${o.h}
      preserveAspectRatio="none" opacity=${e.opacity} transform="rotate(${o.rotate} ${o.cx} ${o.cy})" />`})(t,this.background):Y}
        ${i?.hidePath?Y:this._renderPath(s,e.path)}
        ${i?Y:Fo([t,this.hideRestrictions],()=>((t,e,o)=>K`
        ${(t.carpets??[]).map((o,s)=>{if(t.carpetHidden[s])return Y;if(!t.carpetEllipses[s])return K`<polygon points=${Ws(t,o)} class="carpet" />`;const i=o.map(([t,o])=>e(t,o).split(",").map(Number)),r=i.map(t=>t[0]),a=i.map(t=>t[1]),[n,l,c,d]=[Math.min(...r),Math.max(...r),Math.min(...a),Math.max(...a)];return K`<ellipse cx=${(n+l)/2} cy=${(c+d)/2} rx=${(l-n)/2} ry=${(d-c)/2} class="carpet" />`})}
        ${t.ramps.map(e=>K`<polygon points=${Ws(t,e)} class="ramp" />`)}
        ${t.furnitures.map(o=>qs(t,e,o))}
        ${o?Y:t.noGo.map(e=>K`<polygon points=${Ws(t,e)} class="no-go" />`)}
        ${o?Y:t.noMop.map((e,o)=>t.noMopHidden[o]?Y:K`<polygon points=${Ws(t,e)} class="no-mop" />`)}
        ${t.activeAreas.map(e=>K`<polygon points=${Ws(t,e)} class="active" />`)}
        ${[...o?[]:(t.virtualThresholds??[]).map(t=>[t,"threshold"]),...t.passableThresholds.map(t=>[t,"threshold passable"]),...t.impassableThresholds.map(t=>[t,"threshold impassable"])].map(([[t,o,s,i],r])=>{const[a,n]=[e(t,o).split(","),e(s,i).split(",")];return K`<line x1=${a[0]} y1=${a[1]} x2=${n[0]} y2=${n[1]} class=${r} />`})}
        ${(o?[]:t.walls).map(([t,o,s,i])=>{const[r,a]=[e(t,o).split(","),e(s,i).split(",")];return K`<line x1=${r[0]} y1=${r[1]} x2=${a[0]} y2=${a[1]} class="wall" />`})}`)(t,s,this.hideRestrictions))}
        ${this.hideRestrictions?Y:Fo([t,this.cleaningZones],()=>this.cleaningZones.map(e=>qs(t,s,e,"cleaning-zone")))}
      </svg>`}_renderPath(t,e){const o=this.palette,s=this.model,{pose:i,pathShown:r}=this._robot,a=Fo([s,r,e,o.cleaned,o.cleanedOpacity],()=>Bs(s,o,t,e,r)),n=this._robot.animating&&i?Zs(s,t,e,i,r,this._robot.passed):Y;return K`${a}${n}`}_labels(){const t=this.model,e=this._matrix();return function(t){const{model:e,project:o,tilt:s}=t,i=t.zones.filter(t=>t.show_name).map(t=>{const[e,i]=ai(s,...o(t.x,t.y));return B`<div class="label zone-name" style="transform:translate(${e}px, ${i}px) translate(-50%, -50%)">${t.name}</div>`}),r=e.rooms.filter(t=>!t.hidden).map(e=>{const[i,r]=o(e.x,e.y),[a,n]=ai(s,i,r+t.iconBelow),l=t.selected.has(e.id),c=t.orderOverride?t.orderOverride.get(e.id)??0:t.showOrder?e.order:0,d=c>0?B`<span class="order">${c}</span>`:Y,h=t.roomStates?.size?t.roomStates.get(e.id)??"out":"",p="done"===h?B`<span class="done-mark">✓</span>`:"current"===h?B`<span class="pulse"></span>`:Y;return B`<div class="label ${l?"selected":""} ${h}" style="transform:translate(${a}px, ${n}px) translate(-50%, -50%)">${p}${d}${e.name}</div>`});return[...r,...i]}({model:t,project:(t,o)=>this._project(e,t,o),tilt:this._tiltMatrix(),iconBelow:this._nativeActive?Bo(t)*t.scale*this._scale+14:0,selected:this.selected,orderOverride:this.orderOverride,showOrder:this.showOrder,roomStates:this.roomStates,zones:this.hideRestrictions?Co:this.cleaningZones})}_markers(){const t=this.model,e=this._matrix(),o=this._nativeActive;return function(t){const{model:e,project:o,native:s}=t,i=(t,e)=>{const[s,i]=o(t,e);return`transform:translate(${s}px, ${i}px)`},r=e.charger&&!s?B`<div class="marker charger" style=${i(e.charger.x,e.charger.y)}>${ri}</div>`:Y,a=e.wifi&&e.router&&!s?B`<div class="marker charger" style=${i(e.router.x,e.router.y)}>${ii}</div>`:Y,n=e.activePoints.map(([t,e])=>B`<div class="marker target" style=${i(t,e)}><span></span></div>`),l=t.pose,c=l&&!t.hideRobot?B`<div class="marker robot" style="transform:${t.robotTransform(l)}">${si}</div>`:Y,d=e.obstacles.map(e=>B`<button
      class="obstacle ${e.hasPicture?"photo":""}"
      aria-label=${t.obstacleLabel(e)}
      style="${i(e.x,e.y)} translate(-50%, -50%)"
      @pointerdown=${t=>t.stopPropagation()}
      @click=${()=>t.onObstacle(e)}
    ></button>`);return B`${d}${a}${r}${n}${c}`}({model:t,project:(t,o)=>this._project(e,t,o),native:!!o,hideRobot:!!o?.hideRobot,pose:this._robot.pose??t.robot??void 0,robotTransform:t=>this._robotTransform(t),obstacleLabel:t=>this.obstacleName?.(t.type)??this.obstacleLabel,onObstacle:t=>Ys(this,"obstacle-tap",t)})}render(){if(!this.model||!this.palette)return Y;const[t,e]=this._stageSize,o=Cs(this.model,this.tilted?220/this.model.grid:0),s=this._nativeActive,i=s??this._fade.leaving,r=o?`inset:-${o}px;width:calc(100% + ${2*o}px);height:calc(100% + ${2*o}px)`:"";return B`
      <div
        class="viewport ${this._gesture?"gesture":""}"
        @pointerdown=${this._onPointerDown}
        @pointermove=${this._onPointerMove}
        @pointerup=${this._onPointerUp}
        @pointercancel=${this._onPointerUp}
        @lostpointercapture=${this._onPointerUp}
        @wheel=${this._onWheel}
        @touchstart=${this._touchHandler}
        @touchmove=${this._touchHandler}
        @touchend=${this._touchHandler}
        @touchcancel=${this._touchHandler}
        @contextmenu=${this._onContextMenu}
      >
        <div class="world" style="transform:${this._tiltMatrix()?.toString()??"none"}">
          <div class="stage" style="width:${t}px;height:${e}px;transform:${this._matrix().toString()}">
            ${i?B`<img class="native" src=${i.src} alt="" draggable="false" style="transform:${i.transform}" />`:Y}
            <canvas class="base ${s?"under-native":""}" style=${r}></canvas>
            <canvas class="selection ${s?"over-native":""}" style=${r}></canvas>
            ${this._overlay()}
          </div>
          <div class="markers">${this._markers()}</div>
          ${this._renderShapes()}
        </div>
        <div class="markers labels ${this._tilting?"tilting":""}">${this._labels()}</div>
        <div class="hint-live" aria-live="polite">${this._hint?B`<div class="hint">${this._hint}</div>`:Y}</div>
        ${this._renderGaveUp!==this.model||s?Y:B`<div class="hint" role="status">${this.renderFailedLabel}</div>`}
      </div>
    `}};ni.styles=js,s([bt({attribute:!1})],ni.prototype,"model",void 0),s([bt({attribute:!1})],ni.prototype,"palette",void 0),s([bt({attribute:!1})],ni.prototype,"selected",void 0),s([bt({attribute:!1})],ni.prototype,"shapes",void 0),s([bt({type:Boolean})],ni.prototype,"hideRestrictions",void 0),s([bt({type:Boolean})],ni.prototype,"showOrder",void 0),s([bt({attribute:!1})],ni.prototype,"orderOverride",void 0),s([bt({type:Boolean,reflect:!0})],ni.prototype,"cooperative",void 0),s([bt({type:Boolean,reflect:!0})],ni.prototype,"locked",void 0),s([bt({attribute:!1})],ni.prototype,"roomStates",void 0),s([bt({type:Boolean,reflect:!0})],ni.prototype,"tilted",void 0),s([bt({type:Number})],ni.prototype,"insetBottom",void 0),s([bt({type:Boolean})],ni.prototype,"preview",void 0),s([bt({attribute:!1})],ni.prototype,"native",void 0),s([bt({attribute:!1})],ni.prototype,"background",void 0),s([bt({attribute:!1})],ni.prototype,"cleaningZones",void 0),s([ft()],ni.prototype,"_hint",void 0),s([ft()],ni.prototype,"_tilting",void 0),s([ft()],ni.prototype,"_scale",void 0),s([ft()],ni.prototype,"_tx",void 0),s([ft()],ni.prototype,"_ty",void 0),s([ft()],ni.prototype,"_gesture",void 0),s([ft()],ni.prototype,"_drag",void 0),s([vt("canvas.base")],ni.prototype,"_canvas",void 0),s([vt("canvas.selection")],ni.prototype,"_selectionCanvas",void 0),s([ft()],ni.prototype,"_renderGaveUp",void 0),s([bt({attribute:!1})],ni.prototype,"hintTouch",void 0),s([bt({attribute:!1})],ni.prototype,"hintWheel",void 0),s([bt({attribute:!1})],ni.prototype,"renderFailedLabel",void 0),s([bt({attribute:!1})],ni.prototype,"obstacleLabel",void 0),s([bt({attribute:!1})],ni.prototype,"obstacleName",void 0),s([bt({attribute:!1})],ni.prototype,"deleteLabel",void 0),ni=s([mt("dc-map-view")],ni);class li{constructor(t){this._onChange=t}model(t){if(t)return this._entry?.source===t?this._entry.model:t}shrink(t){this._entry={source:t,model:(this.model(t)??t).rebuilt()},this._onChange()}forget(t){this._entry&&this._entry.source!==t&&(this._entry=void 0)}}const ci=t=>t*Math.PI/180,di=t=>{const e=ci(t.angle),o=Math.abs(t.width/2*Math.cos(e))+Math.abs(t.height/2*Math.sin(e)),s=Math.abs(t.width/2*Math.sin(e))+Math.abs(t.height/2*Math.cos(e));return[t.x-o,t.y-s,t.x+o,t.y+s]},hi=t=>{const e=t.map(t=>t[0]),o=t.map(t=>t[1]);return[Math.min(...e),Math.min(...o),Math.max(...e),Math.max(...o)]},pi=([t,e,o,s])=>(o-t)*(s-e),ui=new WeakMap,mi=(t,e,o)=>{const s=(t=>{let e=ui.get(t);if(e)return e;e=new Set;const o=t.layers.get(is)??[];for(let s=0;s+2<o.length;s+=3)for(let i=0;i<o[s+2];i++)e.add(o[s+1]*t.width+o[s]+i);return ui.set(t,e),e})(t);if(!s.size)return null;const i=t.width,r=Math.floor((e-t.left)/t.grid),a=Math.floor((o-t.top)/t.grid);let n=-1;for(let e=0;e<=1&&n<0;e++)for(const[o,l]of e?[[-1,-1],[0,-1],[1,-1],[-1,0],[1,0],[-1,1],[0,1],[1,1]]:[[0,0]]){const e=r+o,c=a+l;if(e>=0&&e<i&&c>=0&&c<t.height&&s.has(c*i+e)){n=c*i+e;break}}if(n<0)return null;let[l,c,d,h]=[1/0,1/0,-1/0,-1/0];const p=new Set([n]),u=[n];for(;u.length;){const e=u.pop(),o=e%i,r=(e-o)/i;l=Math.min(l,o),d=Math.max(d,o),c=Math.min(c,r),h=Math.max(h,r);for(let e=-1;e<=1;e++)for(let a=-1;a<=1;a++){const n=o+a,l=r+e,c=l*i+n;n<0||n>=i||l<0||l>=t.height||p.has(c)||!s.has(c)||(p.add(c),u.push(c))}}const m=t.grid;return[t.left+l*m,t.top+c*m,t.left+(d+1)*m,t.top+(h+1)*m]},_i=([t,e,o,s])=>{const i=(t,e)=>{if(e-t>=Ns)return[Math.round(t),Math.round(e)];const o=(t+e)/2;return[Math.round(o-200),Math.round(o+200)]},[r,a]=i(t,o),[n,l]=i(e,s);return[r,n,a,l]},gi=(t,e,o,s)=>{const i=[...t.furnitures,...e].filter(t=>((t,e,o)=>{const s=ci(t.angle),i=e-t.x,r=o-t.y,a=i*Math.cos(s)+r*Math.sin(s),n=-i*Math.sin(s)+r*Math.cos(s);return Math.abs(a)<=t.width/2&&Math.abs(n)<=t.height/2})(t,o,s)).map(di),r=[...(t.carpets??[]).filter((e,o)=>!t.carpetHidden[o]),...t.detectedCarpets].filter(t=>((t,e,o)=>{let s=!1;for(let i=0,r=t.length-1;i<t.length;r=i++){const[a,n]=t[i],[l,c]=t[r];n>o!=c>o&&e<(l-a)*(o-n)/(c-n)+a&&(s=!s)}return s})(t,o,s)).map(hi),a=i.length?i:r;if(a.length)return _i(a.reduce((t,e)=>pi(e)<pi(t)?e:t));const n=mi(t,o,s);return n?_i(n):null},bi=(t,e)=>t.some(t=>t.points.every((t,o)=>Math.round(t)===e[o])),fi=[{type:1,label:"fur_single_bed",w:900,h:2e3},{type:2,label:"fur_double_bed",w:1600,h:2e3},{type:3,label:"fur_armchair",w:800,h:800},{type:4,label:"fur_sofa2",w:1500,h:900},{type:5,label:"fur_sofa3",w:2100,h:900},{type:6,label:"fur_dining_table",w:1600,h:900},{type:8,label:"fur_coffee_table",w:1100,h:600},{type:9,label:"fur_toilet",w:400,h:700},{type:11,label:"fur_pet_bed",w:700,h:600},{type:12,label:"fur_food_bowl",w:300,h:300},{type:14,label:"fur_fridge",w:700,h:700},{type:15,label:"fur_washing_machine",w:600,h:600},{type:18,label:"fur_tv_cabinet",w:1800,h:450},{type:21,label:"fur_wardrobe",w:1500,h:600},{type:26,label:"fur_table",w:1200,h:700}],vi=t=>[...t?.rooms??[]].filter(t=>!t.hidden).sort((t,e)=>t.order-e.order||t.id-e.id).map(t=>t.id);class yi extends pt{t(t,e){return zt(this.hass,t,e)}_failure(t){return{text:this.t("error_prefix",{error:ge(t,this.hass)}),error:!0}}}s([bt({attribute:!1})],yi.prototype,"hass",void 0);const wi=new Set,xi={shapes:[],selected:wi,hideRestrictions:!1};class $i extends yi{constructor(){super(...arguments),this.localFloor=ko,this._busy=!1}async _act(t,e){this._busy=!0,this._message=void 0;try{return await t(),e&&(this._message={text:e}),!0}catch(t){return this._message=this._failure(t),!1}finally{this._busy=!1}}get vacuum(){return Ut(this.hass,this.device)}entity(t,e){const o=this.device&&Ot(this.device,t,e);return o?this.hass?.states[o]:void 0}format(t,e){return this.hass?.formatEntityState?.(t,e)??e??t.state}isDirty(){return!1}mapState(){return xi}onMapTap(t){}onShapeChange(t){}onShapeDelete(t){}onShapeTap(t,e){}onOverrideClose(){}stableMapState(){const t=this.mapState(),e=this._lastState;return e&&((t,e)=>t===e||t.length===e.length&&t.every((t,o)=>t===e[o]))(e.shapes,t.shapes)&&e.selected===t.selected&&e.hideRestrictions===t.hideRestrictions&&e.override===t.override&&e.order===t.order&&e.background===t.background?e:(this._lastState=t,t)}updated(){const t=this._lastState;this.stableMapState()!==t&&Ys(this,"map-state-changed")}}s([bt({attribute:!1})],$i.prototype,"device",void 0),s([bt({attribute:!1})],$i.prototype,"model",void 0),s([bt({attribute:!1})],$i.prototype,"mapView",void 0),s([bt({attribute:!1})],$i.prototype,"localFloor",void 0),s([ft()],$i.prototype,"_busy",void 0),s([ft()],$i.prototype,"_message",void 0);const ki=c`
  :host {
    display: flex;
    flex-direction: column;
    gap: 12px;
  }
  .hint {
    font-size: 13px;
    color: var(--secondary-text-color);
  }
  .center {
    text-align: center;
  }
  .segmented {
    display: flex;
    gap: 2px;
    padding: 2px;
    border-radius: 10px;
    background: rgba(127, 127, 127, 0.07);
    background: color-mix(in srgb, var(--primary-text-color) 7%, transparent);
    flex-wrap: wrap;
  }
  .segmented button {
    flex: 1 0 auto;
    padding: 8px 10px;
    border: none;
    border-radius: 8px;
    background: transparent;
    color: var(--primary-text-color);
    font: inherit;
    font-size: 14px;
    white-space: nowrap;
    cursor: pointer;
  }
  .segmented button.on {
    background: rgba(3, 169, 244, 0.24);
    background: color-mix(in srgb, var(--primary-color) 24%, var(--card-background-color, #fff));
    box-shadow: 0 1px 3px rgba(0, 0, 0, 0.15);
    font-weight: 500;
  }
  .row {
    display: flex;
    flex-direction: column;
    gap: 6px;
  }
  .row-label {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    font-size: 13px;
    color: var(--secondary-text-color);
  }
  .actions {
    display: flex;
    gap: 8px;
    flex-wrap: wrap;
  }
  /* Raccourci et ses boutons renommer / supprimer. */
  .shortcut {
    display: inline-flex;
    align-items: center;
    gap: 2px;
  }
  .search {
    width: 100%;
    box-sizing: border-box;
    padding: 8px 12px;
    border: 1px solid var(--divider-color);
    border-radius: 18px;
    background: transparent;
    color: var(--primary-text-color);
    font: inherit;
  }
  .btn {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    gap: 6px;
    min-height: 40px;
    padding: 0 16px;
    border-radius: 20px;
    border: none;
    font: inherit;
    font-size: 14px;
    font-weight: 500;
    cursor: pointer;
    background: rgba(127, 127, 127, 0.09);
    background: color-mix(in srgb, var(--primary-text-color) 9%, transparent);
    color: var(--primary-text-color);
  }
  .btn.primary {
    background: var(--primary-color);
    color: var(--text-primary-color, #fff);
  }
  .btn.danger {
    background: rgba(219, 68, 55, 0.18);
    background: color-mix(in srgb, var(--error-color, #db4437) 18%, transparent);
    color: var(--error-color, #db4437);
  }
  .btn.outline {
    background: transparent;
    border: 1px solid var(--primary-color);
    color: var(--primary-color);
  }
  .btn.big {
    flex: 1;
    min-height: 44px;
    border-radius: 22px;
    font-size: 15px;
  }
  .btn.icon-only {
    width: 44px;
    min-height: 44px;
    padding: 0;
    border-radius: 22px;
  }
  .btn[disabled] {
    opacity: 0.45;
    cursor: default;
  }
  .message {
    padding: 8px 12px;
    border-radius: 8px;
    font-size: 13px;
    background: rgba(3, 169, 244, 0.14);
    background: color-mix(in srgb, var(--primary-color) 14%, transparent);
  }
  .message.error {
    background: rgba(219, 68, 55, 0.16);
    background: color-mix(in srgb, var(--error-color, #db4437) 16%, transparent);
    color: var(--error-color, #db4437);
  }
  .list {
    display: flex;
    flex-direction: column;
    gap: 8px;
  }
  .item {
    display: flex;
    align-items: center;
    gap: 10px;
    padding: 10px 12px;
    border-radius: 12px;
    background: rgba(127, 127, 127, 0.05);
    background: color-mix(in srgb, var(--primary-text-color) 5%, transparent);
  }
  .item .grow {
    flex: 1;
    min-width: 0;
  }
  .item .title {
    font-weight: 500;
  }
  .item .sub {
    font-size: 13px;
    color: var(--secondary-text-color);
  }
  .icon-button {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    width: 36px;
    height: 36px;
    border-radius: 18px;
    border: none;
    background: transparent;
    color: var(--secondary-text-color);
    cursor: pointer;
  }
  .icon-button:hover {
    background: rgba(127, 127, 127, 0.08);
    background: color-mix(in srgb, var(--primary-text-color) 8%, transparent);
  }
  input[type="text"],
  input[type="time"],
  input[type="number"],
  select {
    font: inherit;
    font-size: 15px;
    padding: 8px 10px;
    border-radius: 8px;
    border: 1px solid var(--divider-color);
    background: var(--card-background-color, #fff);
    color: var(--primary-text-color);
    color-scheme: light dark;
  }
  .switch {
    position: relative;
    width: 40px;
    height: 22px;
    flex-shrink: 0;
    border-radius: 11px;
    border: none;
    padding: 0;
    cursor: pointer;
    background: rgba(127, 127, 127, 0.25);
    background: color-mix(in srgb, var(--primary-text-color) 25%, transparent);
    transition: background 0.2s;
  }
  .switch::after {
    content: "";
    position: absolute;
    top: 3px;
    left: 3px;
    width: 16px;
    height: 16px;
    border-radius: 50%;
    background: #fff;
    transition: transform 0.2s;
  }
  .switch.on {
    background: var(--primary-color);
  }
  .switch.on::after {
    transform: translateX(18px);
  }
  .check {
    display: flex;
    align-items: center;
    gap: 10px;
    font-size: 14px;
    cursor: pointer;
  }
  .group {
    margin-top: 4px;
    font-weight: 500;
    text-transform: uppercase;
    letter-spacing: 0.04em;
    font-size: 12px;
  }
  input[type="range"] {
    width: 100%;
    accent-color: var(--primary-color);
  }
  .bar {
    height: 6px;
    border-radius: 3px;
    background: rgba(127, 127, 127, 0.12);
    background: color-mix(in srgb, var(--primary-text-color) 12%, transparent);
    overflow: hidden;
    margin-top: 6px;
  }
  .bar > div {
    height: 100%;
    border-radius: 3px;
  }
  .stats {
    display: grid;
    grid-template-columns: repeat(2, 1fr);
    gap: 8px;
  }
  .stat {
    padding: 10px 12px;
    border-radius: 12px;
    background: rgba(127, 127, 127, 0.05);
    background: color-mix(in srgb, var(--primary-text-color) 5%, transparent);
  }
  .stat .value {
    font-size: 20px;
    font-weight: 500;
  }
  .badge {
    font-size: 12px;
    padding: 2px 8px;
    border-radius: 10px;
    white-space: nowrap;
    background: rgba(67, 160, 71, 0.18);
    background: color-mix(in srgb, var(--success-color, #43a047) 18%, transparent);
    color: var(--success-color, #43a047);
  }
  .badge.warn {
    background: rgba(255, 166, 0, 0.18);
    background: color-mix(in srgb, var(--warning-color, #ffa600) 18%, transparent);
    color: var(--warning-color, #ffa600);
  }
  .item.clickable {
    cursor: pointer;
  }
  .item.active {
    outline: 2px solid var(--primary-color);
  }
  /* Blocs : simples groupes dans la carte Lovelace, cartes HA dans la console. */
  .block {
    display: flex;
    flex-direction: column;
    gap: 12px;
    min-width: 0;
  }
  .block-title {
    display: flex;
    align-items: center;
    gap: 8px;
    margin: 0;
    font-size: 12px;
    font-weight: 500;
    text-transform: uppercase;
    letter-spacing: 0.04em;
    color: var(--secondary-text-color);
  }
  :host([console]) .block {
    padding: 16px;
    border-radius: var(--ha-card-border-radius, 12px);
    background: var(--ha-card-background, var(--card-background-color, #fff));
    border: var(--ha-card-border-width, 1px) solid var(--ha-card-border-color, var(--divider-color, #e0e0e0));
    box-shadow: var(--ha-card-box-shadow, none);
  }
  /* Section repliable : tout le titre est le bouton. */
  .fold {
    display: flex;
    align-items: center;
    gap: 8px;
    width: 100%;
    min-height: 32px;
    padding: 0;
    border: none;
    background: none;
    color: inherit;
    font: inherit;
    letter-spacing: inherit;
    text-transform: inherit;
    text-align: start;
    cursor: pointer;
  }
  .fold:focus-visible {
    outline: 2px solid var(--primary-color);
    outline-offset: 4px;
    border-radius: 4px;
  }
  .fold .grow {
    flex: 1;
    min-width: 0;
  }
  .fold .chevron {
    display: inline-flex;
    transition: transform 0.2s;
  }
  .fold .chevron.open {
    transform: rotate(180deg);
  }
  @media (prefers-reduced-motion: reduce) {
    .fold .chevron {
      transition: none;
    }
  }
  .fold-desc {
    margin-top: -6px;
  }
  /* Déroulé : la hauteur passe de 0 à celle du contenu, avec un fondu. Le corps ne compte pas
     dans l'espacement du bloc quand il est replié (marge négative compensée à l'intérieur). */
  .fold-body {
    display: grid;
    grid-template-rows: 0fr;
    opacity: 0;
    margin-top: -12px;
    transition:
      grid-template-rows 0.25s ease,
      opacity 0.2s ease,
      margin-top 0.25s ease;
  }
  .fold-body.open {
    grid-template-rows: 1fr;
    opacity: 1;
    margin-top: 0;
  }
  .fold-inner {
    min-height: 0;
    overflow: hidden;
    display: flex;
    flex-direction: column;
    gap: 12px;
    /* Place pour les contours de focus, que le masquage couperait (sans hauteur une fois replié). */
    padding: 4px;
    margin: -4px;
  }
  @media (prefers-reduced-motion: reduce) {
    .fold-body {
      transition: none;
    }
  }
  /* Carte Lovelace : une section repliable est un encadré teinté, chevron en pastille, pour qu'on
     voie qu'elle s'ouvre (la page dédiée présente déjà chaque bloc en carte). L'en-tête doit être
     un enfant direct du bloc (vérifié par les tests) ; sans :has, pas d'encadré, la pastille reste. */
  :host(:not([console])) .block:has(> .fold-title) {
    padding: 12px;
    border-radius: 12px;
    background: rgba(127, 127, 127, 0.05);
    background: color-mix(in srgb, var(--primary-text-color) 5%, transparent);
  }
  :host(:not([console])) .fold .chevron {
    align-items: center;
    justify-content: center;
    flex: none;
    width: 28px;
    height: 28px;
    border-radius: 50%;
    background: rgba(127, 127, 127, 0.1);
    background: color-mix(in srgb, var(--primary-text-color) 8%, transparent);
  }
  :host(:not([console])) .fold:hover .chevron {
    background: rgba(127, 127, 127, 0.16);
    background: color-mix(in srgb, var(--primary-text-color) 14%, transparent);
  }
  :host([console]) .block-title {
    font-size: 16px;
    text-transform: none;
    letter-spacing: normal;
    color: var(--primary-text-color);
  }
  /* Console : lignes de réglages séparées par un trait, sans fond (pages Paramètres de HA). */
  :host([console]) .list {
    gap: 0;
  }
  :host([console]) .list > .item {
    background: transparent;
    border-radius: 0;
    padding: 12px 0;
    border-bottom: 1px solid var(--divider-color);
  }
  :host([console]) .list > .item:last-child {
    border-bottom: none;
  }
  :host([console]) .list > .row {
    padding: 12px 0;
    border-bottom: 1px solid var(--divider-color);
  }
  :host([console]) .list > .row:last-child {
    border-bottom: none;
  }
  .block[hidden] {
    display: none !important;
  }
  /* Pages sans carte du logement (Réglages, Entretien) : grille de blocs. */
  :host([wide]) {
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(360px, 1fr));
    align-items: start;
  }
`,Ci=(t,e,o,s)=>{const i=t.filter(t=>!t.hidden);return i.length?B`<div class="actions" role="group" aria-label=${o}>
    ${i.map(t=>{const o=e.has(t.id);return B`<button class="btn ${o?"primary":"outline"}" aria-pressed=${o?"true":"false"} @click=${()=>s({room:t.id,mm:[t.x,t.y]})}>
        ${t.name}
      </button>`})}
  </div>`:""},Ai=(t,e,o,s,i)=>B`
  <div class="row">
    <span class="row-label">${t} ${e}</span>
    ${Mi(o,s,i,e)}
  </div>
`,Mi=(t,e,o,s)=>B`<div class="segmented" role="group" aria-label=${s??Y}>
    ${t.map(t=>B`<button class=${t.value===e?"on":""} aria-pressed=${t.value===e?"true":"false"} @click=${()=>o(t.value)}>
          ${t.label}
        </button>`)}
  </div>`,Si=(t,e,o,s)=>Ai(t,e,[1,2,3].map(t=>({value:t,label:`${t}×`})),o,s),zi=(t,e,o,s,i,r,a=Y)=>B`<h3 class="block-title fold-title">
      <button class="fold" aria-expanded=${s?"true":"false"} aria-controls=${i} @click=${r}>
        ${a}<span class="grow">${void 0===e?t:`${t} (${e})`}</span>
        <span class="chevron ${s?"open":""}">${lo(He,20)}</span>
      </button>
    </h3>
    ${o?B`<div class="hint fold-desc">${o}</div>`:Y}`,Li=(t,e,o)=>B`<div id=${e} class="fold-body ${t?"open":""}" ?inert=${!t} aria-hidden=${t?"false":"true"}>
    <div class="fold-inner">${o}</div>
  </div>`,Ti=(t,e,o,s)=>B`<div class="segmented" role="group" aria-label=${o}>
    ${t.map((t,o)=>{const i=e.includes(o);return B`<button class=${i?"on":""} aria-pressed=${i?"true":"false"} @click=${()=>s(((t,e)=>t.includes(e)?t.filter(t=>t!==e):[...t,e].sort((t,e)=>t-e))(e,o))}>${t}</button>`})}
  </div>`,Hi=t=>t?.text?B`<div role="status" aria-live="polite" class="message ${t.error?"error":""}">${t.text}</div>`:Y,Ei=t=>Hi(t?{text:t,error:!0}:void 0),Di=(t,e,o)=>B`<button class="switch ${t?"on":""}" role="switch" aria-checked=${t?"true":"false"} aria-label=${o??""} @click=${e}></button>`,Ni=t=>e=>{"Enter"!==e.key&&" "!==e.key||(e.preventDefault(),t())},Vi=(t,e,o)=>{const s=t.target;o.catch(()=>{s.value=e})},Ri=t=>{t.catch(()=>{})},Pi=(t,e)=>{const o=t.attributes.friendly_name??t.entity_id;for(const t of[e?.device_name,e?.name]){if(!t||!o.startsWith(`${t} `))continue;const e=o.slice(t.length+1);return e.charAt(0).toUpperCase()+e.slice(1)}return o},Ii=t=>!(!t||"unavailable"===t.state||Array.isArray(t.attributes.options)&&t.attributes.options.length<2),Oi=(t,e,o)=>t.formatEntityState?.(e,o)??o??e.state,ji=(t,e,o,s)=>{const i=e.entity_id.split(".")[0],r=e.entity_id;switch(i){case"switch":return B`<div class="item">
        <div class="grow title">${o}</div>
        ${Di("on"===e.state,()=>Ri(t.callService("switch","toggle",{entity_id:r})),o)}
      </div>`;case"select":{const s=e.attributes.options??[],i=e=>t.callService("select","select_option",{entity_id:r,option:e});return s.length<=4?B`<div class="row">
          <span class="row-label">${o}</span>
          ${Mi(s.map(o=>({value:o,label:Oi(t,e,o)})),e.state,t=>Ri(i(t)),o)}
        </div>`:B`<div class="item">
        <div class="grow title">${o}</div>
        <select aria-label=${o} @change=${t=>Vi(t,e.state,i(t.target.value))}>
          ${s.includes(e.state)?Y:B`<option value="" disabled selected>—</option>`}
          ${s.map(o=>B`<option value=${o} ?selected=${e.state===o}>${Oi(t,e,o)}</option>`)}
        </select>
      </div>`}case"number":{const s=e.attributes,i=s.unit_of_measurement?` ${s.unit_of_measurement}`:"";return B`<div class="row">
        <span class="row-label">${o} · <b>${e.state}${i}</b></span>
        <input
          type="range"
          min=${s.min??0}
          max=${s.max??100}
          step=${s.step??1}
          aria-label=${o}
          .value=${e.state}
          @change=${o=>Vi(o,e.state,t.callService("number","set_value",{entity_id:r,value:Number(o.target.value)}))}
        />
      </div>`}case"time":return B`<div class="item">
        <div class="grow title">${o}</div>
        <input
          type="time"
          aria-label=${o}
          .value=${e.state.slice(0,5)}
          @change=${o=>Vi(o,e.state.slice(0,5),t.callService("time","set_value",{entity_id:r,time:`${o.target.value}:00`}))}
        />
      </div>`;case"button":return B`<button
        class="btn outline"
        @click=${()=>{s&&!confirm(s(o))||Ri(t.callService("button","press",{entity_id:r}))}}
      >
        ${o}
      </button>`;default:return Y}},Ui=["cleangenius","cleangenius_mode","cleaning_mode","water_volume","mop_pad_humidity","cleaning_route","mopping_type"],Fi=[...Ui,"carpet_cleaning","mop_pressure","mop_temperature","wider_corner_coverage","mop_pad_swing","auto_recleaning","auto_rewashing"],Wi=["customized_cleaning","cleaning_sequence","carpet_boost","intensive_carpet_cleaning","clean_carpets_first","max_suction_power","ultra_clean_mode","side_reach","mop_extend","gap_cleaning_extension","mopping_under_furnitures","floor_direction_cleaning","pet_focused_cleaning","stain_avoidance","tight_mopping","mopping_with_detergent"],qi=70,Zi={ArrowUp:{x:0,y:-70},ArrowDown:{x:0,y:qi},ArrowLeft:{x:-70,y:0},ArrowRight:{x:qi,y:0}},Bi={KeyW:Zi.ArrowUp,KeyS:Zi.ArrowDown,KeyA:Zi.ArrowLeft,KeyD:Zi.ArrowRight},Ki=t=>Zi[t.key]??Bi[t.code];let Gi=class extends pt{constructor(){super(...arguments),this._knob={x:0,y:0},this._active=!1,this._queue=Promise.resolve(),this._pending=!1,this._origin={x:0,y:0},this._onHidden=()=>{document.hidden&&this._stop()}}connectedCallback(){super.connectedCallback(),document.addEventListener("visibilitychange",this._onHidden)}disconnectedCallback(){super.disconnectedCallback(),document.removeEventListener("visibilitychange",this._onHidden),this._stop()}_send(t,e,o=!1){const s=this.hass,i=this.entityId;if(s&&i){if(!o){if(this._pending)return;this._pending=!0}this._queue=this._queue.then(async()=>{o||(this._pending=!1),(o||this._active)&&await Kt(s,"vacuum_remote_control_move_step",i,{velocity:t,rotation:e})}).catch(t=>{o||(this._pending=!1),this._error=zt(s,"remote_failed",{error:ge(t,s)}),this._active&&this._stop()})}}_command(){const{x:t,y:e}=this._knob;this._send(Math.round(-e/qi*300),Math.round(-t/qi*120))}_start(){this._error=void 0,this._active=!0,this._command(),this._timer=window.setInterval(()=>this._command(),400)}_keyDown(t){const e=(t=>t.ctrlKey||t.altKey||t.metaKey?void 0:Ki(t))(t);e&&(t.preventDefault(),this._knob=e,this._active||this._start())}_keyUp(t){Ki(t)&&this._stop()}_down(t){if(this._active||!t.isPrimary)return;const e=t.currentTarget;e.setPointerCapture(t.pointerId);const o=e.getBoundingClientRect();this._origin={x:o.left+o.width/2,y:o.top+o.height/2},this._place(t),this._start()}_move(t){this._active&&this._place(t)}_place(t){let e=t.clientX-this._origin.x,o=t.clientY-this._origin.y;const s=Math.hypot(e,o);s>qi&&(e=e/s*qi,o=o/s*qi),this._knob={x:e,y:o}}_stop(){this._timer&&window.clearInterval(this._timer),this._timer=void 0,this._active&&this._send(0,0,!0),this._active=!1,this._knob={x:0,y:0}}render(){return B`
      <div
        class="pad ${this._active?"active":""}"
        @pointerdown=${this._down}
        @pointermove=${this._move}
        @pointerup=${this._stop}
        @lostpointercapture=${this._stop}
        @pointercancel=${this._stop}
        @keydown=${this._keyDown}
        @keyup=${this._keyUp}
        @blur=${this._stop}
        tabindex="0"
        role="application"
        aria-label=${zt(this.hass,"remote_label")}
      >
        <span class="arrow up">▲</span><span class="arrow down">▼</span>
        <span class="arrow left">◀</span><span class="arrow right">▶</span>
        <div class="knob" style="transform:translate(${this._knob.x}px, ${this._knob.y}px)"></div>
      </div>
      ${this._error?B`<div class="error" role="alert">${this._error}</div>`:""}
    `}};Gi.styles=c`
    :host {
      display: flex;
      flex-direction: column;
      align-items: center;
      gap: 8px;
      padding: 8px 0;
    }
    .pad:focus-visible {
      outline: 2px solid var(--primary-color);
      outline-offset: 2px;
    }
    .error {
      color: var(--error-color);
      font-size: 13px;
      text-align: center;
    }
    .pad {
      position: relative;
      width: ${180}px;
      height: ${180}px;
      border-radius: 50%;
      background: rgba(127, 127, 127, 0.08);
      background: color-mix(in srgb, var(--primary-text-color) 8%, transparent);
      touch-action: none;
      user-select: none;
      cursor: grab;
    }
    .pad.active {
      cursor: grabbing;
    }
    .knob {
      position: absolute;
      left: calc(50% - 28px);
      top: calc(50% - 28px);
      width: 56px;
      height: 56px;
      border-radius: 50%;
      background: var(--primary-color);
      box-shadow: 0 2px 6px rgba(0, 0, 0, 0.3);
    }
    .pad:not(.active) .knob {
      transition: transform 0.15s;
    }
    .arrow {
      position: absolute;
      color: var(--secondary-text-color);
      font-size: 14px;
    }
    .up {
      top: 8px;
      left: calc(50% - 6px);
    }
    .down {
      bottom: 8px;
      left: calc(50% - 6px);
    }
    .left {
      left: 10px;
      top: calc(50% - 9px);
    }
    .right {
      right: 10px;
      top: calc(50% - 9px);
    }
  `,s([bt({attribute:!1})],Gi.prototype,"hass",void 0),s([bt()],Gi.prototype,"entityId",void 0),s([ft()],Gi.prototype,"_knob",void 0),s([ft()],Gi.prototype,"_active",void 0),s([ft()],Gi.prototype,"_error",void 0),Gi=s([mt("dc-remote")],Gi);const Yi=5,Xi=1500;let Ji=class extends $i{constructor(){super(...arguments),this._mode="all",this._selected=wi,this._zones=[],this._repeats=1,this._remote=!1,this._settingsOpen=!1,this._pointShapes={shapes:[]},this._sending=!1}willUpdate(t){super.willUpdate?.(t);const e=this.model?.floorId;t.has("model")&&void 0!==e&&(void 0!==this._mapId&&e!==this._mapId&&(this._selected=wi,this._zones=[],this._target=void 0),this._mapId=e)}mapState(){if("point"!==this._mode)return{shapes:this._zones,selected:this._selected,hideRestrictions:!1};const t=this._target;return this._pointShapes.target!==t&&(this._pointShapes={target:t,shapes:t?[t]:[]}),{shapes:this._pointShapes.shapes,selected:this._selected,hideRestrictions:!1}}onMapTap(t){if("point"===this._mode)return void(this._target=((t,e)=>({id:Rs(),kind:"point",style:"target",points:[Math.round(t),Math.round(e),Math.round(t),Math.round(e)]}))(t.mm[0],t.mm[1]));if("zone"===this._mode)return void this._objectTap(t.mm);if("rooms"!==this._mode||!t.room)return;bo("selection");const e=new Set(this._selected);e.has(t.room)?e.delete(t.room):e.add(t.room),this._selected=e}_objectTap([t,e]){const o=this.model?gi(this.model,Vo(this.localFloor),t,e):null;o&&this._toggleObjectZone(o)}_toggleObjectZone(t){const e=((t,e,o,s)=>{const i=t.find(t=>bi([t],e));if(i)return t.filter(t=>t!==i);const r={id:Rs(),kind:"rect",style:"zone",points:[...e]};return 1===t.length&&t[0].id===o?[r]:t.length>=s?t:[...t,r]})(this._zones,t,this._autoZone,5);e!==this._zones&&(bo("selection"),this._zones=e,this._autoZone=void 0)}_objects(){if(!this.model)return[];const t=this.model,e=((t,e)=>{const o=(e,o)=>t.roomAt(...t.toScreen(e,o)),s=e.map(t=>({kind:"zone",type:0,name:t.name,room:o(t.x,t.y),zone:_i(di(t))})),i=t.furnitures.map(t=>({kind:"furniture",type:t.type,room:o(t.x,t.y),zone:_i(di(t))})),r=[...(t.carpets??[]).filter((e,o)=>!t.carpetHidden[o]),...t.detectedCarpets].map(t=>{const e=hi(t);return{kind:"carpet",type:0,room:o((e[0]+e[2])/2,(e[1]+e[3])/2),zone:_i(e)}}),a=new Map(t.rooms.map((t,e)=>[t.id,e])),n=t=>a.get(t.room)??Number.MAX_SAFE_INTEGER;return[...s,...[...i,...r].sort((t,e)=>n(t)-n(e)||t.zone[0]-e.zone[0]||t.zone[1]-e.zone[1])]})(t,Vo(this.localFloor)).map(e=>{if("zone"===e.kind)return{object:e,label:e.name??""};const o=this.t("carpet"===e.kind?"object_carpet":(s=e.type,fi.find(t=>t.type===s)?.label??"object_furniture"));var s;const i=t.rooms.find(t=>t.id===e.room)?.name;return{object:e,label:i?`${o} · ${i}`:o}}),o=new Map;for(const t of e)o.set(t.label,(o.get(t.label)??0)+1);const s=new Map;return e.map(t=>{if((o.get(t.label)??0)<2)return t;const e=(s.get(t.label)??0)+1;return s.set(t.label,e),{...t,label:`${t.label} ${e}`}})}_renderObjects(){const t=this._objects();if(!t.length)return Y;const e=this._zones.length>=5;return B`<div class="hint">${this.t("zone_objects")}</div>
      <div class="actions" role="group" aria-label=${this.t("zone_objects")}>
      ${t.map(({object:t,label:o})=>{const s=bi(this._zones,t.zone);return B`<button class="btn ${s?"primary":"outline"}" aria-pressed=${s?"true":"false"} ?disabled=${!s&&e} @click=${()=>this._toggleObjectZone(t.zone)}>
          ${o}
        </button>`})}
    </div>`}onShapeTap(t,e){"zone"===this._mode&&"zone"===t.style&&this._objectTap(e)}onShapeChange(t){"point"!==t.kind?(this._zones=this._zones.map(e=>e.id===t.id?t:e),t.id===this._autoZone&&(this._autoZone=void 0)):this._target=t}onShapeDelete(t){this._zones=this._zones.filter(e=>e.id!==t.id)}selectRoom(t){"rooms"!==this._mode&&this._setMode("rooms"),this._selected.has(t)||(this._selected=new Set([...this._selected,t]))}_setMode(t){this._mode=t,"rooms"!==t&&(this._selected=wi),"zone"!==t&&(this._zones=[]),"point"!==t&&(this._target=void 0),"zone"!==t||this._zones.length||(this._addZone(),this._autoZone=this._zones[0]?.id)}_addZone(){if(!this.mapView||this._zones.length>=5)return;const[t,e]=this.mapView.centerMm(),o=300*this._zones.length;this._zones=[...this._zones,Ps(t+o,e-o,1500,"zone")]}_fullRooms(){return!1===this.vacuum?.attributes.has_saved_map?[]:vi(this.model)}_allRoomsRepeated(){return"all"===this._mode&&this._repeats>1?this._fullRooms():[]}async _start(){if(!this._sending){this._sending=!0;try{await this._startNow()}catch{}finally{this._sending=!1}}}async _startNow(){const t=this.vacuum;if(!t||!this.hass)return;const e=this._allRoomsRepeated();!go(t)&&e.length?await Kt(this.hass,"vacuum_clean_segment",t.entity_id,{segments:e,repeats:this._repeats}):go(t)||"all"===this._mode?await Bt(this.hass,"start",t.entity_id):"zone"===this._mode&&this._zones.length?await Kt(this.hass,"vacuum_clean_zone",t.entity_id,{zone:this._zones.map(Os),repeats:this._repeats}):"rooms"===this._mode&&this._selected.size&&await Kt(this.hass,"vacuum_clean_segment",t.entity_id,{segments:[...this._selected],repeats:this._repeats})}async _point(t){const e=this.vacuum,o=this._target;if(!e||!o||!this.hass||this._sending)return;if(_o(e)&&!confirm(this.t("replace_task_confirm")))return;const[s,i]=o.points;this._sending=!0;try{t?await Kt(this.hass,"vacuum_clean_spot",e.entity_id,{points:[[s,i]],repeats:this._repeats}):await Kt(this.hass,"vacuum_goto",e.entity_id,{x:s,y:i})}catch{}finally{this._sending=!1}}_call(t){const e=this.vacuum;e&&this.hass&&Bt(this.hass,t,e.entity_id).catch(()=>{})}_renderModes(){return Ui.map(t=>{const e=this.entity("select",t);if(!Ii(e))return Y;const o=e.attributes.options;return Ai(Y,Pi(e,this.device),o.map(t=>({value:t,label:this.format(e,t)})),e.state,t=>this.hass&&Zt(this.hass,e.entity_id,t))})}_renderSuction(){const t=this.entity("select","suction_level"),e=t?.attributes.options??[];return t&&e.length?Ai(lo(Oe,18),this.t("suction"),e.map(e=>({value:e,label:this.format(t,e)})),t.state,e=>this.hass&&Zt(this.hass,t.entity_id,e)):Y}_settingsSummary(t){const e=[this.entity("select","suction_level"),...Ui.map(t=>this.entity("select",t))].filter(t=>Ii(t)&&"unknown"!==t.state&&Array.isArray(t.attributes.options)).map(t=>this.format(t,t.state));return(t?[`${this.t("passes")} ${this._repeats}×`,...e]:e).join(" · ")}_renderSettings(t,e){if(!t.length)return Y;const o=this.t("block_clean_settings");if(this.hasAttribute("console"))return B`<div class="block"><h3 class="block-title">${lo(Oe,18)} ${o}</h3>${t}</div>`;const s=this._settingsOpen;return B`<div class="block">
      ${zi(o,void 0,s?"":this._settingsSummary(e),s,"dc-clean-settings",()=>this._settingsOpen=!s,lo(Oe,18))}
      ${Li(s,"dc-clean-settings",t)}
    </div>`}_renderRoomList(){return Ci(this.model?.rooms??[],this._selected,this.t("mode_rooms"),t=>this.onMapTap(t))}_renderShortcuts(){const t=Object.entries(this.device?.entities.button??{}).map(([t,e])=>({id:Number(/^shortcut_(\d+)$/.exec(t)?.[1]),state:this.hass?.states[e]})).filter(t=>Number.isFinite(t.id)&&Ii(t.state));if(!t.length)return Y;const e=se(this.hass);return B`
      <div class="row-label">${this.t("shortcuts")}</div>
      <div class="actions">
        ${t.map(({id:t,state:o})=>{const s=Pi(o,this.device);return B`<span class="shortcut">
            <button class="btn outline" @click=${()=>this.hass?.callService("button","press",{entity_id:o.entity_id}).catch(()=>{})}>${s}</button>
            ${e?B`<button class="btn icon-only" title=${this.t("rename")} aria-label=${`${this.t("rename")} ${s}`} @click=${()=>this._renameShortcut(t,s)}>
                    ${lo(Ye,16)}
                  </button>
                  <button class="btn icon-only" title=${this.t("delete")} aria-label=${`${this.t("delete")} ${s}`} @click=${()=>this._deleteShortcut(t,s)}>
                    ${lo(Re,16)}
                  </button>`:Y}
          </span>`})}
      </div>
      ${Ei(this._shortcutError)}
    `}async _shortcutCall(t,e){const o=this.vacuum?.entity_id;if(o&&this.hass){this._shortcutError=void 0;try{await Kt(this.hass,t,o,e)}catch(t){this._shortcutError=this.t("error_prefix",{error:ge(t,this.hass)})}}}_renameShortcut(t,e){const o=prompt(this.t("shortcut_rename_prompt",{name:e}),e)?.trim();o&&o!==e&&this._shortcutCall("vacuum_rename_shortcut",{shortcut_id:t,shortcut_name:o})}_deleteShortcut(t,e){confirm(this.t("shortcut_delete_confirm",{name:e}))&&this._shortcutCall("vacuum_delete_shortcut",{shortcut_id:t})}_renderRemote(){const t=this.vacuum;return B`
      <button class="btn ${this._remote?"primary":""}" @click=${()=>this._remote=!this._remote}>
        ${lo("M6,9H8V11H10V13H8V15H6V13H4V11H6V9M18.5,9A1.5,1.5 0 0,1 20,10.5A1.5,1.5 0 0,1 18.5,12A1.5,1.5 0 0,1 17,10.5A1.5,1.5 0 0,1 18.5,9M15.5,12A1.5,1.5 0 0,1 17,13.5A1.5,1.5 0 0,1 15.5,15A1.5,1.5 0 0,1 14,13.5A1.5,1.5 0 0,1 15.5,12M17,5A7,7 0 0,1 24,12A7,7 0 0,1 17,19C15.04,19 13.27,18.2 12,16.9C10.73,18.2 8.96,19 7,19A7,7 0 0,1 0,12A7,7 0 0,1 7,5H17M7,7A5,5 0 0,0 2,12A5,5 0 0,0 7,17C8.64,17 10.09,16.21 11,15H13C13.91,16.21 15.36,17 17,17A5,5 0 0,0 22,12A5,5 0 0,0 17,7H7Z",18)} ${this.t("remote_control")}
      </button>
      ${this._remote&&t?B`<div class="hint center">${this.t("remote_hint")}</div>
            <dc-remote .hass=${this.hass} .entityId=${t.entity_id}></dc-remote>`:Y}
    `}render(){const t=this.vacuum;if(!t)return Y;const e=mo(t),o=go(t),s="zone"===this._mode?this._zones.length:this._selected.size,i=o||"all"===this._mode||"point"!==this._mode&&s>0,r=o?this.t("resume"):"rooms"===this._mode&&s?this.t("clean_rooms",{count:s}):"zone"===this._mode&&s?this.t("clean_zones",{count:s}):this.t("start"),a=[["all",this.t("mode_all")],["rooms",this.t("mode_rooms")],["zone",this.t("mode_zone")],["point",this.t("mode_point")]],n="all"!==this._mode||this._fullRooms().length?Si(lo(to,18),this.t("passes"),this._repeats,t=>this._repeats=t):Y,l=[n,this._allRoomsRepeated().length&&!o?B`<div class="hint">${this.t("passes_all_now")}</div>`:Y,this._renderSuction(),...this._renderModes()].filter(t=>t!==Y);return B`
      <div class="block">
      <h3 class="block-title">${lo(ze,18)} ${this.t("block_clean")}</h3>
      ${Mi(a.map(([t,e])=>({value:t,label:e})),this._mode,t=>this._setMode(t),this.t("what"))}
      ${"rooms"!==this._mode||s?Y:B`<div class="hint center">${this.t("select_rooms")}</div>`}
      ${"rooms"===this._mode?this._renderRoomList():Y}
      ${"zone"===this._mode?B`<div class="actions" style="align-items:center;justify-content:space-between;flex-wrap:nowrap">
            <span class="hint">${this.t("zone_hint")}</span>
            <button class="btn outline" style="flex-shrink:0;white-space:nowrap" ?disabled=${this._zones.length>=5} @click=${this._addZone}>
              ${lo(Qe,18)} ${this.t("add_zone")}
            </button>
          </div>
          ${this._renderObjects()}`:Y}
      ${"point"===this._mode?B`<div class="hint center">${this._target?this.t("point_ready"):this.t("point_hint")}</div>
            <div class="actions" style="flex-wrap:nowrap">
              <button class="btn primary big" ?disabled=${!this._target||this._sending||!uo(t)} @click=${()=>this._point(!1)}>${lo(qe,18)} ${this.t("go_here")}</button>
              <button class="btn primary big" ?disabled=${!this._target||this._sending||!uo(t)} @click=${()=>this._point(!0)}>${lo(Le,18)} ${this.t("clean_spot")}</button>
            </div>`:Y}
      <div class="actions" style="flex-wrap:nowrap">
        ${"pause"===e.main.service?B`<button class="btn primary big" ?disabled=${!e.main.enabled} @click=${()=>this._call("pause")}>${lo(Ge)} ${this.t("pause")}</button>`:B`<button class="btn primary big" ?disabled=${!i||!e.main.enabled||this._sending} @click=${this._start}>${lo(Xe)} ${r}</button>`}
        <button class="btn icon-only" title=${this.t("stop")} aria-label=${this.t("stop")} ?disabled=${!e.stop.enabled} @click=${()=>this._call("stop")}>${lo(io)}</button>
        ${e.dock.visible?B`<button class="btn icon-only" title=${this.t("dock")} aria-label=${this.t("dock")} ?disabled=${!e.dock.enabled} @click=${()=>this._call("return_to_base")}>
              ${lo(Fe)}
            </button>`:Y}
      </div>
      </div>
      ${this._renderSettings(l,n!==Y)}
      ${this._renderShortcuts()!==Y?B`<div class="block">${this._renderShortcuts()}</div>`:Y}
      <div class="block">${this._renderRemote()}</div>
    `}};Ji.styles=ki,s([ft()],Ji.prototype,"_mode",void 0),s([ft()],Ji.prototype,"_selected",void 0),s([ft()],Ji.prototype,"_zones",void 0),s([ft()],Ji.prototype,"_repeats",void 0),s([ft()],Ji.prototype,"_remote",void 0),s([ft()],Ji.prototype,"_settingsOpen",void 0),s([ft()],Ji.prototype,"_target",void 0),s([ft()],Ji.prototype,"_sending",void 0),s([ft()],Ji.prototype,"_shortcutError",void 0),Ji=s([mt("dc-clean-section")],Ji);let Qi=class extends yi{constructor(){super(...arguments),this._open=!1}_entity(t,e){const o=this.device?.entities[t]?.[e];return o?this.hass?.states[o]:void 0}get _error(){const t=this._entity("sensor","error");if(t&&!["no_error","unavailable","unknown"].includes(t.state))return t}willUpdate(){const t=this._error,e=Number(t?.attributes.value??0);if(!t)return this._loadedCode=void 0,this._info=void 0,void(this._open=!1);if(e!==this._loadedCode&&this.hass&&this.device){this._loadedCode=e;const t=this.device.entry_id,i=()=>this._loadedCode===e&&this.device?.entry_id===t;(o=this.hass,s=t,o.callWS({type:`${Lt}/error`,entry_id:s})).then(t=>i()&&(this._info=t)).catch(()=>i()&&(this._info=void 0))}var o,s}render(){const t=this._error,e=this.hass;if(!t||!e)return Y;const o=this._entity("binary_sensor","problem"),s="warning"===o?.attributes.type,i=e.formatEntityState?.(t)??t.state;let r=t.attributes.description;r?.startsWith(i)&&(r=r.slice(i.length).replace(/^[\s.:]+/,""));const a=this.device&&jt(this.device),n=!!a&&go(e.states[a]),l=t=>a&&Bt(e,t,a).catch(()=>{}),c=this._entity("button","clear_warning");return B`
      <div class="banner ${s?"warning":"error"}">
        <button class="head" aria-expanded=${this._open?"true":"false"} @click=${()=>this._open=!this._open}>
          ${lo(Se,20)}
          <span class="title">${i}</span>
          <span class="more">${this.t("how_to_fix")} ${lo(this._open?"M7.41,15.41L12,10.83L16.59,15.41L18,14L12,8L6,14L7.41,15.41Z":He,18)}</span>
        </button>
        ${this._open?B`<div class="body">
              ${r?B`<p>${r}</p>`:Y}
              ${this._info?.image?B`<img src="data:image/png;base64,${this._info.image}" alt="" />`:Y}
              <div class="actions">
                ${n?B`<button class="btn primary" @click=${()=>l("start")}>${this.t("resume")}</button>`:Y}
                ${a&&"docked"!==e.states[a]?.state?B`<button class="btn" @click=${()=>l("return_to_base")}>${this.t("dock")}</button>`:Y}
                ${c&&"unavailable"!==c.state?B`<button class="btn" @click=${()=>e.callService("button","press",{entity_id:c.entity_id}).catch(()=>{})}>
                      ${this.t("clear_warning")}
                    </button>`:Y}
              </div>
            </div>`:Y}
      </div>
    `}};Qi.styles=c`
    .banner {
      border-radius: 14px;
      overflow: hidden;
      box-shadow: 0 2px 8px rgba(0, 0, 0, 0.3);
      background: var(--card-background-color, #fff);
      border-left: 4px solid var(--error-color, #db4437);
    }
    .banner.warning {
      border-left-color: var(--warning-color, #ffa600);
    }
    .head {
      width: 100%;
      display: flex;
      align-items: center;
      gap: 8px;
      padding: 10px 12px;
      border: none;
      background: rgba(219, 68, 55, 0.14);
      background: color-mix(in srgb, var(--error-color, #db4437) 14%, transparent);
      color: var(--primary-text-color);
      font: inherit;
      text-align: left;
      cursor: pointer;
    }
    .warning .head {
      background: rgba(255, 166, 0, 0.14);
      background: color-mix(in srgb, var(--warning-color, #ffa600) 14%, transparent);
    }
    .head > .icon {
      color: var(--error-color, #db4437);
      flex-shrink: 0;
    }
    .warning .head > .icon {
      color: var(--warning-color, #ffa600);
    }
    .title {
      flex: 1;
      font-weight: 500;
    }
    .more {
      display: inline-flex;
      align-items: center;
      gap: 2px;
      font-size: 13px;
      color: var(--secondary-text-color);
      white-space: nowrap;
    }
    .body {
      padding: 4px 12px 12px;
      font-size: 14px;
      max-height: 55vh;
      overflow-y: auto;
    }
    .body img {
      display: block;
      width: 100%;
      max-width: 320px;
      margin: 0 auto 8px;
      border-radius: 10px;
      background: #fff;
    }
    .actions {
      display: flex;
      gap: 8px;
      flex-wrap: wrap;
    }
    .btn {
      min-height: 36px;
      padding: 0 14px;
      border-radius: 18px;
      border: none;
      font: inherit;
      font-size: 14px;
      font-weight: 500;
      cursor: pointer;
      background: rgba(127, 127, 127, 0.09);
      background: color-mix(in srgb, var(--primary-text-color) 9%, transparent);
      color: var(--primary-text-color);
    }
    .btn.primary {
      background: var(--primary-color);
      color: var(--text-primary-color, #fff);
    }
  `,s([bt({attribute:!1})],Qi.prototype,"device",void 0),s([ft()],Qi.prototype,"_open",void 0),s([ft()],Qi.prototype,"_info",void 0),Qi=s([mt("dc-error-banner")],Qi);const tr=["mon","tue","wed","thu","fri","sat","sun"],er=[0,1,2,3,4,5,6],or=t=>"server"===t?.locale?.time_zone?t.config?.time_zone:void 0,sr=t=>t?.locale?.language??t?.language,ir=t=>er.map(e=>new Date(2024,0,1+e).toLocaleDateString(sr(t),{weekday:"short"})),rr=(t,e,o)=>("number"==typeof e?new Date(1e3*e):e).toLocaleString(sr(t),{...o,timeZone:or(t)}),ar=new Map,nr=(t,e)=>{const o=or(t);let s=ar.get(o??"");s||(s=new Intl.DateTimeFormat("en-US",{timeZone:o,year:"numeric",month:"2-digit",day:"2-digit"}),ar.set(o??"",s));const i=s.formatToParts(new Date(1e3*e)),r=t=>i.find(e=>e.type===t)?.value??"";return`${r("year")}-${r("month")}-${r("day")}`},lr=t=>{const[e,o,s]=t.split("-").map(Number);return new Date(Date.UTC(e,o-1,s-1)).toISOString().slice(0,10)},cr=t=>{const e=Math.round(t);return e<60?`${e} min`:`${Math.floor(e/60)} h ${String(e%60).padStart(2,"0")}`},dr={s:1/60,min:1,h:60,d:1440},hr=t=>{const e=Number(t?.state);if(t&&Number.isFinite(e))return e*(dr[String(t.attributes.unit_of_measurement??"min")]??1)},pr=(t,e)=>{const o=t?.config?.time_zone,s=Intl.DateTimeFormat().resolvedOptions().timeZone;return o&&s&&o!==s?o:void 0},ur=[{key:"total_cleaned_area",label:"total_area",unit:"m²",scale:1},{key:"total_cleaning_time",label:"total_time",unit:"h",scale:1/60},{key:"cleaning_count",label:"total_count",unit:"",scale:1}];let mr=class extends yi{constructor(){super(...arguments),this._metric="total_cleaned_area",this._period="week",this._key="",this._legacyLoading=!1}_unit(t){if("total_cleaned_area"===t.key){const e=this.device?.entities.sensor?.total_cleaned_area;return e&&this.hass?.states[e]?.attributes.unit_of_measurement||t.unit}return"total_cleaning_time"===t.key?this.t("unit_hours"):t.unit}_statId(){const t=this.device?.entities.sensor?.[this._metric];return this._legacy?.[this._metric]??t}_loadLegacy(){!this._legacyLoading&&this.hass&&this.device&&(this._legacyLoading=!0,se(this.hass)?ae(this.hass,this.device.entry_id).then(t=>{return this._legacy=(e=t.renames,Object.fromEntries((e??[]).filter(t=>"string"==typeof t.key&&t.key.startsWith("sensor.")&&"string"==typeof t.to).map(t=>[t.key.slice(7),t.to])));var e}).catch(()=>this._legacy={}):this._legacy={})}willUpdate(){if(void 0===this._legacy&&(this._loadLegacy(),void 0===this._legacy))return;const t=this._statId(),e=`${t}:${this._period}`;if(!this.hass||!t||e===this._key)return;this._key=e,this._points=void 0,this._failed=void 0;const o=new Date;"week"===this._period?o.setDate(o.getDate()-84):o.setMonth(o.getMonth()-12),this.hass.callWS({type:"recorder/statistics_during_period",start_time:o.toISOString(),statistic_ids:[t],period:this._period,types:["change"],units:{duration:"min"}}).then(o=>{if(this._key!==e)return;const s=(o?.[t]??[]).map(t=>({start:new Date(t.start).getTime(),change:Math.max(0,t.change??0)}));this._points=this._buckets(s)}).catch(t=>{this._key===e&&(this._points=[],this._failed=ge(t,this.hass))})}_buckets(t){const e=[],o=new Date;o.setHours(0,0,0,0),"week"===this._period?o.setDate(o.getDate()-(o.getDay()+6)%7):o.setDate(1);for(let t=0;t<12;t++)e.unshift(o.getTime()),"week"===this._period?o.setDate(o.getDate()-7):o.setMonth(o.getMonth()-1);return e.map((o,s)=>({start:o,change:t.filter(t=>t.start>=o-432e5&&t.start<(t=>e[t+1]??1/0)(s)-432e5).reduce((t,e)=>t+e.change,0)}))}_label(t){const e=sr(this.hass);return new Date(t).toLocaleDateString(e,"week"===this._period?{day:"numeric",month:"short"}:{month:"short"})}_chart(t){const e=ur.find(t=>t.key===this._metric),o=this._unit(e),s=t.map(t=>t.change*e.scale),i=Math.max(1,...s),r=s.reduce((t,e)=>t+e,0),a=120,n=320/Math.max(t.length,1),l=t=>"total_cleaning_time"===e.key?t.toFixed(1):String(Math.round(t));return B`
      <div class="total">${l(r)} ${o} · ${this.t("week"===this._period?"last_12_weeks":"last_12_months")}</div>
      <svg viewBox="0 0 ${320} ${138}" class="chart" role="img" aria-label="${this.t(e.label)} · ${l(r)} ${o}">
        ${s.map((e,s)=>{const r=e/i*a;return K`<g>
            <rect x=${s*n+3} y=${a-r} width=${n-6} height=${Math.max(r,1)} rx="3" class="bar"><title>${this.t("label_value",{label:this._label(t[s].start),value:`${l(e)} ${o}`})}</title></rect>
            ${s%2==0||t.length<=6?K`<text x=${s*n+n/2} y=${133} class="axis">${this._label(t[s].start)}</text>`:Y}
          </g>`})}
      </svg>
    `}render(){const t=this._points;return B`
      <div class="row-label group">${this.t("activity")}</div>
      <div class="controls">
        ${Mi(ur.map(t=>({value:t.key,label:this.t(t.label)})),this._metric,t=>this._metric=t,this.t("activity"))}
        ${Mi([{value:"week",label:this.t("per_week")},{value:"month",label:this.t("per_month")}],this._period,t=>this._period=t)}
      </div>
      ${this._failed?B`<div class="hint" role="alert">${this.t("error_prefix",{error:this._failed})}</div>`:void 0===t?B`<div class="hint">…</div>`:t.some(t=>t.change>0)?this._chart(t):B`<div class="hint">${this.t("no_stats")}</div>`}
    `}};mr.styles=c`
    :host {
      display: flex;
      flex-direction: column;
      gap: 8px;
    }
    .group {
      font-size: 16px;
      font-weight: 500;
    }
    .controls {
      display: flex;
      flex-direction: column;
      gap: 6px;
    }
    .segmented {
      display: flex;
      flex-wrap: wrap;
      gap: 2px;
      padding: 2px;
      border-radius: 10px;
      background: rgba(127, 127, 127, 0.07);
      background: color-mix(in srgb, var(--primary-text-color) 7%, transparent);
    }
    .segmented button {
      flex: 1 0 auto;
      padding: 6px 8px;
      border: none;
      border-radius: 8px;
      background: transparent;
      color: var(--primary-text-color);
      font: inherit;
      font-size: 13px;
      cursor: pointer;
    }
    .segmented button.on {
      background: rgba(3, 169, 244, 0.24);
      background: color-mix(in srgb, var(--primary-color) 24%, var(--card-background-color, #fff));
      font-weight: 500;
    }
    .total {
      font-size: 14px;
      font-weight: 500;
    }
    .chart {
      width: 100%;
      height: auto;
      max-height: 220px;
    }
    .bar {
      fill: var(--primary-color);
    }
    .axis {
      font-size: 8px;
      text-anchor: middle;
      fill: var(--secondary-text-color);
    }
    .hint {
      font-size: 13px;
      color: var(--secondary-text-color);
    }
  `,s([bt({attribute:!1})],mr.prototype,"device",void 0),s([ft()],mr.prototype,"_metric",void 0),s([ft()],mr.prototype,"_period",void 0),s([ft()],mr.prototype,"_points",void 0),s([ft()],mr.prototype,"_failed",void 0),s([ft()],mr.prototype,"_legacy",void 0),mr=s([mt("dc-stats-chart")],mr);let _r=class extends $i{constructor(){super(...arguments),this._threshold=10,this._onThreshold=t=>{t.detail===this.device?.entry_id&&(this._thresholdFor=void 0,this.requestUpdate())}}connectedCallback(){super.connectedCallback(),window.addEventListener(he,this._onThreshold)}disconnectedCallback(){super.disconnectedCallback(),window.removeEventListener(he,this._onThreshold)}willUpdate(t){super.willUpdate?.(t);const e=this.device?.entry_id;this.hass&&e&&e!==this._thresholdFor&&(this._thresholdFor=e,de(this.hass,e).then(t=>{this._thresholdFor===e&&(this._threshold=t??10)}))}_sensor(t){const e=this.device?.entities.sensor?.[t],o=e?this.hass?.states[e]:void 0;return Ii(o)&&"unknown"!==o.state?o:void 0}_resetButton(t){const e=this.device?.entities.button??{};return e[`reset_${t}`]??e[`reset_${t.replace(/_dirty$/,"")}`]}_reset(t,e){const o=this._resetButton(t);o&&confirm(this.t("confirm_reset",{name:e}))&&this.hass?.callService("button","press",{entity_id:o}).catch(()=>{})}_renderConsumables(){const t=this.device?.entities.sensor??{},e=Object.keys(t).filter(t=>t.endsWith("_left")&&!t.endsWith("_time_left")).map(t=>t.slice(0,-5)),o=e.map(t=>({prefix:t,pct:this._sensor(`${t}_left`),time:this._sensor(`${t}_time_left`)})).filter(t=>"%"===t.pct?.attributes.unit_of_measurement&&Number.isFinite(Number(t.pct.state)));return o.length?B`
      <div class="block">
      <h3 class="block-title">${this.t("consumables")}</h3>
      <div class="list">
        ${o.map(({prefix:t,pct:e,time:o})=>{const s=Number(e.state),i=Pi(e,this.device),r=!!this._resetButton(t);return B`<div class="item">
            <div class="grow">
              <div class="title">${i}</div>
              <div class="sub">${s} %${o&&void 0!==hr(o)?` · ${this.t("hours_left",{hours:Math.round(hr(o)/60)})}`:""}</div>
              <div class="bar"><div style="width:${Math.max(0,Math.min(100,s))}%;background:${((t,e)=>t>3*e?"var(--success-color, #43a047)":t>e?"var(--warning-color, #ffa600)":"var(--error-color, #db4437)")(s,this._threshold)}"></div></div>
            </div>
            ${r?B`<button class="btn" @click=${()=>this._reset(t,i)}>${this.t("reset")}</button>`:Y}
          </div>`})}
      </div>
      </div>
    `:Y}_renderStats(){const t=sr(this.hass),e=this._sensor("total_cleaned_area"),o=this._sensor("total_cleaning_time"),s=hr(o),i=this._sensor("cleaning_count"),r=this._sensor("first_cleaning_date"),a=r?new Date(r.state):void 0,n=a&&!Number.isNaN(a.getTime())?a:void 0,l=Number(e?.state),c=Number(i?.state),d=[e&&Number.isFinite(l)&&{label:this.t("total_area"),value:`${l.toLocaleString(t)} ${e.attributes.unit_of_measurement??"m²"}`},void 0!==s&&{label:this.t("total_time"),value:this.t("hours_short",{count:Math.round(s/60).toLocaleString(t)})},i&&Number.isFinite(c)&&{label:this.t("total_count"),value:c.toLocaleString(t)},n&&{label:this.t("first_clean"),value:rr(this.hass,n,{dateStyle:"medium"})}].filter(Boolean);return d.length?B`
      <div class="block">
      <h3 class="block-title">${this.t("statistics")}</h3>
      <div class="stats">
        ${d.map(t=>B`<div class="stat"><div class="sub hint">${t.label}</div><div class="value">${t.value}</div></div>`)}
      </div>
      </div>
    `:Y}render(){return B`${this._renderConsumables()}${this._renderStats()}
      <div class="block"><dc-stats-chart .hass=${this.hass} .device=${this.device}></dc-stats-chart></div>`}};_r.styles=ki,s([ft()],_r.prototype,"_threshold",void 0),_r=s([mt("dc-maintenance-section")],_r);const gr={129:"obs_scale",130:"obs_thread",131:"obs_wire",132:"obs_toy",133:"obs_shoes",134:"obs_sock",135:"obs_pet_waste",136:"obs_trash_can",137:"obs_fabric",138:"obs_power_strip",139:"obs_stain",158:"obs_pet",209:"obs_food_bowl",210:"obs_pet_bed"},br=(t,e)=>zt(t,gr[e]??"obs_other"),fr=(t,e)=>t?.key===e.key;class vr{constructor(t,e){this._host=t,this._deps=e,this._busy=!1,this._broken=!1,this._fromPreview=!1,this._key=t=>{"Escape"===t.key&&(t.preventDefault(),t.stopPropagation(),this._deps.close())},t.addController(this)}hostConnected(){}opened(t){this._fromPreview=t,this._error=void 0,this._broken=!1,this._host.requestUpdate()}render(t){const e=this._host.hass,o=this._host.device,s=((t,e)=>{if(e.preview)return{photo:!1,ignore:!1,autoIgnored:!1};const o=e.aiDetection&&e.admin&&null!=t.ignoreStatus;return{photo:t.hasPicture,ignore:o&&(0===t.ignoreStatus||1===t.ignoreStatus),autoIgnored:o&&2===t.ignoreStatus}})(t,{preview:this._fromPreview,aiDetection:!!o?.capabilities?.ai_detection,admin:se(e)}),i=o?.entities.camera??{},r=i.map_map??Object.entries(i).find(([t])=>!t.includes("data"))?.[1],a=r?e?.states[r]?.attributes.access_token:void 0,n=r&&a&&s.photo?`/api/dreame_control/camera_map_obstacle_proxy/${r}?token=${a}&index=${t.key}`:void 0,l=br(e,t.type);return B`<div class="popup" role="dialog" aria-label=${l} @keydown=${this._key}>
      <div class="popup-head">
        <b>${l}</b>
        <button class="banner-close" aria-label=${this._deps.t("close")} title=${this._deps.t("close")} @click=${()=>this._deps.close()}>
          ${lo(De,16)}
        </button>
      </div>
      ${n&&!this._broken?B`<img
            src=${n}
            alt=${l}
            @error=${()=>{this._broken=!0,this._host.requestUpdate()}}
          />`:B`<div class="chip">${this._deps.t("no_photo")}</div>`}
      ${this._renderIgnore(t,s)}
    </div>`}_renderIgnore(t,e){if(e.autoIgnored)return B`<div class="chip">${this._deps.t("obstacle_ignored_auto")}</div>`;if(!e.ignore)return Y;const o=1===t.ignoreStatus;return B`<button class="obstacle-ignore" ?disabled=${!uo(this._deps.vacuum())||this._busy} @click=${()=>this._toggleIgnore(t,!o)}>
        ${lo(o?Pe:Ie,16)} ${this._deps.t(o?"obstacle_unignore":"obstacle_ignore")}
      </button>
      ${this._error?B`<div class="chip error">${this._error}</div>`:Y}`}async _toggleIgnore(t,e){const o=this._deps.vacuum(),s=this._host.hass;if(o&&s){this._busy=!0,this._error=void 0,this._host.requestUpdate();try{await Kt(s,"vacuum_set_obstacle_ignore",o.entity_id,{x:t.x,y:t.y,obstacle_ignored:e}),fr(this._deps.current(),t)&&this._deps.close()}catch(e){fr(this._deps.current(),t)&&(this._error=ge(e,s))}finally{this._busy=!1,this._host.requestUpdate()}}}}class yr{constructor(){this._done=new Set,this._since=0,this._best=0,this._minutes=-1}update(t,e,o){if(!(t=>!!t&&["cleaning","paused","error"].includes(t.state))(e)||!t||t.empty)return this._done.clear(),this._current=void 0,this._best=0,void(this._minutes=-1);const s=t.activeAreas.length>0||t.activePoints.length>0,i=t.rooms.filter(t=>!t.hidden),r=s?[]:t.activeSegments.length?i.filter(e=>t.activeSegments.includes(e.id)):i;let a;if(t.robot){const[e,o]=t.toScreen(t.robot.x,t.robot.y);a=t.roomAt(e,o)||void 0}const n=Date.now();a!==this._current&&(void 0!==this._current&&n-this._since>=6e4&&this._done.add(this._current),this._current=a,this._since=n);for(const e of t.completedSegments)this._done.add(e);const l=r.map(t=>({id:t.id,name:t.name,area:t.area,state:t.id===a?"current":this._done.has(t.id)?"done":"todo"})),c=s?0:Math.round(r.reduce((t,e)=>t+e.area,0)),d=Number(e.attributes.cleaned_area??0),h=Number(e.attributes.cleaning_time);Number.isFinite(h)&&(h<this._minutes&&(this._best=0),this._minutes=h);const p={rooms:l,total:c,cleaned:d,ratio:c>0?Math.min(1,d/c):void 0},u=void 0===p.ratio?p:function(t,e,o){if(!o||!Number.isFinite(e)||t.total<=0)return t;if(null!==o.area_at&&e<o.area_at||(o.stall??0)>e)return t;const s=null===o.area_at?0:e-o.area_at,i=s>2?s-1:0,r=(o.stall??0)+i,a=o.repeats;if(null!==a&&a>1){const o=Math.min(1,t.cleaned/t.total),s=t.cleaned/Math.max(1,e-r),i=Math.min(a-1,r*s/(.6*t.total)),n=1!==t.rooms.length?void 0:o>=.6&&r>0?Math.min(a,2+Math.floor(i)):1;return{...t,ratio:Math.min(.99,(o+i)/a),passes:a,pass:n}}return null===a&&i>=5?{...t,extraPass:!0}:t}(p,h,o);return void 0===u.ratio?u:(this._best=Math.max(this._best,u.ratio),{...u,ratio:this._best})}}const wr=[{id:"clean",label:"section_clean",icon:ze,tag:"dc-clean-section"},{id:"edit",label:"section_edit",icon:Ze,tag:"dc-editor-section"},{id:"schedules",label:"section_schedules",icon:Te,tag:"dc-schedules-section"},{id:"settings",label:"section_settings",icon:Ne,tag:"dc-settings-section"},{id:"maintenance",label:"section_maintenance",icon:no,tag:"dc-maintenance-section"},{id:"history",label:"history",icon:Ue,tag:"dc-history-section"}];let xr=class extends yi{constructor(){super(...arguments),this._busy=!1}async _decide(t,e){if(this.device&&this.hass&&confirm(this.t(e))){this._busy=!0,this._error=void 0;try{await((t,e,o)=>t.callWS({type:`${Lt}/map/temporary`,entry_id:e,op:o}))(this.hass,this.device.entry_id,t)}catch(t){this._error=this.t("error_prefix",{error:ge(t,this.hass)})}finally{this._busy=!1}}}render(){const t=Ut(this.hass,this.device);return t?.attributes.has_temporary_map?B`
      <div class="banner">
        <div class="head">${lo(Ze,20)} <b>${this.t("temp_map_title")}</b></div>
        <p>${this.t("temp_map_text")}</p>
        ${this._error?B`<p class="error">${this._error}</p>`:Y}
        ${se(this.hass)?B`<div class="actions">
          <button class="btn primary" ?disabled=${this._busy} @click=${()=>this._decide("keep","temp_map_keep_confirm")}>
            ${this.t("temp_map_keep")}
          </button>
          <button class="btn" ?disabled=${this._busy} @click=${()=>this._decide("discard","temp_map_discard_confirm")}>
            ${this.t("temp_map_discard")}
          </button>
        </div>`:B`<p class="hint">${this.t("temp_map_admin_only")}</p>`}
      </div>
    `:Y}};xr.styles=c`
    .banner {
      padding: 10px 12px;
      border-radius: 14px;
      background: var(--card-background-color, #fff);
      border-left: 4px solid var(--primary-color);
      box-shadow: 0 2px 8px rgba(0, 0, 0, 0.3);
      font-size: 14px;
    }
    .head {
      display: flex;
      align-items: center;
      gap: 8px;
      color: var(--primary-color);
    }
    .head b {
      color: var(--primary-text-color);
    }
    p {
      margin: 6px 0 10px;
    }
    .error {
      color: var(--error-color, #db4437);
    }
    .actions {
      display: flex;
      gap: 8px;
      flex-wrap: wrap;
    }
    .btn {
      min-height: 36px;
      padding: 0 14px;
      border-radius: 18px;
      border: none;
      font: inherit;
      font-weight: 500;
      cursor: pointer;
      background: rgba(127, 127, 127, 0.09);
      background: color-mix(in srgb, var(--primary-text-color) 9%, transparent);
      color: var(--primary-text-color);
    }
    .btn.primary {
      background: var(--primary-color);
      color: var(--text-primary-color, #fff);
    }
    .btn[disabled] {
      opacity: 0.5;
    }
  `,s([bt({attribute:!1})],xr.prototype,"device",void 0),s([ft()],xr.prototype,"_busy",void 0),s([ft()],xr.prototype,"_error",void 0),xr=s([mt("dc-temp-map-banner")],xr);const $r=2e3;class kr{constructor(t,e){this._host=t,this._deps=e,this._gen=0,this._retryDelay=$r,this._paused=!1,this.reconnected=()=>{window.clearTimeout(this._retryTimer),this._retryDelay=$r,this._retryTimer=window.setTimeout(()=>this.subscribe(!0),1e3)},this._onVisibility=()=>{window.clearTimeout(this._hideTimer),document.hidden?this._hideTimer=window.setTimeout(()=>{document.hidden&&(this._paused=!0,window.clearTimeout(this._retryTimer),this._retryTimer=void 0,this._unsubscribe())},3e4):this._paused&&(this._paused=!1,this.subscribe(!0))},t.addController(this)}get active(){return!!this._unsub}get retrying(){return void 0!==this._retryTimer}hostConnected(){document.addEventListener("visibilitychange",this._onVisibility),this.subscribe(),document.hidden&&this._onVisibility()}hostDisconnected(){document.removeEventListener("visibilitychange",this._onVisibility),window.clearTimeout(this._hideTimer),this._paused=!1,this._unsubscribe(),window.clearTimeout(this._retryTimer),this._conn?.removeEventListener("ready",this.reconnected),this._conn=void 0}subscribe(t=!1){window.clearTimeout(this._retryTimer),this._retryTimer=void 0;const e=this._host.hass,o=this._deps.entry();if(!e||!o||!this._host.isConnected||this._paused)return;if(!t&&this._subscribedTo===o&&this._unsub)return;this._conn!==e.connection&&(this._conn?.removeEventListener("ready",this.reconnected),this._conn=e.connection,this._conn.addEventListener("ready",this.reconnected));const s=this._subscribedTo===o;this._unsubscribe(),this._subscribedTo=o,s||(this._deps.robotChanged(),this._retryDelay=$r);const i=++this._gen,r=((t,e,o,s)=>t.connection.subscribeMessage(s,{type:`${Lt}/map/subscribe`,entry_id:e,map_index:o}))(e,o,0,t=>{if(i===this._gen){if(t.reload)return this.reconnected();this._retryDelay=$r,this._deps.map(t)}});this._unsub=r,this._deps.opened(e,o),r.catch(()=>{i===this._gen&&(this._unsub=void 0,this._deps.failed(),this._retryTimer=window.setTimeout(()=>this.subscribe(!0),this._retryDelay),this._retryDelay=Math.min(2*this._retryDelay,6e4))})}_unsubscribe(){const t=this._unsub;this._unsub=void 0,this._gen++,this._deps.closed(),t?.then(t=>t()).catch(()=>{})}}class Cr{constructor(t,e){this._host=t,this._deps=e,this._onKey=t=>{if("Escape"===t.key)return t.preventDefault(),t.stopPropagation(),void this._deps.close();if("ArrowDown"!==t.key&&"ArrowUp"!==t.key)return;t.preventDefault();const e=this._host.renderRoot,o=[...e.querySelectorAll(".hold-menu button:not([disabled])")],s=(o.indexOf(e.activeElement)+("ArrowDown"===t.key?1:-1)+o.length)%o.length;o[s]?.focus()},t.addController(this)}hostConnected(){}run(t){const e=this._deps.t,o=this._deps.current(),s=this._deps.vacuum(),i=this._host.hass;if(this._deps.close(),!o||!s||!i)return;const[r,a]=o.mm,n=t=>t.catch(()=>{});if("clean"!==t&&"goto"!==t&&"spot"!==t||!_o(s)||confirm(e("replace_task_confirm")))switch(t){case"clean":n(Kt(i,"vacuum_clean_segment",s.entity_id,{segments:[o.room]}));break;case"goto":n(Kt(i,"vacuum_goto",s.entity_id,{x:r,y:a}));break;case"spot":n(Kt(i,"vacuum_clean_spot",s.entity_id,{points:[[r,a]],repeats:1}));break;case"router":n(Kt(i,"vacuum_set_router_position",s.entity_id,{x:r,y:a}));break;case"select":this._deps.withSection("clean",t=>t.selectRoom?.(o.room));break;case"settings":this._deps.withSection("edit",t=>t.openRoom?.(o.room))}}render(t){const e=this._deps.t,o=this._deps.preview(),s=!!o?.wifi,i=o??this._deps.live(),r=s?void 0:i?.rooms.find(e=>e.id===t.room&&!e.hidden),a=this._host.device?.capabilities?.wifi_map&&se(this._host.hass);if(s&&!a)return Y;const n=uo(this._deps.vacuum()),l=this._deps.mapSize(),c=l?.width??300,d=l?.height??300,h=Math.max(8,Math.min(t.x-110,c-228)),p=t.y+230>d?Math.max(8,t.y-230):t.y+12,u=(t,e,o)=>B`<button role="menuitem" ?disabled=${!n} @click=${()=>this.run(t)}>${lo(e,18)}<span>${o}</span></button>`;return B`
      <div class="hold-backdrop" @click=${()=>this._deps.close()} @contextmenu=${t=>t.preventDefault()}></div>
      <div class="hold-menu" role="menu" style="left:${h}px;top:${p}px" @keydown=${this._onKey}>
        ${r?B`<div class="hold-title">${r.name}</div>
              ${u("clean",ze,e("clean_this_room"))}
              ${this._deps.hasSection("clean")?u("select",Qe,e("add_to_selection")):Y}
              ${this._deps.hasSection("edit")?u("settings",Ne,e("room_menu_settings")):Y}
              <div class="hold-sep"></div>`:Y}
        ${s?Y:B`${u("goto",qe,e("go_here"))} ${u("spot",Le,e("clean_spot"))}`}
        ${a?u("router","M20.2,5.9L21,5.1C19.6,3.7 17.8,3 16,3C14.2,3 12.4,3.7 11,5.1L11.8,5.9C13,4.8 14.5,4.2 16,4.2C17.5,4.2 19,4.8 20.2,5.9M19.3,6.7C18.4,5.8 17.2,5.3 16,5.3C14.8,5.3 13.6,5.8 12.7,6.7L13.5,7.5C14.2,6.8 15.1,6.5 16,6.5C16.9,6.5 17.8,6.8 18.5,7.5L19.3,6.7M19,13H17V9H15V13H5A2,2 0 0,0 3,15V19A2,2 0 0,0 5,21H19A2,2 0 0,0 21,19V15A2,2 0 0,0 19,13M8,18H6V16H8V18M11.5,18H9.5V16H11.5V18M15,18H13V16H15V18Z",e("router_here")):Y}
      </div>
    `}}const Ar={"dc-editor-section":()=>import("./chunks/editor-section-DtLYN2zh.js"),"dc-schedules-section":()=>import("./chunks/schedules-section-B0zBEUqN.js"),"dc-settings-section":()=>import("./chunks/settings-section-BiXxPaWv.js"),"dc-history-section":()=>import("./chunks/history-section-CnrjKPQj.js")};class Mr{constructor(t){this._changed=t,this._loads=new Map,this._failed=new Set}load(t){const e=Ar[t];if(!e||customElements.get(t))return Promise.resolve(!0);let o=this._loads.get(t);return o||(o=e().then(()=>customElements.whenDefined(t)).then(()=>!0).catch(()=>(this._failed.add(t),!1)).finally(()=>this._changed()),this._loads.set(t,o)),o}ready(t){return!(Ar[t]&&!customElements.get(t))||(this.load(t),!1)}failed(t){return this._failed.has(t)}}const Sr=c`
  :host {
    display: block;
    padding: 16px;
    border-radius: var(--ha-card-border-radius, 12px);
    background: var(--ha-card-background, var(--card-background-color, #fff));
    border: var(--ha-card-border-width, 1px) solid var(--ha-card-border-color, var(--divider-color, #e0e0e0));
    box-shadow: var(--ha-card-box-shadow, none);
    color: var(--primary-text-color);
  }
  h3 {
    display: flex;
    align-items: center;
    gap: 8px;
    margin: 0 0 8px;
    font-size: 16px;
    font-weight: 500;
  }
  .row {
    display: flex;
    align-items: center;
    gap: 12px;
    width: 100%;
    padding: 10px 4px;
    border: none;
    border-top: 1px solid var(--divider-color);
    background: transparent;
    color: inherit;
    font: inherit;
    text-align: left;
    cursor: pointer;
  }
  .row:first-of-type {
    border-top: none;
  }
  .row .icon {
    color: var(--secondary-text-color);
    flex-shrink: 0;
  }
  .grow {
    flex: 1;
    min-width: 0;
  }
  .label {
    font-size: 12px;
    color: var(--secondary-text-color);
  }
  .value {
    font-size: 14px;
    font-weight: 500;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }
`,zr=(t,e)=>Ys(t,"open-section",e);class Lr extends yi{constructor(){super(...arguments),this.cooperative=!1,this._error=!1,this._stale=!1,this._obstacleNameOf=t=>br(this.hass,t),this._section="clean",this._obstaclePopup=new vr(this,{t:(t,e)=>this.t(t,e),vacuum:()=>this._vacuum,current:()=>this._obstacle,close:()=>this._obstacle=void 0}),this._locked=!1,this._tilted=!1,this._native=!1,this._tools=new xo(()=>this.requestUpdate(),()=>this.renderRoot?.querySelector(".tools")),this._nativeRef=null,this._nativeFeed=new Ko(()=>this.requestUpdate(),()=>this._feed.reconnected()),this._localFeed=new Io(()=>this.requestUpdate()),this._holdMenu=new Cr(this,{t:(t,e)=>this.t(t,e),vacuum:()=>this._vacuum,current:()=>this._hold,close:()=>this._hold=void 0,preview:()=>this._mapState.override?.model,live:()=>this._model,hasSection:t=>this._hasSections()&&this._sections.some(e=>e.id===t),withSection:(t,e)=>{this._withSection(t,e)},mapSize:()=>this._map?{width:this._map.clientWidth,height:this._map.clientHeight}:void 0}),this._tracker=new yr,this._roomStatesKey="",this._feed=new kr(this,{entry:()=>this.device?.entry_id,robotChanged:()=>{const t=this.device?.entry_id;this._locked=vo(t,"lock"),this._tilted=vo(t,"tilt"),this._native=vo(t,"native"),this._nativeFeed.clear(),this._localFeed.clear(),this._model=void 0,this._lastMap=void 0,this._obstacle=void 0,this._hold=void 0,this._error=!1,this._stale=!1},opened:(t,e)=>{this._syncNative(),this._localFeed.start(o=>((t,e,o)=>t.connection.subscribeMessage(o,{type:`${Lt}/local_map/subscribe`,entry_id:e}))(t,e,o))},closed:()=>{this._nativeFeed.stop(),this._localFeed.stop()},map:t=>{this._error=!1,this._stale=!1,this._lastMap=t,this._model=this._buildModel(t)},failed:()=>{this._nativeFeed.stop(),this._error=!this._model,this._stale=!!this._model}}),this._themeKey="",this._onBeforeUnload=t=>{this._sectionEl?.isDirty()&&(t.preventDefault(),t.returnValue="")},this._smallerOverride=new li(()=>this.requestUpdate()),this._loader=new Mr(()=>this.requestUpdate())}_buildModel(t){return new ls(t.map,Wt(t.map,t.names,this._vacuum),"docked"===this._vacuum?.state)}connectedCallback(){super.connectedCallback(),window.addEventListener("beforeunload",this._onBeforeUnload)}disconnectedCallback(){super.disconnectedCallback(),window.removeEventListener("beforeunload",this._onBeforeUnload),this._tools.set(!1)}willUpdate(t){(t.has("_model")||t.has("hass"))&&this._updateProgress();const e=t.get("_model");if(e&&this._model&&e.floorId!==this._model.floorId&&(this._hold=void 0,this._obstacle=void 0),t.has("device")?(this._feed.subscribe(),this._syncNative()):!t.has("hass")||this._feed.active||this._feed.retrying||this._feed.subscribe(),t.has("hass")&&this.hass){const t=((t,e)=>[t?.darkMode,t?.theme,e?.theme,e?.dark,e?.primaryColor,e?.accentColor].join(":"))(this.hass.themes,this.hass.selectedTheme);t!==this._themeKey&&(this._themeKey=t,this._palette=((t,e)=>{const o=getComputedStyle(t),s=hs(o,"--primary-text-color",e?"#e1e1e1":"#212121");return{wall:e?"#d5dae1":"#5d6775",wallSide:e?"#454b55":"#8f99a7",speck:e?"rgba(255, 255, 255, 0.28)":"rgba(40, 50, 65, 0.32)",slab:e?"#15181c":"#b9c0ca",cleaned:"#ffffff",cleanedOpacity:e?.14:.45,floor:ms(hs(o,"--secondary-text-color","#727272"),.16),carpet:ms(s,.18),rooms:e?ds:cs,selected:ms(hs(o,"--primary-color","#03a9f4"),.72),primary:hs(o,"--primary-color","#03a9f4"),error:hs(o,"--error-color","#db4437"),info:hs(o,"--info-color","#039be5"),path:ms(s,.55),text:s,background:hs(o,"--card-background-color",e?"#1c1c1c":"#ffffff")}})(this,!!this.hass.themes?.darkMode))}}updated(t){this._map!==this._mapView&&(this._mapView=this._map);for(const[e,o]of[["_hold",".hold-menu button:not([disabled])"],["_obstacle",".popup .banner-close"]]){if(!t.has(e))continue;const s=t.get(e);this[e]&&!s?(this._returnFocus=Oo(),this.renderRoot.querySelector(o)?.focus()):!this[e]&&s&&(this._returnFocus?.focus?.(),this._returnFocus=void 0)}}_overrideModel(t){const e=t.override?.model;return this._smallerOverride.forget(e),this._smallerOverride.model(e)}_updateProgress(){this._progress=this._tracker.update(this._model,this._vacuum,this._lastMap?.task);const t=this._progress?.rooms??[],e=t.map(t=>`${t.id}:${t.state}`).join(",");e!==this._roomStatesKey&&(this._roomStatesKey=e,this._roomStates=t.length?new Map(t.map(t=>[t.id,t.state])):void 0)}_hasSections(){return!0}_goSection(t){return t===this._currentSection||!!this.confirmLeave()&&(this._section=t,!0)}confirmLeave(){return!this._sectionEl?.isDirty()||confirm(this.t("unsaved_confirm"))}async _withSection(t,e){if(!this._goSection(t))return;zr(this,t);const o=wr.find(e=>e.id===t)?.tag;o&&!await this._loader.load(o)||(await this.updateComplete,this._sectionEl&&e(this._sectionEl))}_toggleLock(){this._locked=!this._locked,yo(this.device?.entry_id,"lock",this._locked)}_toggleTilt(){this._tilted=!this._tilted,yo(this.device?.entry_id,"tilt",this._tilted),this._syncNative()}_toggleNative(){this._native=!this._native,yo(this.device?.entry_id,"native",this._native),this._syncNative()}_syncNative(){const t=this._native&&!this._tilted&&!!this._mapCamera&&this._feed.active&&!!this.hass&&!!this.device,e=this.hass,o=this.device?.entry_id;this._nativeFeed.sync(t,t=>((t,e,o)=>t.connection.subscribeMessage(o,{type:`${Lt}/map/native/subscribe`,entry_id:e}))(e,o,t)),this._native||this._nativeFeed.clear()}get _mapCamera(){return this.device?.entities.camera?.map_map}_nativeImage(t,e){const o=(t=>t.enabled&&!t.tilted&&!t.preview&&!t.editingZones)({enabled:this._native,tilted:this._tilted,preview:!!e.override||t!==this._model,editingZones:e.hideRestrictions}),s=o?((t,e)=>!t||t.empty||t.wifi||!e?null:e.mapId===t.mapId?e:null)(t,this._nativeFeed.frame):null;return Go(s,this._nativeRef)||(this._nativeRef=s),this._nativeRef}get _vacuum(){return Ut(this.hass,this.device)}get _showOrder(){const t=this.device?.entities.switch?.cleaning_sequence;return!!t&&"on"===this.hass?.states[t]?.state}get _sections(){const t=this.tabs?.length?wr.filter(t=>this.tabs.includes(t.id)):wr;return t.length?t:wr}get _mapState(){return this._sectionEl?.stableMapState()??xi}_sectionLook(){return{console:!1,wide:!1}}get _currentSection(){const t=this._sections;return t.some(t=>t.id===this._section)?this._section:t[0].id}_renderSection(){const t=this._currentSection,{tag:e}=this._sections.find(e=>e.id===t);if(!this._loader.ready(e))return this._loader.failed(e)?B`<div class="section-failed" role="alert">
            <span>${this.t("tab_load_failed")}</span>
            <button class="banner-close" @click=${()=>location.reload()}>${this.t("reload")}</button>
          </div>`:ho(this.t("loading"));const o=`${e}:${this.device?.entry_id}`;if(this._sectionCache?.key!==o){const t=document.createElement(e);t.classList.add("section"),this._sectionCache={key:o,el:t}}const s=this._sectionCache.el,i=this._sectionLook();return s.toggleAttribute("console",i.console),s.toggleAttribute("wide",i.wide),s.hass=this.hass,s.device=this.device,s.model=this._model,s.mapView=this._mapView,s.localFloor=No(this._localFeed.floors,this._model?.floorId),s}_renderStatus(t){const e=t.attributes,o=e.battery_level??e.battery,s=this.hass?.formatEntityState?.(t)??t.state;return B`
      <div class="status">
        <span class="chip state">${s}</span>
        ${null!=o?B`<span class="chip">${lo("M16.67,4H15V2H9V4H7.33A1.33,1.33 0 0,0 6,5.33V20.67C6,21.4 6.6,22 7.33,22H16.67A1.33,1.33 0 0,0 18,20.67V5.33C18,4.6 17.4,4 16.67,4Z",16)} ${o} %</span>`:Y}
        ${e.cleaned_area?B`<span class="chip">${lo("M10,5V10H9V5H5V13H9V12H10V17H9V14H5V19H12V17H13V19H19V17H21V21H3V3H21V15H19V10H13V15H12V9H19V5H10Z",16)} ${e.cleaned_area} m²</span>`:Y}
        ${e.cleaning_time?B`<span class="chip">${lo("M12,20A7,7 0 0,1 5,13A7,7 0 0,1 12,6A7,7 0 0,1 19,13A7,7 0 0,1 12,20M19.03,7.39L20.45,5.97C20,5.46 19.55,5 19.04,4.56L17.62,6C16.07,4.74 14.12,4 12,4A9,9 0 0,0 3,13A9,9 0 0,0 12,22C17,22 21,17.97 21,13C21,10.88 20.26,8.93 19.03,7.39M11,14H13V8H11M15,1H9V3H15V1Z",16)} ${e.cleaning_time} min</span>`:Y}
        ${void 0!==this._progress?.ratio?B`<span class="chip">${lo(ze,16)} ${Math.round(100*this._progress.ratio)} %</span>`:Y}
      </div>
    `}_renderMapLayer(t,e=!0){const o=this._vacuum,s=this._mapState,i=this._overrideModel(s)??this._model,r=No(this._localFeed.floors,i?.floorId);return B`
      ${i&&!i.empty?B`<dc-map-view
            .model=${i}
            .preview=${!!s.override}
            .palette=${this._palette}
            .selected=${s.selected}
            .shapes=${s.shapes}
            .hideRestrictions=${s.hideRestrictions}
            .showOrder=${this._showOrder}
            .orderOverride=${s.order}
            .cooperative=${this.cooperative}
            .locked=${this._locked}
            .tilted=${this._tilted}
            .native=${this._nativeImage(i,s)}
            .background=${s.background??r.background??null}
            .cleaningZones=${Vo(r)}
            .hintTouch=${this.t("hint_two_fingers")}
            .hintWheel=${this.t("hint_ctrl_wheel")}
            .deleteLabel=${this.t("delete")}
            .obstacleLabel=${this.t("obstacle_label")}
            .renderFailedLabel=${this.t("map_error")}
            .obstacleName=${this._obstacleNameOf}
            @map-tap=${t=>this._sectionEl?.onMapTap(t.detail)}
            @shape-change=${t=>this._sectionEl?.onShapeChange(t.detail)}
            @shape-delete=${t=>this._sectionEl?.onShapeDelete(t.detail)}
            @shape-tap=${t=>this._sectionEl?.onShapeTap(t.detail.shape,t.detail.mm)}
            @map-too-large=${()=>{const t=s.override?.model;t?this._smallerOverride.shrink(t):this._lastMap&&(this._model=this._buildModel(this._lastMap))}}
            @obstacle-tap=${t=>{this._obstacle=t.detail,this._obstaclePopup.opened(!!s.override)}}
            @map-hold=${t=>{const e=s.override?.model;e&&!e.wifi||(bo("medium"),this._hold=t.detail)}}
            .roomStates=${this._roomStates}
          ></dc-map-view>`:this._error||i?B`<div class="message">${this._error?this.t("map_error"):this.t("empty_map")}</div>`:(l=this.t("loading_map"),B`<div class="skeleton-map" role="status" aria-label=${l}>
    <div class="skeleton-plan" aria-hidden="true">
      ${co.map(([t,e,o,s],i)=>B`<span class="skeleton-block" style="left:${t}%;top:${e}%;width:${o}%;height:${s}%;--i:${i}"></span>`)}
    </div>
  </div>`)}
      ${this._stale&&!s.override?B`<div class="chip stale" role="status">${this.t("map_stale")}</div>`:Y}
      ${s.override?B`<div class="banner">
            <span>${s.override.label}</span>
            <button class="banner-close" @click=${()=>this._sectionEl?.onOverrideClose()}>${lo(De,18)} ${this.t("back_to_live")}</button>
          </div>`:o?B`<div class="top ${e?"":"full"}">
              ${t?this._renderStatus(o):Y}
              <dc-error-banner .hass=${this.hass} .device=${this.device}></dc-error-banner>
              <dc-temp-map-banner .hass=${this.hass} .device=${this.device}></dc-temp-map-banner>
            </div>`:Y}
      ${this._obstacle?this._obstaclePopup.render(this._obstacle):Y}
      ${this._hold?this._holdMenu.render(this._hold):Y}
      ${e?(a={open:this._tools.open,active:this._locked||this._tilted||this._native&&!!this._mapCamera,label:this.t("map_tools"),onToggle:()=>{bo("light"),this._tools.set(!this._tools.open)},onClose:()=>{this._tools.set(!1),this.renderRoot.querySelector(".tools .menu")?.focus()}},n=this._mapButtonList("fab"),B`
    <div class="tools ${a.open?"open":""}" style="--n:${n.length}" @keydown=${t=>{"Escape"===t.key&&a.open&&(t.preventDefault(),t.stopPropagation(),a.onClose())}}>
      <button
        class="fab menu"
        title=${a.label}
        aria-label=${a.label}
        aria-expanded=${a.open?"true":"false"}
        aria-controls="map-tools-items"
        @click=${a.onToggle}
      >
        <span class="bars" aria-hidden="true"><i></i><i></i><i></i></span>
        ${a.active&&!a.open?B`<span class="dot" aria-hidden="true"></span>`:Y}
      </button>
      <div id="map-tools-items" class="tools-items" ?inert=${!a.open}>
        ${n.map((t,e)=>B`<div class="tool" style="--i:${e}">${t}</div>`)}
      </div>
    </div>
  `):Y}
    `;var a,n,l}_renderMapButtons(t){return this._mapButtonList(t)}_mapButtonList(t){const e=[B`<button class=${t} title=${this.t("locate_robot")} @click=${()=>this._map?.locate()}>${lo("M12,8A4,4 0 0,1 16,12A4,4 0 0,1 12,16A4,4 0 0,1 8,12A4,4 0 0,1 12,8M3.05,13H1V11H3.05C3.5,6.83 6.83,3.5 11,3.05V1H13V3.05C17.17,3.5 20.5,6.83 20.95,11H23V13H20.95C20.5,17.17 17.17,20.5 13,20.95V23H11V20.95C6.83,20.5 3.5,17.17 3.05,13M12,5A7,7 0 0,0 5,12A7,7 0 0,0 12,19A7,7 0 0,0 19,12A7,7 0 0,0 12,5Z")}</button>`,B`<button class="${t} lock ${this._locked?"on":""}" title=${this.t("lock_map")} aria-pressed=${this._locked?"true":"false"} @click=${this._toggleLock}>
        ${lo(this._locked?"M12,17A2,2 0 0,0 14,15C14,13.89 13.1,13 12,13A2,2 0 0,0 10,15A2,2 0 0,0 12,17M18,8A2,2 0 0,1 20,10V20A2,2 0 0,1 18,22H6A2,2 0 0,1 4,20V10C4,8.89 4.9,8 6,8H7V6A5,5 0 0,1 12,1A5,5 0 0,1 17,6V8H18M12,3A3,3 0 0,0 9,6V8H15V6A3,3 0 0,0 12,3Z":"M18 1C15.24 1 13 3.24 13 6V8H4C2.9 8 2 8.89 2 10V20C2 21.11 2.9 22 4 22H16C17.11 22 18 21.11 18 20V10C18 8.9 17.11 8 16 8H15V6C15 4.34 16.34 3 18 3C19.66 3 21 4.34 21 6V8H23V6C23 3.24 20.76 1 18 1M10 13C11.1 13 12 13.89 12 15C12 16.11 11.11 17 10 17C8.9 17 8 16.11 8 15C8 13.9 8.9 13 10 13Z")}
      </button>`,B`<button class="${t} tilt ${this._tilted?"on":""}" title=${this.t("view_3d")} aria-pressed=${this._tilted?"true":"false"} @click=${this._toggleTilt}>
        <span class="tilt-text">${this._tilted?"2D":"3D"}</span>
      </button>`];return this._mapCamera&&e.push(B`<button class="${t} native ${this._native?"on":""}" title=${this.t("map_native")} aria-pressed=${this._native?"true":"false"} @click=${this._toggleNative}>
          ${lo("M19,19H5V5H19M19,3H5A2,2 0 0,0 3,5V19A2,2 0 0,0 5,21H19A2,2 0 0,0 21,19V5A2,2 0 0,0 19,3M13.96,12.29L11.21,15.83L9.25,13.47L6.5,17H17.5L13.96,12.29Z")}
        </button>`),e}}s([bt({attribute:!1})],Lr.prototype,"device",void 0),s([bt({attribute:!1})],Lr.prototype,"tabs",void 0),s([bt({type:Boolean})],Lr.prototype,"cooperative",void 0),s([ft()],Lr.prototype,"_model",void 0),s([ft()],Lr.prototype,"_error",void 0),s([ft()],Lr.prototype,"_stale",void 0),s([ft()],Lr.prototype,"_palette",void 0),s([ft()],Lr.prototype,"_section",void 0),s([ft()],Lr.prototype,"_mapView",void 0),s([ft()],Lr.prototype,"_obstacle",void 0),s([ft()],Lr.prototype,"_locked",void 0),s([ft()],Lr.prototype,"_tilted",void 0),s([ft()],Lr.prototype,"_native",void 0),s([ft()],Lr.prototype,"_progress",void 0),s([ft()],Lr.prototype,"_hold",void 0),s([vt("dc-map-view")],Lr.prototype,"_map",void 0),s([vt(".section")],Lr.prototype,"_sectionEl",void 0);const Tr=t=>{const e=t.target?.closest?.('[role="tab"]'),o=e?.parentElement;if(!e||!o)return;const s=Array.from(o.querySelectorAll(':scope > [role="tab"]')),i=((t,e,o)=>{if(o<=0)return-1;switch(t){case"ArrowRight":return(e+1)%o;case"ArrowLeft":return(e-1+o)%o;case"Home":return 0;case"End":return o-1;default:return-1}})(t.key,s.indexOf(e),s.length);i<0||(t.preventDefault(),s[i].focus(),s[i].click())};let Hr=class extends Lr{constructor(){super(...arguments),this.variant="full",this.autoHeight=!1}_hasSections(){return"full"===this.variant}_call(t,e){this.hass&&Bt(this.hass,t,e.entity_id).catch(()=>{})}_renderCompact(t){const e=mo(t);return B`<div class="compact">
      <button class="cbtn main" ?disabled=${!e.main.enabled} @click=${()=>this._call(e.main.service,t)}>
        ${lo(e.main.icon)} ${this.t(e.main.label)}
      </button>
      <button class="cbtn" title=${this.t("stop")} aria-label=${this.t("stop")} ?disabled=${!e.stop.enabled} @click=${()=>this._call("stop",t)}>${lo(io)}</button>
      ${e.dock.visible?B`<button class="cbtn" title=${this.t("dock")} aria-label=${this.t("dock")} ?disabled=${!e.dock.enabled} @click=${()=>this._call("return_to_base",t)}>
            ${lo(Fe)}
          </button>`:Y}
    </div>`}_renderControls(){const t=this._vacuum;return B`<div class="controls">
      ${this._sections.length>1?B`<nav class="tabs" role="tablist" @keydown=${Tr}>
            ${this._sections.map(t=>{const e=this._currentSection===t.id;return B`<button
                role="tab"
                aria-selected=${e?"true":"false"}
                aria-controls="panel"
                tabindex=${e?0:-1}
                class=${e?"on":""}
                @click=${()=>this._goSection(t.id)}
              >
                ${lo(t.icon,18)}<span>${this.t(t.label)}</span>
              </button>`})}
          </nav>`:Y}
      <div class="scroll" id="panel" role="tabpanel">${t?this._renderSection():Y}</div>
    </div>`}render(){if(!this.device)return ho(this.t("loading"));const t=this._vacuum,e=this._mapState.override?.model??this._model,o=!!e&&Math.round(e.rotation/90)%2!=0,[s,i]=e?o?[e.bounds.h,e.bounds.w]:[e.bounds.w,e.bounds.h]:[1,1],r=this.autoHeight&&e&&!e.empty?`aspect-ratio:${s} / ${i+12}`:"";return B`
      <div class="layout" @map-state-changed=${()=>this.requestUpdate()}>
        <div class="map-area" style=${r}>${this._renderMapLayer(!0)}</div>
        ${"map"===this.variant?Y:"compact"===this.variant?t?this._renderCompact(t):Y:this._renderControls()}
      </div>
    `}};Hr.styles=[$o,c`
      :host {
        display: flex;
        flex-direction: column;
        min-height: 0;
        color: var(--primary-text-color);
        container-type: inline-size;
      }
      .layout {
        flex: 1;
        min-height: 0;
        display: flex;
        flex-direction: column;
      }
      .map-area {
        position: relative;
        flex: 1;
        min-height: 240px;
      }
      .controls {
        display: flex;
        flex-direction: column;
        border-top: 1px solid var(--divider-color);
        max-height: 55%;
        min-height: 0;
        box-sizing: border-box;
      }
      /* Onglets fixes : seul le contenu de l'onglet défile. */
      .scroll {
        flex: 1;
        min-height: 0;
        overflow-y: auto;
        padding: 12px 16px 16px;
      }
      /* Hauteur automatique : la carte suit la forme du logement, tout s'affiche. */
      :host([auto-height]) .map-area {
        flex: none;
        min-height: 260px;
        max-height: 70vh;
      }
      :host([auto-height]) .controls {
        max-height: none;
      }
      :host([auto-height]) .scroll {
        overflow: visible;
      }
      .compact {
        display: flex;
        gap: 8px;
        padding: 10px 12px;
        border-top: 1px solid var(--divider-color);
      }
      .cbtn {
        display: inline-flex;
        align-items: center;
        justify-content: center;
        gap: 6px;
        min-width: 44px;
        height: 40px;
        border-radius: 20px;
        border: none;
        font: inherit;
        font-weight: 500;
        cursor: pointer;
        background: rgba(127, 127, 127, 0.09);
        background: color-mix(in srgb, var(--primary-text-color) 9%, transparent);
        color: var(--primary-text-color);
      }
      .cbtn[disabled] {
        opacity: 0.38;
        cursor: default;
      }
      .cbtn.main {
        flex: 1;
        background: var(--primary-color);
        color: var(--text-primary-color, #fff);
      }
      .tabs {
        display: flex;
        flex-shrink: 0;
        gap: 4px;
        border-bottom: 1px solid var(--divider-color);
        padding: 0 8px;
      }
      .tabs button {
        flex: 1;
        min-width: 0;
        display: inline-flex;
        flex-direction: column;
        align-items: center;
        justify-content: center;
        gap: 2px;
        padding: 8px 2px 6px;
        border: none;
        border-bottom: 2px solid transparent;
        background: transparent;
        color: var(--secondary-text-color);
        font: inherit;
        font-size: 11px;
        cursor: pointer;
        white-space: nowrap;
      }
      .tabs button span {
        max-width: 100%;
        overflow: hidden;
        text-overflow: ellipsis;
      }
      .tabs button.on {
        color: var(--primary-color);
        border-bottom-color: var(--primary-color);
        font-weight: 500;
      }
      /* Écran large (PC, tablette paysage) : commandes en colonne à droite. */
      @container (min-width: 820px) {
        .layout {
          flex-direction: row;
        }
        :host([auto-height]) .layout {
          align-items: flex-start;
        }
        :host([auto-height]) .map-area {
          flex: 1;
          max-height: none;
        }
        .controls {
          width: 400px;
          max-height: none;
          flex-shrink: 0;
          border-top: none;
          border-left: 1px solid var(--divider-color);
        }
      }
    `],s([bt()],Hr.prototype,"variant",void 0),s([bt({type:Boolean,reflect:!0,attribute:"auto-height"})],Hr.prototype,"autoHeight",void 0),Hr=s([mt("dc-vacuum-view")],Hr);class Er{constructor(t){this._host=t,this.devices=[],this._state="idle"}ensure(t){t&&"idle"===this._state&&(this._state="loading",Ht(t,()=>this._host.isConnected).then(t=>{t?(this.devices=t,this._state="done",this._host.requestUpdate()):this._state="idle"}))}}class Dr extends pt{constructor(){super(...arguments),this._list=new Er(this),this._label=t=>({entry_id:this._t("editor_device"),selector:this._t("editor_selector"),...this.labels()}[t.name]??t.name),this._helper=t=>this.helpers()[t.name]}helpers(){return{}}schemaKey(){return""}setConfig(t){this._config=t}willUpdate(){this._list.ensure(this.hass)}_t(t){return zt(this.hass,t)}_schema(){const t=this._list.devices,e=`${t.map(t=>`${t.entry_id}:${t.name}`).join(",")}|${this.hass?.language}|${this.schemaKey()}`;if(this._schemaCache?.key!==e){const o=t.length>1?[{name:"entry_id",selector:{select:{mode:"dropdown",options:t.map(t=>({value:t.entry_id,label:t.name}))}}},{name:"selector",selector:{boolean:{}}}]:[];this._schemaCache={key:e,schema:[...o,...this.fields()]}}return this._schemaCache.schema}_changed(t){const e={...t.detail.value};e.entry_id||delete e.entry_id,!1!==e.selector&&delete e.selector,this.clean(e),Ys(this,"config-changed",{config:e})}render(){return this.hass&&this._config&&St(this,this.hass)?B`<ha-form
      .hass=${this.hass}
      .data=${{selector:!0,...this.defaults,...this._config}}
      .schema=${this._schema()}
      .computeLabel=${this._label}
      .computeHelper=${this._helper}
      @value-changed=${this._changed}
    ></ha-form>`:Y}}s([bt({attribute:!1})],Dr.prototype,"hass",void 0),s([ft()],Dr.prototype,"_config",void 0);let Nr=class extends Dr{constructor(){super(...arguments),this.defaults={variant:"full"}}schemaKey(){return this._config?.variant??"full"}fields(){return[{name:"variant",selector:{select:{mode:"list",options:[{value:"full",label:this._t("variant_full")},{value:"compact",label:this._t("variant_compact")},{value:"map",label:this._t("variant_map")}]}}},..."full"===(this._config?.variant??"full")?[{name:"tabs",selector:{select:{multiple:!0,mode:"list",options:wr.map(t=>({value:t.id,label:this._t(t.label)}))}}}]:[],{name:"height",selector:{text:{}}}]}labels(){return{variant:this._t("editor_variant"),tabs:this._t("editor_tabs"),height:this._t("editor_height")}}helpers(){return{tabs:this._t("editor_tabs_help"),height:this._t("editor_height_help"),selector:this._t("editor_selector_help")}}clean(t){t.height||delete t.height,t.tabs?.length&&"full"===t.variant||delete t.tabs}};Nr=s([mt("dreame-control-card-editor")],Nr);let Vr=class extends pt{constructor(){super(...arguments),this._list=new Me(this,()=>this._config?.entry_id),this._choice=new ye("card",()=>this.requestUpdate())}get _devices(){return this._list.devices}setConfig(t){if(!t)throw new Error("Invalid configuration");if(t.variant&&!["full","map","compact"].includes(t.variant))throw new Error("variant must be full, map or compact");this._config=t,this._choice.load(t.entry_id,!1!==t.selector)}static getStubConfig(){return{variant:"full"}}static getConfigElement(){return document.createElement("dreame-control-card-editor")}getCardSize(){return"map"===this._config?.variant?5:8}getGridOptions(){const t=this._config?.variant??"full";return this._config?.height?"full"===t?{columns:12,rows:8,min_columns:6,min_rows:5}:{columns:6,rows:"map"===t?4:5,min_columns:3,min_rows:3}:{columns:"full"===t?12:6,rows:"auto",min_columns:3}}_chooseRobot(t){const e=this.renderRoot.querySelector("dc-vacuum-view");e&&!e.confirmLeave()||this._choice.choose(t)}render(){const t=this._config,e=this._devices??[],o=this._choice.pick(e),s=t?.variant??"full",i=!1!==t?.selector&&e.length>1,r=St(this,this.hass);return this._devices&&r?o?B`
      <ha-card style=${t?.height?`height:${t.height}`:""}>
        ${i?B`<div class="robots" role="tablist" aria-label=${zt(this.hass,"device")} @keydown=${Tr}>
              ${e.map(t=>B`<button
                  role="tab"
                  aria-selected=${t===o}
                  aria-controls="robot-panel"
                  tabindex=${t===o?0:-1}
                  class=${t===o?"on":""}
                  @click=${()=>this._chooseRobot(t.entry_id)}
                >
                  ${lo(eo,18)}<span>${t.name}</span>
                </button>`)}
            </div>`:Y}
        <dc-vacuum-view
          id="robot-panel"
          role=${i?"tabpanel":Y}
          .hass=${this.hass}
          .device=${o}
          .variant=${s}
          .tabs=${t?.tabs}
          .autoHeight=${!t?.height}
          .cooperative=${!0}
        ></dc-vacuum-view>
      </ha-card>
    `:B`<ha-card class="missing">${zt(this.hass,this._devices.length?"device_not_found":"no_device")}</ha-card>`:B`<ha-card>${ho(zt(this.hass,"loading"))}</ha-card>`}};Vr.styles=c`
    ${po}
    .missing {
      padding: 16px;
      color: var(--secondary-text-color);
    }
    ha-card {
      display: flex;
      flex-direction: column;
      overflow: hidden;
    }
    dc-vacuum-view {
      flex: 1;
    }
    /* Sélecteur de robot : une pastille par robot, défilante si nombreux. */
    .robots {
      display: flex;
      gap: 8px;
      padding: 10px 12px 2px;
      overflow-x: auto;
      scrollbar-width: none;
      flex-shrink: 0;
    }
    .robots button {
      display: inline-flex;
      align-items: center;
      gap: 6px;
      flex-shrink: 0;
      height: 34px;
      padding: 0 14px;
      border-radius: 17px;
      border: 1px solid var(--divider-color);
      background: transparent;
      color: var(--primary-text-color);
      font: inherit;
      font-size: 13px;
      font-weight: 500;
      cursor: pointer;
    }
    .robots button.on {
      border-color: transparent;
      color: var(--primary-color);
      background: rgba(3, 169, 244, 0.16);
      background: color-mix(in srgb, var(--primary-color) 16%, transparent);
    }
  `,s([bt({attribute:!1})],Vr.prototype,"hass",void 0),s([ft()],Vr.prototype,"_config",void 0),Vr=s([mt("dreame-control-card")],Vr);const Rr=2*Math.PI*46;let Pr=class extends pt{constructor(){super(...arguments),this.battery=0,this.activity="idle"}render(){const t=Math.max(0,Math.min(100,this.battery));return B`<svg viewBox="0 0 100 100" aria-hidden="true">
      <circle class="track" cx="50" cy="50" r=${46} />
      <circle
        class="level"
        cx="50"
        cy="50"
        r=${46}
        stroke=${t>50?"var(--success-color, #43a047)":t>20?"var(--warning-color, #ffa600)":"var(--error-color, #db4437)"}
        stroke-dasharray="${Rr*t/100} ${Rr}"
        transform="rotate(-90 50 50)"
      />
      <circle class="spin" cx="50" cy="50" r=${40} />
      ${K`
        <g class="robot">
          <circle cx="50" cy="50" r="30" class="body" />
          <path d="M 28 40 A 24 24 0 0 1 72 40" class="bumper" />
          <circle cx="50" cy="44" r="8" class="lidar" />
          <circle cx="50" cy="44" r="3.5" class="lidar-dot" />
          <rect x="44" y="62" width="12" height="5" rx="2.5" class="button" />
        </g>`}
    </svg>`}};Pr.styles=c`
    :host {
      display: block;
      width: 84px;
      height: 84px;
      flex-shrink: 0;
    }
    svg {
      width: 100%;
      height: 100%;
    }
    circle {
      fill: none;
    }
    .track {
      stroke: rgba(127, 127, 127, 0.12);
      stroke: color-mix(in srgb, var(--primary-text-color) 12%, transparent);
      stroke-width: 5;
    }
    .level {
      stroke-width: 5;
      stroke-linecap: round;
      transition: stroke-dasharray 0.6s;
    }
    .spin {
      stroke: var(--primary-color);
      stroke-width: 2;
      stroke-dasharray: 10 14;
      opacity: 0;
      transform-origin: 50px 50px;
    }
    :host([activity="cleaning"]) .spin {
      opacity: 0.8;
      animation: spin 4s linear infinite;
    }
    :host([activity="charging"]) .level {
      animation: pulse 2s ease-in-out infinite;
    }
    @media (prefers-reduced-motion: reduce) {
      :host([activity="cleaning"]) .spin,
      :host([activity="charging"]) .level {
        animation: none;
      }
    }
    .body {
      fill: var(--card-background-color, #fff);
      stroke: rgba(127, 127, 127, 0.35);
      stroke: color-mix(in srgb, var(--primary-text-color) 35%, transparent);
      stroke-width: 2;
    }
    :host([activity="error"]) .body {
      stroke: var(--error-color, #db4437);
    }
    .bumper {
      fill: none;
      stroke: rgba(127, 127, 127, 0.45);
      stroke: color-mix(in srgb, var(--primary-text-color) 45%, transparent);
      stroke-width: 3;
      stroke-linecap: round;
    }
    .lidar {
      fill: rgba(127, 127, 127, 0.12);
      fill: color-mix(in srgb, var(--primary-text-color) 12%, var(--card-background-color, #fff));
      stroke: rgba(127, 127, 127, 0.35);
      stroke: color-mix(in srgb, var(--primary-text-color) 35%, transparent);
      stroke-width: 1.5;
    }
    .lidar-dot {
      fill: var(--primary-color);
    }
    .button {
      fill: rgba(127, 127, 127, 0.3);
      fill: color-mix(in srgb, var(--primary-text-color) 30%, transparent);
    }
    @keyframes spin {
      to {
        transform: rotate(360deg);
      }
    }
    @keyframes pulse {
      50% {
        opacity: 0.45;
      }
    }
  `,s([bt({type:Number})],Pr.prototype,"battery",void 0),s([bt({reflect:!0})],Pr.prototype,"activity",void 0),Pr=s([mt("dc-robot-ring")],Pr);let Ir=class extends pt{_progressDetail(t,e){const o=(t,e)=>zt(this.hass,t,e),s=o("progress_remaining",{area:e});if(t.extraPass)return o("progress_extra_pass");if(!t.passes)return s;if(void 0===t.pass)return o("progress_passes",{passes:t.passes});const i=o("progress_pass",{pass:t.pass,passes:t.passes});return t.pass>1?i:`${i} · ${s}`}_renderProgress(t){const e=void 0!==t.ratio?Math.round(100*t.ratio):void 0,o=Math.max(0,Math.round(t.total-t.cleaned));return B`<div class="progress">
      <div class="progress-head">
        <span>${((t,e)=>zt(this.hass,t,e))("progress_title")}</span>
        <span class="sub">
          ${void 0!==e?B`<b>${e} %</b> · ${this._progressDetail(t,o)}`:B`${t.cleaned} m²`}
        </span>
      </div>
      ${void 0!==e?B`<div class="bar"><div style="width:${e}%"></div></div>`:Y}
      ${t.rooms.length?B`<div class="rooms">
            ${t.rooms.map(t=>B`<span class="room ${t.state}">
                ${"done"===t.state?"✓ ":"current"===t.state?B`<i class="dot"></i>`:Y}${t.name}
              </span>`)}
          </div>`:Y}
    </div>`}render(){const t=Ut(this.hass,this.device);if(!t)return Y;const e=t.attributes,o=Number(e.battery_level??e.battery??0),s="cleaning"===t.state?"cleaning":"error"===t.state?"error":e.charging||"charging"===e.status?"charging":"idle",i=t=>zt(this.hass,t);return B`
      <div class="hero">
        <dc-robot-ring .battery=${o} .activity=${s}></dc-robot-ring>
        <div class="grow">
          <div class="name">${this.device?.name}</div>
          <div class="big">${this.hass?.formatEntityState?.(t)??t.state}</div>
        </div>
      </div>
      <div class="stats">
        <div><span class="num">${o}</span><span class="unit">%</span><div class="label">${i("battery")}</div></div>
        <div><span class="num">${e.cleaned_area??0}</span><span class="unit">m²</span><div class="label">${i("area")}</div></div>
        <div><span class="num">${e.cleaning_time??0}</span><span class="unit">min</span><div class="label">${i("duration")}</div></div>
      </div>
      ${this.progress?this._renderProgress(this.progress):Y}
    `}};Ir.styles=[Sr,c`
      .hero {
        display: flex;
        align-items: center;
        gap: 16px;
      }
      .name {
        font-size: 13px;
        color: var(--secondary-text-color);
      }
      .big {
        font-size: 22px;
        font-weight: 500;
        line-height: 1.25;
      }
      .stats {
        display: grid;
        grid-template-columns: repeat(3, 1fr);
        margin-top: 14px;
        padding-top: 12px;
        border-top: 1px solid var(--divider-color);
        text-align: center;
      }
      .stats > div + div {
        border-left: 1px solid var(--divider-color);
      }
      .num {
        font-size: 22px;
        font-weight: 500;
      }
      .unit {
        margin-left: 2px;
        font-size: 13px;
        color: var(--secondary-text-color);
      }
      .progress {
        margin-top: 14px;
        padding-top: 12px;
        border-top: 1px solid var(--divider-color);
        display: flex;
        flex-direction: column;
        gap: 8px;
      }
      .progress-head {
        display: flex;
        justify-content: space-between;
        gap: 8px;
        font-size: 14px;
        font-weight: 500;
      }
      .progress-head .sub {
        font-weight: 400;
        color: var(--secondary-text-color);
      }
      .bar {
        height: 6px;
        border-radius: 3px;
        background: rgba(3, 169, 244, 0.18);
        background: color-mix(in srgb, var(--primary-color) 18%, transparent);
        overflow: hidden;
      }
      .bar > div {
        height: 100%;
        border-radius: 3px;
        background: var(--primary-color);
        transition: width 0.6s ease;
      }
      .rooms {
        display: flex;
        flex-wrap: wrap;
        gap: 6px;
      }
      .room {
        display: inline-flex;
        align-items: center;
        gap: 4px;
        padding: 3px 10px;
        border-radius: 12px;
        font-size: 12px;
        border: 1px solid var(--divider-color);
        color: var(--secondary-text-color);
      }
      .room.done {
        color: var(--success-color, #43a047);
        border-color: rgba(67, 160, 71, 0.4);
        border-color: color-mix(in srgb, var(--success-color, #43a047) 40%, transparent);
      }
      .room.current {
        color: var(--primary-color);
        border-color: var(--primary-color);
        font-weight: 500;
      }
      .dot {
        width: 7px;
        height: 7px;
        border-radius: 50%;
        background: currentColor;
      }
    `],s([bt({attribute:!1})],Ir.prototype,"hass",void 0),s([bt({attribute:!1})],Ir.prototype,"device",void 0),s([bt({attribute:!1})],Ir.prototype,"progress",void 0),Ir=s([mt("dc-status-card")],Ir);const Or="Dreame Control",jr="dc:set:",Ur=t=>{const e=null==t?[]:Array.isArray(t)?t:[t];return e.every(t=>!!t&&"object"==typeof t&&!Array.isArray(t))?e:void 0},Fr="dc-schedules-changed",Wr=()=>window.dispatchEvent(new Event(Fr)),qr=(t,e,o)=>null!=t&&e&&e.mapId!==e.floorId&&t===e.mapId&&o?.length&&!o.includes(t)?e.floorId:t,Zr=(t,e)=>`${t} ${e}`,Br=(t,e)=>t?.name?.trim()||e,Kr=(t,e)=>[].concat(e).some(e=>t.name===Zr(e,t.time))?"":t.name,Gr=(t,e)=>t.filter(t=>{const o=t.simple??t.editable?.schedule;return!!o&&Qr(o)&&o.mapId===e}),Yr=t=>(t?.attributes.maps??[]).map(t=>Number(t?.id)).filter(t=>Number.isFinite(t)),Xr=t=>"string"==typeof t&&/^[a-z0-9_]+$/.test(t),Jr=t=>"all"===t.mode&&t.repeats>1,Qr=t=>"all"!==t.mode||Jr(t),ta=()=>({name:"",time:"10:00",timeEnabled:!0,extraTimes:[],triggers:[],conditions:[],days:[0,1,2,3,4],mode:"all",rooms:[],zones:[],namedZones:[],repeats:1,suction:null,presence:"any",presenceEntities:[],waitHours:2,notToday:!1,mapId:null,settings:{}}),ea=(t,e,o)=>{if(e!==t.presence)return null===o?.presenceEntities&&o.presence===e?{presence:e,presenceEntities:null}:{presence:e,presenceEntities:t.presenceEntities??[]}},oa=["home","on","unknown","unavailable"],sa=["person","device_tracker","binary_sensor"],ia=new Set(["presence","occupancy","motion"]),ra=/^[a-z_]+\.[a-z0-9_]+$/,aa="{{ states('zone.home') | int(-1) == 0 }}",na=oa.map(t=>`'${t}'`).join(", "),la=new RegExp(`^\\{\\{ \\[([^\\]]*)\\] \\| map\\('states'\\) \\| select\\('in', \\[${na}\\]\\) \\| list \\| count == 0 \\}\\}$`),ca=t=>[...new Set(t.filter(t=>ra.test(t)))],da=t=>{const e=ca(t);return e.length?`{{ [${e.map(t=>`'${t}'`).join(", ")}] | map('states') | select('in', [${na}]) | list | count == 0 }}`:aa},ha=t=>{if(t===aa||"{{ states('zone.home') | int(0) == 0 }}"===t)return[];const e="string"==typeof t?la.exec(t):null;if(!e)return null;const o=e[1].split(",").map(t=>t.trim().replace(/^'(.*)'$/,"$1"));return o.length&&o.every(t=>ra.test(t))?o:null},pa=new Set(["alias","enabled"]),ua=(t,e)=>Object.keys(t).every(t=>pa.has(t)||e.includes(t)),ma=t=>{if("numeric_state"===t.condition&&ua(t,["condition","entity_id","below"]))return"zone.home"===t.entity_id&&1===t.below?[]:null;if("template"===t.condition&&ua(t,["condition","value_template"])){const e=ha(t.value_template);return e&&e.length?e:null}return null},_a=(t,e)=>void 0===t.enabled?e:{...e,enabled:t.enabled},ga=t=>String(t.attributes.friendly_name??t.entity_id),ba=t=>Object.values(t.states).filter(t=>{const e=t.entity_id.split(".")[0];return!!sa.includes(e)&&("binary_sensor"!==e||ia.has(String(t.attributes.device_class)))}).map(t=>({id:t.entity_id,name:ga(t)})).sort((t,e)=>sa.indexOf(t.id.split(".")[0])-sa.indexOf(e.id.split(".")[0])||t.name.localeCompare(e.name)),fa=(t,e)=>e.length?e.filter(e=>{return!(o=t.states[e])||oa.includes(o.state);var o}).map(e=>t.states[e]?ga(t.states[e]):e):Object.values(t.states).filter(t=>t.entity_id.startsWith("person.")&&"home"===t.state).map(ga),va=t=>t.off?{enabled:!1}:{},ya=t=>void 0===t.enabled||!0===t.enabled?{}:!1===t.enabled?{off:!0}:void 0,wa=/^[a-z_]+\.[a-z0-9_]+$/,xa=/^([01]\d|2[0-3]):[0-5]\d$/,$a=t=>"string"==typeof t&&wa.test(t),ka=t=>"away"===t.kind?Number.isInteger(t.minutes)&&t.minutes>=0:$a(t.entity)&&""!==t.to.trim()&&Number.isInteger(t.minutes)&&t.minutes>=0,Ca=t=>{switch(t.kind){case"state":return $a(t.entity)&&""!==t.state.trim();case"numeric":return $a(t.entity)&&(null!==t.above||null!==t.below)&&(null===t.above||null===t.below||t.above<t.below);case"time":return xa.test(t.after)&&xa.test(t.before)&&t.after!==t.before;default:return $a(t.entity)}},Aa=t=>t>0?{for:{minutes:t}}:{},Ma=(t,e)=>t.map((t,o)=>"away"===t.kind?{id:"dc:away",trigger:"template",value_template:da(e),...Aa(t.minutes),...va(t)}:{id:`dc:state:${o}`,trigger:"state",entity_id:t.entity,to:t.to.trim(),...Aa(t.minutes),...va(t)}),Sa=t=>t.map((t,e)=>({...za(t,`dc:if:${t.kind}:${e}`),...va(t)})),za=(t,e)=>{switch(t.kind){case"state":{const o={condition:"state",entity_id:t.entity,state:t.state.trim()};return t.not?{alias:e,condition:"not",conditions:[o]}:{alias:e,...o}}case"numeric":return{alias:e,condition:"numeric_state",entity_id:t.entity,...null!==t.above?{above:t.above}:{},...null!==t.below?{below:t.below}:{}};case"time":return{alias:e,condition:"time",after:`${t.after}:00`,before:`${t.before}:00`};case"workday":return{alias:e,condition:"state",entity_id:t.entity,state:"on"};case"calendar":return{alias:e,condition:"state",entity_id:t.entity,state:"off"}}},La=t=>{const e=t.id,o=t.trigger??t.platform,s=(t=>{if(null==t)return 0;if("object"==typeof t&&!Array.isArray(t)){const e=t;if(Object.keys(e).some(t=>!["hours","minutes","seconds"].includes(t)))return;const o=60*Number(e.hours??0)+Number(e.minutes??0)+Number(e.seconds??0)/60;return Number.isInteger(o)&&o>=0?o:void 0}if("string"==typeof t&&/^\d{1,2}:\d{2}(:\d{2})?$/.test(t)){const[e,o,s=0]=t.split(":").map(Number),i=60*e+o+s/60;return Number.isInteger(i)?i:void 0}})(t.for),i=ya(t);if(void 0===s||!i)return;const r=e=>Object.keys(t).every(t=>e.includes(t));if("dc:away"===e&&"template"===o&&r(["id","trigger","platform","value_template","for","enabled"])){const e=ha(t.value_template);if(null===e)return;return{trigger:{kind:"away",minutes:s,...i},presence:e}}if("string"==typeof e&&/^dc:state:\d+$/.test(e)&&"state"===o&&r(["id","trigger","platform","entity_id","to","for","enabled"])){if(!$a(t.entity_id)||"string"!=typeof t.to||!t.to)return;return{trigger:{kind:"state",entity:t.entity_id,to:t.to,minutes:s,...i}}}},Ta=t=>{const e=ya(t),o=e&&Ha(t);return o&&{...o,...e}},Ha=t=>{const e=/^dc:if:([a-z]+):\d+$/.exec(String(t.alias??""));if(!e)return;const o=e=>Object.keys(t).every(t=>["alias","condition","enabled",...e].includes(t));switch(e[1]){case"state":if("not"===t.condition){const e=Array.isArray(t.conditions)&&1===t.conditions.length?t.conditions[0]:void 0;if(!o(["conditions"])||!e||"state"!==e.condition||Object.keys(e).some(t=>!["condition","entity_id","state"].includes(t)))return;if(!$a(e.entity_id)||"string"!=typeof e.state)return;return{kind:"state",entity:e.entity_id,state:e.state,not:!0}}if("state"!==t.condition||!o(["entity_id","state"])||!$a(t.entity_id)||"string"!=typeof t.state)return;return{kind:"state",entity:t.entity_id,state:t.state,not:!1};case"numeric":{const e=t=>void 0===t?null:"number"==typeof t&&Number.isFinite(t)?t:void 0,s=e(t.above),i=e(t.below);if("numeric_state"!==t.condition||!o(["entity_id","above","below"])||!$a(t.entity_id)||void 0===s||void 0===i)return;if(null===s&&null===i)return;return{kind:"numeric",entity:t.entity_id,above:s,below:i}}case"time":{const e=t=>"string"==typeof t&&/^([01]\d|2[0-3]):[0-5]\d:00$/.test(t)?t.slice(0,5):void 0,s=e(t.after),i=e(t.before);if("time"!==t.condition||!o(["after","before"])||!s||!i)return;return{kind:"time",after:s,before:i}}case"workday":case"calendar":{const s="workday"===e[1]?"on":"off";if("state"!==t.condition||!o(["entity_id","state"])||!$a(t.entity_id)||t.state!==s)return;return{kind:e[1],entity:t.entity_id}}}},Ea=t=>"string"==typeof t&&("dc:away"===t||/^dc:state:\d+$/.test(t)),Da=t=>"string"==typeof t&&/^dc:if:[a-z]+:\d+$/.test(t),Na=(t,e)=>({triggers:(Ur(t.triggers??t.trigger)??[]).filter(t=>t!==e&&!Ea(t.id)),conditions:(Ur(t.conditions??t.condition)??[]).filter(t=>!("string"==typeof t.alias&&t.alias.startsWith("dc:")))}),Va=t=>{if(Pa(t))return;const e={triggers:[],conditions:[]},o=Ia(t,e);return!o||!e.triggers.length&&!e.conditions.length||[...e.triggers,...e.conditions].some(Ra)||e.triggers.some(t=>"time"===(t.trigger??t.platform))?void 0:{schedule:o,foreign:e}},Ra=t=>Array.isArray(t)?t.some(Ra):!(!t||"object"!=typeof t)&&Object.entries(t).some(([t,e])=>("alias"===t||"id"===t)&&"string"==typeof e&&e.startsWith("dc:")||Ra(e)),Pa=t=>Ia(t),Ia=(t,e)=>{if(!t||"object"!=typeof t)return;const o=Ur(t.triggers??t.trigger),s=Ur(t.conditions??t.condition),i=Ur(t.actions??t.action);if(!o||!s||!i)return;if(!o.length)return;if(null!=t.alias&&"string"!=typeof t.alias)return;const r=[...s,...i].map(t=>t.alias).filter(t=>"string"==typeof t&&t.startsWith("dc:"));if(new Set(r).size!==r.length)return;const a={name:"",time:"10:00",timeEnabled:!0,extraTimes:[],triggers:[],conditions:[],days:[0,1,2,3,4],mode:"all",rooms:[],zones:[],namedZones:[],repeats:1,suction:null,presence:"any",presenceEntities:[],waitHours:2,notToday:!1,mapId:null,settings:{}};a.name=t.alias??"";const n=t=>{if(null==t)return[...er];const e=(Array.isArray(t)?t:[t]).map(t=>tr.indexOf(t));return e.includes(-1)?void 0:e};let l,c,d=!1;a.timeEnabled=!1;const h=new Set;for(const t of o){if("string"==typeof t.id){if(h.has(t.id))return;h.add(t.id)}const o=Ea(t.id)||"time"===(t.trigger??t.platform)&&!d;if(e&&!o){e.triggers.push(t);continue}if(!Ea(t.id)&&"time"===(t.trigger??t.platform)){const e=Array.isArray(t.at)?t.at:[t.at];if(d||!e.length||!e.every(t=>"string"==typeof t&&/^\d{2}:\d{2}(:\d{2})?$/.test(t)))return;d=!0,a.timeEnabled=!0;const[o,...s]=e.map(t=>t.length>5&&!t.endsWith(":00")?t:t.slice(0,5));if(a.time=o,a.extraTimes=s,l=n(t.weekday),!l)return;continue}const s=La(t);if(!s)return;s.presence&&(c=s.presence),a.triggers.push(s.trigger)}if(a.triggers.filter(t=>"away"===t.kind).length>1)return;a.days=l??[...er];let p=!1;for(const t of s)if(!e||"string"==typeof t.alias&&t.alias.startsWith("dc:"))if("dc:away"===t.alias)a.presence="skip",a.presenceEntities=ma(t);else if("dc:not_today"===t.alias)a.notToday=!0;else if("dc:days"===t.alias){p=!0;const e="time"===t.condition&&Object.keys(t).every(t=>["alias","condition","weekday"].includes(t))?n(t.weekday):void 0;if(!e||d&&JSON.stringify([...e].sort())!==JSON.stringify([...a.days].sort()))return;a.days=e}else if(Da(t.alias)){const e=Ta(t);if(!e)return;a.conditions.push(e)}else{if("dc:map"!==t.alias)return;{const e=ja(t.value_template);if(void 0===e)return;a.mapId=e}}else e.conditions.push(t);let u=!1;for(const t of i)if("dc:wait_away"===t.alias){a.presence="wait",a.presenceEntities=ha(t.wait_template);const e=Oa(t.timeout);if(void 0===e)return;a.waitHours=e}else if("dc:suction"===t.alias){const e=t.data?.option??null;if(null!==e&&"string"!=typeof e)return;a.suction=e}else if("string"==typeof t.alias&&t.alias.startsWith(jr)){const e=t.alias.slice(7),o=t.action??t.service;if(Fi.includes(e)&&"select.select_option"===o&&"string"==typeof t.data?.option)a.settings[e]=t.data.option;else{if(!Wi.includes(e)||"switch.turn_on"!==o&&"switch.turn_off"!==o)return;a.settings[e]="switch.turn_on"===o}}else if("dc:clean_all"===t.alias){if(u||"dreame_control.vacuum_clean_segment"!==(t.action??t.service))return;u=!0;const e=[].concat(t.data?.segments??[]);if(a.repeats=t.data?.repeats??1,!e.length||!e.every(t=>Number.isInteger(t))||!Number.isInteger(a.repeats)||a.repeats<2)return;a.mode="all",a.rooms=e}else{if("dc:clean"!==t.alias)return;{if(u)return;u=!0;const e=t.action??t.service;if(a.repeats=t.data?.repeats??1,!Number.isInteger(a.repeats))return;if("dreame_control.vacuum_clean_segment"===e){a.mode="rooms";const e=[].concat(t.data?.segments??[]);if(!e.every(t=>Number.isInteger(t)))return;a.rooms=e}else if("dreame_control.vacuum_clean_zone"===e){a.mode="zone";const e=t.data?.zone??[];if(!Array.isArray(e)||!e.every(t=>{return e=t,o=4,Array.isArray(e)&&(void 0===o||e.length===o)&&e.every(t=>"number"==typeof t&&Number.isFinite(t));var e,o}))return;a.zones=e}else if("dreame_control.vacuum_clean_named_zone"===e){a.mode="named";const e=[].concat(t.data?.zone??[]);if(!e.length||!e.every(t=>"string"==typeof t&&t.trim()))return;a.namedZones=e}else if("vacuum.start"!==e)return}}if(!(a.triggers.length&&a.days.length<7)||p){if(c)if("any"===a.presence)a.presenceEntities=c;else if(null===a.presenceEntities||JSON.stringify(a.presenceEntities)!==JSON.stringify(c))return;return u?a:void 0}},Oa=t=>{let e;if(null==t)return;if("number"==typeof t)e=t;else if("string"==typeof t){const o=t.split(":").map(Number);if(o.some(t=>!Number.isFinite(t)))return;const[s=0,i=0,r=0]=o;e=3600*s+60*i+r}else{if("object"!=typeof t)return;{const o=t;e=86400*Number(o.days??0)+3600*Number(o.hours??0)+60*Number(o.minutes??0)+Number(o.seconds??0)+Number(o.milliseconds??0)/1e3}}const o=e/3600;return Number.isInteger(o)&&o>=1?o:void 0};function ja(t){const e=/==\s*(\d+)/.exec(String(t??""));return e?Number(e[1]):void 0}const Ua=t=>t.sort((t,e)=>Fa(t.simple??t.editable?.schedule).localeCompare(Fa(e.simple??e.editable?.schedule))||t.name.localeCompare(e.name)),Fa=t=>t?.timeEnabled?[t.time,...t.extraTimes].sort()[0]:"99",Wa=async(t,e)=>{if(!se(t))return(async(t,e)=>{const{automations:o}=await t.callWS({type:`${Lt}/schedules/list`,entry_id:e.entry_id});return Ua(o.map(e=>{const o=t.states[e.entity_id],s=e.config??void 0;return{entityId:e.entity_id,id:s?.id??e.id??o?.attributes.id,name:o?.attributes.friendly_name??e.name??s?.alias??e.entity_id,enabled:"on"===o?.state,lastTriggered:o?.attributes.last_triggered??void 0,config:s,agenda:e.agenda,simple:s?.id?Pa(s):void 0}}))})(t,e);const o=await Promise.all((e.device_ids??[]).map(e=>t.callWS({type:"search/related",item_type:"device",item_id:e}))),s=[...new Set(o.flatMap(t=>t.automation??[]))],i=await Promise.all(s.map(e=>Za(t,e))),r=s.map((e,o)=>{const s=t.states[e],{config:r,fromFile:a}=i[o];return{entityId:e,id:r?.id??s?.attributes.id,name:s?.attributes.friendly_name??r?.alias??e,enabled:"on"===s?.state,lastTriggered:s?.attributes.last_triggered??void 0,config:r,simple:r?.id&&a?Pa(r):void 0,editable:r?.id&&a?Va(r):void 0}});return Ua(r)},qa=async t=>{const e=Object.keys(t.states).filter(t=>t.startsWith("automation.")),o=await Promise.all(e.map(e=>Za(t,e)));return e.map((e,s)=>{const i=t.states[e],r=o[s].config;return{entityId:e,id:r?.id??i?.attributes.id,name:i?.attributes.friendly_name??r?.alias??e,config:r}})},Za=async(t,e)=>{const o=t.states[e]?.attributes.id;if(Xr(o)&&se(t))try{const e=await t.callApi("GET",`config/automation/config/${encodeURIComponent(o)}`);if(e&&"object"==typeof e)return{config:{...e,id:e.id??o},fromFile:!0}}catch{}const s=await t.callWS({type:"automation/config",entity_id:e}).then(t=>t.config).catch(()=>{});return{config:s,fromFile:!1}},Ba="automation entity not found",Ka=async(t,e,o)=>{try{const{label:s,category:i}=await(async t=>{const e=await t.callWS({type:"config/label_registry/list"}),o=e.find(t=>t.name===Or)?.label_id??(await t.callWS({type:"config/label_registry/create",name:Or,icon:"mdi:robot-vacuum"})).label_id,s=await t.callWS({type:"config/category_registry/list",scope:"automation"}),i=s.find(t=>t.name===Or)?.category_id??(await t.callWS({type:"config/category_registry/create",scope:"automation",name:Or,icon:"mdi:robot-vacuum"})).category_id;return{label:o,category:i}})(t),r=await(async(t,e,o)=>{for(let s=0;s<20;s++){const i=(o?.()??t).states,r=Object.keys(i).find(t=>t.startsWith("automation.")&&i[t].attributes.id===e);if(r)return t.callWS({type:"config/entity_registry/get",entity_id:r});if(10===s||19===s){const o=(await le(t)).find(t=>"automation"===t.platform&&t.unique_id===e);if(o)return o}await new Promise(t=>setTimeout(t,500))}})(t,e,o);if(!r)return Ba;const a=r.labels??[],n={};return a.includes(s)||(n.labels=[...a,s]),r.categories?.automation||(n.categories={...r.categories,automation:i}),void(Object.keys(n).length&&await t.callWS({type:"config/entity_registry/update",entity_id:r.entity_id,...n}))}catch(t){return t?.message??String(t)}},Ga=async(t,e,o)=>(await t.callApi("POST",`config/automation/config/${encodeURIComponent(String(e.id))}`,e),Ka(t,String(e.id),o)),Ya=(t,e)=>t.callApi("DELETE",`config/automation/config/${encodeURIComponent(e)}`);let Xa=0;const Ja=()=>`dreame_control_${Date.now().toString(36)}_${(Xa++).toString(36)}`,Qa=t=>{const e=t?`/config/automation/edit/${encodeURIComponent(t)}`:"/config/automation/dashboard";history.pushState(null,"",e),window.dispatchEvent(new CustomEvent("location-changed",{detail:{replace:!1}}))},tn=(t,e)=>{const o=Object.fromEntries(new Intl.DateTimeFormat("en-US",{timeZone:e,hourCycle:"h23",year:"numeric",month:"numeric",day:"numeric",hour:"numeric",minute:"numeric"}).formatToParts(t).map(t=>[t.type,Number(t.value)]));return Date.UTC(o.year,o.month-1,o.day,o.hour,o.minute)},en=(t,e)=>{const o=t-(tn(new Date(t),e)-t);return new Date(o-(tn(new Date(o),e)-t))},on=(t,e,o=new Date,s)=>{if(!e.length)return;const i=s||Intl.DateTimeFormat().resolvedOptions().timeZone,r=new Date(tn(o,i));let a;for(const s of t){const[t,n]=s.split(":").map(Number);for(let s=0;s<8;s++){const l=Date.UTC(r.getUTCFullYear(),r.getUTCMonth(),r.getUTCDate()+s,t,n),c=(new Date(l).getUTCDay()+6)%7,d=en(l,i);if(d>o&&e.includes(c)){(!a||d<a)&&(a=d);break}}}return a},sn=t=>null==t?[]:Array.isArray(t)?t:[t],rn=t=>{const e=sn(t).map(t=>tr.indexOf(t)).filter(t=>t>=0);return sn(t).length?e:[...er]},an=t=>{const e="string"==typeof t?/^(\d{1,2}):([0-5]\d)(?::([0-5]\d))?$/.exec(t):null;return e&&Number(e[1])<24?`${e[1].padStart(2,"0")}:${e[2]}:${e[3]??"00"}`:void 0},nn=new Set(["vacuum.start","dreame_control.vacuum_clean_segment","dreame_control.vacuum_clean_zone","dreame_control.vacuum_clean_spot","dreame_control.vacuum_start_shortcut","dreame_control.vacuum_clean_named_zone","dreame_vacuum.vacuum_clean_segment","dreame_vacuum.vacuum_clean_zone","dreame_vacuum.vacuum_clean_spot","dreame_vacuum.vacuum_start_shortcut"]),ln=t=>sn(t).flatMap(t=>t&&"object"==typeof t&&!1!==t.enabled?[t,...ln(t.sequence),...ln(t.then),...ln(t.else),...ln(t.default),...ln(t.parallel),...sn(t.choose).flatMap(t=>ln(t?.sequence))]:[]),cn=t=>sn(t).flatMap(t=>t&&"object"==typeof t&&!1!==t.enabled?"and"===t.condition?cn(t.conditions):Array.isArray(t.and)?cn(t.and):[t]:[]),dn=(t,e=new Date,o)=>{if(!(t=>ln(t.actions??t.action).some(t=>nn.has(t.action??t.service)))(t))return;const s=cn(t.conditions??t.condition).filter(t=>"time"===t.condition).map(t=>({days:rn(t.weekday),after:an(t.after),before:an(t.before)}));let i;for(const r of sn(t.triggers??t.trigger)){if(!r||!1===r.enabled||"time"!==(r.trigger??r.platform))continue;const t=sn(r.at).map(an).filter(t=>!!t&&s.every(e=>{return o=t,s=e.after,i=e.before,s&&i?s<=i?o>=s&&o<i:o>=s||o<i:s?o>=s:!i||o<i;var o,s,i}));if(!t.length)continue;const a=s.reduce((t,e)=>t.filter(t=>e.days.includes(t)),rn(r.weekday)),n=on(t.map(t=>t.slice(0,5)),a,e,o);n&&(!i||n<i)&&(i=n)}return i},hn=t=>t.trim().toLowerCase().replace(/[\s-]+/g,"_"),pn=new Set(["default_mode","other"]),un=t=>{if(!t||"object"!=typeof t)return;const e=Object.entries(t).map(([t,e])=>({room:Number(t),reason:"string"==typeof e?hn(e):""})).filter(t=>Number.isInteger(t.room)&&t.room>0);return e.length?e:void 0},mn=t=>{const e="string"==typeof t?hn(t):"";return e&&!pn.has(e)?e:void 0},_n=(t,e)=>void 0===e?{}:{[t]:e},gn=(t,e)=>{const o=e?.entities.sensor?.cleaning_history,s=o&&t?.states[o]?.attributes||{};return Object.values(s).filter(t=>!!t&&"object"==typeof t&&"timestamp"in t).map((t,e)=>({index:e+1,timestamp:Number(t.timestamp),duration:String(t.cleaning_time??""),area:String(t.cleaned_area??""),status:String(t.status??""),completed:"boolean"==typeof t.completed?t.completed:void 0,..."string"==typeof t.interrupt_reason&&t.interrupt_reason?{reason:t.interrupt_reason}:{},..._n("blocked",un(t.blocked_rooms)),..._n("method",mn(t.cleanup_method))}))},bn=t=>{const e=parseFloat(t);return Number.isFinite(e)?e:0},fn=t=>bn(t.duration),vn=t=>bn(t.area),yn=t=>!0!==t.completed&&0===fn(t)&&0===vn(t),wn=(t,e)=>{const o=[];for(const s of t){const t=e(s.timestamp),i=o[o.length-1];i?.key===t?i.entries.push(s):o.push({key:t,entries:[s]})}return o},xn=(t,e,o=7)=>{const s=e-86400*o,i=t.filter(t=>t.timestamp>=s&&!yn(t));return{count:i.length,minutes:i.reduce((t,e)=>t+fn(e),0),area:Math.round(i.reduce((t,e)=>t+vn(e),0))}},$n=(t,e,o)=>{const s=o.toLowerCase().replace(/\s+/g,"_"),i=e?.entities.sensor?.status,r=i?t?.states[i]:void 0,a=r?t?.formatEntityState?.(r,s):void 0;return a&&a!==s?a:void 0},kn=["quiet","standard","strong","turbo"],Cn=["low","medium","high"],An=t=>(t+6)%7,Mn=t=>[...t.padStart(7,"0").slice(-7)].flatMap((t,e)=>"1"===t?[An(e)]:[]).sort((t,e)=>t-e),Sn=t=>"string"==typeof t&&/^([01]\d|2[0-3]):[0-5]\d$/.test(t);function zn(t){const e=t?.attributes.schedule;if(!Array.isArray(e))return;const o=[];for(const t of e){const e=Number(t?.id);if(!Number.isInteger(e)||e<1||!Sn(t.time))continue;const s=Array.isArray(t.options)?t.options.map(Number).filter(t=>Number.isInteger(t)&&t>0):[];o.push({id:e,enabled:!!t.enabled,invalid:!!t.invalid,time:t.time,days:t.once?[]:Mn(String(t.repeats??"")),once:!!t.once,mapId:Number(t.map_id)||0,suction:Number(t.suction_level)||0,water:Number(t.water_volume)||0,rooms:s})}return Ln(o)}const Ln=t=>t.sort((t,e)=>t.time.localeCompare(e.time)||(t.id??0)-(e.id??0)),Tn=3e4;function Hn(t,e,o){for(const[t,s]of e)s.until<=o&&e.delete(t);if(!e.size)return t;const s=t.filter(t=>!e.has(t.id));return Ln([...s,...[...e.values()].flatMap(t=>t.task?[t.task]:[])])}function En(t,e,o=new Date,s){if(t.enabled&&!t.invalid&&(!t.rooms.length||!t.mapId||null==e||t.mapId===e))return on([t.time],t.once?er:t.days,o,s)}const Dn=(t,e=1)=>{const o=kn.indexOf(t);return o<0?e:o},Nn=(t,e=2)=>{const o=Cn.indexOf(String(t??"").toLowerCase());return o<0?e:o+1},Vn=(t,e)=>({enabled:!0,invalid:!1,time:"10:00",days:[0,1,2,3,4],once:!1,mapId:0,suction:t,water:e,rooms:[]}),Rn=(t,e,o)=>{return t.callWS({type:`${Lt}/robot_schedule/save`,entry_id:e.entry_id,task:{...o.id?{id:o.id}:{},enabled:o.enabled,time:o.time,days:(s=o.days,er.map(t=>s.includes(An(t))?"1":"0").join("")),once:o.once,map_id:o.rooms.length?o.mapId:0,suction:o.suction,water:o.water,rooms:o.rooms}});var s},Pn=(t,e,o,s)=>t.callWS({type:`${Lt}/robot_schedule/toggle`,entry_id:e.entry_id,schedule_id:o,enabled:s}),In=(t,e,o)=>t.callWS({type:`${Lt}/robot_schedule/delete`,entry_id:e.entry_id,schedule_id:o});let On=class extends pt{constructor(){super(...arguments),this._robotAt=0,this._nextAt=0,this._nextSeq=0,this._invalidate=()=>{this._nextAt=0,this.requestUpdate()}}connectedCallback(){super.connectedCallback(),window.addEventListener(Fr,this._invalidate)}disconnectedCallback(){super.disconnectedCallback(),window.removeEventListener(Fr,this._invalidate)}willUpdate(){this._updateRobotNext();const t=this.device?.entry_id;if(!this.hass||!this.device||t===this._nextFor&&Date.now()-this._nextAt<3e5)return;this._nextFor=t,this._nextAt=Date.now();const e=++this._nextSeq;Wa(this.hass,this.device).then(o=>{if(this.device?.entry_id!==t||e!==this._nextSeq)return;const s=Ut(this.hass,this.device)?.attributes.selected_map_id,i=this.hass?.config?.time_zone,r=t=>{if(t.simple)return(t=>!Qr(t)||null==t.mapId||null==s||t.mapId===Number(s))(t.simple)?((t,e=new Date,o)=>t.timeEnabled?on([t.time,...t.extraTimes],t.days,e,o):void 0)(t.simple,new Date,i):void 0;const e=t.config??t.agenda;if(!e)return;const o=(t=>{const e=cn(t.conditions??t.condition).find(t=>"dc:map"===t.alias);return e?ja(e.value_template):void 0})(e);return null==o||null==s||o===Number(s)?dn(e,new Date,i):void 0};this._next=o.filter(t=>t.enabled).map(t=>({date:r(t),name:t.name})).filter(t=>!!t.date).sort((t,e)=>t.date.getTime()-e.date.getTime())[0]}).catch(()=>{e===this._nextSeq&&(this._next=void 0)})}_updateRobotNext(){const t=Ut(this.hass,this.device);if(t===this._robotFor&&Date.now()-this._robotAt<6e4&&(!this._robotNext||this._robotNext.date.getTime()>Date.now()))return;this._robotFor=t,this._robotAt=Date.now();const e=Number(t?.attributes.selected_map_id)||void 0,o=(t=>{if("string"==typeof t&&t)try{return new Intl.DateTimeFormat("en-US",{timeZone:t}),t}catch{return}})(t?.attributes.timezone)??this.hass?.config?.time_zone,s=zt(this.hass,"edit_robot_schedule");this._robotNext=(zn(t)??[]).map(t=>({date:En(t,e,new Date,o),name:s})).filter(t=>!!t.date).sort((t,e)=>t.date.getTime()-e.date.getTime())[0]}render(){const t=t=>zt(this.hass,t),e=gn(this.hass,this.device)[0],o=[this._next,this._robotNext].filter(t=>!!t).sort((t,e)=>t.date.getTime()-e.date.getTime())[0];return B`
      <h3>${t("agenda")}</h3>
      <button class="row" @click=${()=>zr(this,"schedules")}>
        ${lo(Te)}
        <div class="grow">
          <div class="label">${t("next_clean")}</div>
          <div class="value">
            ${o?`${rr(this.hass,o.date,{weekday:"long",hour:"2-digit",minute:"2-digit"})} · ${o.name}`:t("none")}
          </div>
        </div>
        ${lo(Ee)}
      </button>
      <button class="row" @click=${()=>zr(this,"history")}>
        ${lo(Ue)}
        <div class="grow">
          <div class="label">${t("last_clean")}</div>
          <div class="value">
            ${e?`${rr(this.hass,e.timestamp,{day:"numeric",month:"short",hour:"2-digit",minute:"2-digit"})} · ${e.area} · ${e.duration}`:t("none")}
          </div>
        </div>
        ${lo(Ee)}
      </button>
    `}};On.styles=Sr,s([bt({attribute:!1})],On.prototype,"hass",void 0),s([bt({attribute:!1})],On.prototype,"device",void 0),s([ft()],On.prototype,"_next",void 0),On=s([mt("dc-agenda-card")],On);const jn={low_water_warning:["no_water_left","no_water_left_after_clean","no_water_for_clean","low_water","tank_not_installed"],clean_water_tank_status:["not_installed","low_water"],dirty_water_tank_status:["not_installed_or_full"],detergent_status:["low_detergent"],dust_bag_status:["not_installed","check"]};let Un=class extends pt{constructor(){super(...arguments),this._threshold=10,this._onThreshold=t=>{t.detail===this.device?.entry_id&&(this._thresholdFor=void 0,this.requestUpdate())}}connectedCallback(){super.connectedCallback(),window.addEventListener(he,this._onThreshold)}disconnectedCallback(){super.disconnectedCallback(),window.removeEventListener(he,this._onThreshold)}willUpdate(){const t=this.device?.entry_id;this.hass&&t&&t!==this._thresholdFor&&(this._thresholdFor=t,de(this.hass,t).then(e=>{this._thresholdFor===t&&(this._threshold=e??10)}))}_alerts(){const t=this.device?.entities.sensor??{},e=[],o=t.error?this.hass?.states[t.error]:void 0;o&&!["no_error","unavailable","unknown"].includes(o.state)&&e.push({text:this.hass?.formatEntityState?.(o)??o.state,error:!0});const s=this.device?.entities.switch?.auto_water_refilling,i=!!s&&"on"===this.hass?.states[s]?.state;for(const o of function(t,e,o=!1){return Object.entries(jn).filter(([t])=>!(o&&"low_water_warning"===t)).map(([e,o])=>({id:t[e],states:o})).filter(({id:t,states:o})=>{const s=t?e(t):void 0;return void 0!==s&&o.includes(s)}).map(({id:t})=>t)}(t,t=>this.hass?.states[t]?.state,i)){const t=this.hass.states[o],s=Pi(t,this.device);e.push({text:`${s} · ${this.hass?.formatEntityState?.(t)??t.state}`,error:!1,section:"settings"})}for(const[o,s]of Object.entries(t)){if(!o.endsWith("_left")||o.endsWith("_time_left"))continue;const t=this.hass?.states[s],i=Number(t?.state);"%"===t?.attributes.unit_of_measurement&&!Number.isNaN(i)&&i<=this._threshold&&e.push({text:`${Pi(t,this.device)} · ${i} %`,error:!1})}return e}render(){const t=t=>zt(this.hass,t),e=this._alerts();return B`
      <h3>${t("section_maintenance")}</h3>
      ${e.length?e.map(t=>B`<button class="row" @click=${()=>zr(this,t.section??(t.error?"clean":"maintenance"))}>
              <span class=${t.error?"err":"warn"}>${lo(t.error?Se:no)}</span>
              <div class="grow value">${t.text}</div>
              ${lo(Ee)}
            </button>`):B`<button class="row" @click=${()=>zr(this,"maintenance")}>
            <span class="ok">${lo("M12 2C6.5 2 2 6.5 2 12S6.5 22 12 22 22 17.5 22 12 17.5 2 12 2M10 17L5 12L6.41 10.59L10 14.17L17.59 6.58L19 8L10 17Z")}</span>
            <div class="grow value">${t("all_good")}</div>
            ${lo(Ee)}
          </button>`}
    `}};Un.styles=[Sr,c`
      .ok .icon {
        color: var(--success-color, #43a047);
      }
      .warn .icon {
        color: var(--warning-color, #ffa600);
      }
      .err .icon {
        color: var(--error-color, #db4437);
      }
    `],s([bt({attribute:!1})],Un.prototype,"hass",void 0),s([bt({attribute:!1})],Un.prototype,"device",void 0),s([ft()],Un.prototype,"_threshold",void 0),Un=s([mt("dc-care-card")],Un);const Fn=["settings","maintenance"];let Wn=class extends Lr{constructor(){super(...arguments),this._narrow=!1,this._resize=new ResizeObserver(()=>{const t=this.clientWidth<=900;this.toggleAttribute("narrow",t),t!==this._narrow&&(this._narrow=t)})}connectedCallback(){super.connectedCallback(),this._resize.observe(this)}disconnectedCallback(){super.disconnectedCallback(),this._resize.disconnect()}willUpdate(t){super.willUpdate(t),this.cooperative=this._narrow}_sectionLook(){return{console:!0,wide:!1}}_open(t){this._goSection(t)&&this.renderRoot.querySelector(".content")?.scrollTo({top:0})}_mapTitle(){const t=this._vacuum?.attributes.selected_map;return t?`${this.t("live_map")} · ${t}`:this.t("live_map")}render(){if(!this.device)return ho(this.t("loading"));const t=this._vacuum,e=this._currentSection,o=!Fn.includes(e),s="clean"===e;return B`
      <div class="console" @map-state-changed=${()=>this.requestUpdate()} @open-section=${t=>this._open(t.detail)}>
        <nav class="page-tabs" role="tablist" @keydown=${Tr}>
          ${this._sections.map(t=>{const o=e===t.id;return B`<button
              role="tab"
              aria-selected=${o?"true":"false"}
              aria-controls="panel"
              tabindex=${o?0:-1}
              class=${o?"on":""}
              @click=${()=>this._open(t.id)}
            >
              ${lo(t.icon,18)}<span>${this.t(t.label)}</span>
            </button>`})}
        </nav>
        <div class="content ${o?"with-map":"no-map"}" id="panel" role="tabpanel">
          ${o?B`<section class="map-card">
                <header class="map-head">
                  <span class="map-title">${this._mapTitle()}</span>
                  ${this._renderMapButtons("hbtn")}
                </header>
                <div class="map-body">${this._renderMapLayer(!1,!1)}</div>
              </section>`:Y}
          <div class="side">
            ${s?B`<dc-status-card .hass=${this.hass} .device=${this.device} .progress=${this._progress}></dc-status-card>`:Y}
            ${t?this._renderSection():ho(this.t("loading"))}
            ${s?B`<dc-agenda-card .hass=${this.hass} .device=${this.device}></dc-agenda-card>
                  <dc-care-card .hass=${this.hass} .device=${this.device}></dc-care-card>`:Y}
          </div>
        </div>
      </div>
    `}};var qn;Wn.styles=[$o,c`
      :host {
        display: flex;
        flex-direction: column;
        min-height: 0;
        min-width: 0;
        /* Largeur indépendante du contenu (comme avant) ; la mise en page étroite suit [narrow]. */
        container-type: inline-size;
        color: var(--primary-text-color);
      }
      .console {
        flex: 1;
        min-height: 0;
        min-width: 0;
        display: flex;
        flex-direction: column;
      }
      /* Onglets de pages, comme les pages de Home Assistant. */
      .page-tabs {
        display: flex;
        flex-shrink: 0;
        gap: 4px;
        padding: 0 12px;
        overflow-x: auto;
        scrollbar-width: none;
        border-bottom: 1px solid var(--divider-color);
        background: var(--app-header-background-color, var(--primary-background-color));
      }
      .page-tabs button {
        display: inline-flex;
        align-items: center;
        gap: 8px;
        flex-shrink: 0;
        height: 48px;
        padding: 0 16px;
        border: none;
        border-bottom: 2px solid transparent;
        background: transparent;
        color: var(--app-header-text-color, var(--secondary-text-color));
        opacity: 0.75;
        font: inherit;
        font-size: 14px;
        font-weight: 500;
        cursor: pointer;
      }
      .page-tabs button.on {
        opacity: 1;
        color: var(--app-header-text-color, var(--primary-color));
        border-bottom-color: var(--app-header-text-color, var(--primary-color));
      }
      /* Contenu : colonne de cartes à gauche, carte du logement à droite. */
      .content {
        flex: 1;
        min-height: 0;
        display: grid;
        gap: 16px;
        padding: 16px;
        box-sizing: border-box;
      }
      .content.with-map {
        grid-template-columns: minmax(340px, 400px) minmax(0, 1fr);
        grid-template-areas: "side map";
      }
      .content.no-map {
        grid-template-columns: minmax(0, 1fr);
        overflow-y: auto;
      }
      .side {
        grid-area: side;
        display: flex;
        flex-direction: column;
        gap: 16px;
        min-height: 0;
        overflow-y: auto;
        padding-bottom: 8px;
      }
      .no-map .side {
        grid-area: auto;
        overflow: visible;
        width: 100%;
        max-width: 820px;
        justify-self: center;
      }
      .side > * {
        flex-shrink: 0;
        min-width: 0;
      }
      /* Les éléments de grille ne doivent pas imposer la largeur de leur contenu. */
      .side,
      .map-card {
        min-width: 0;
      }
      .map-card {
        grid-area: map;
        position: relative;
        display: flex;
        flex-direction: column;
        min-height: 0;
        overflow: hidden;
        border-radius: var(--ha-card-border-radius, 12px);
        background: var(--ha-card-background, var(--card-background-color, #fff));
        border: var(--ha-card-border-width, 1px) solid var(--ha-card-border-color, var(--divider-color, #e0e0e0));
        box-shadow: var(--ha-card-box-shadow, none);
      }
      .map-head {
        display: flex;
        align-items: center;
        gap: 4px;
        height: 52px;
        padding: 0 8px 0 16px;
        flex-shrink: 0;
        border-bottom: 1px solid var(--divider-color);
      }
      .map-title {
        flex: 1;
        font-size: 16px;
        font-weight: 500;
        white-space: nowrap;
        overflow: hidden;
        text-overflow: ellipsis;
      }
      .hbtn {
        display: inline-flex;
        align-items: center;
        justify-content: center;
        width: 40px;
        height: 40px;
        border: none;
        border-radius: 20px;
        background: transparent;
        color: var(--primary-text-color);
        cursor: pointer;
      }
      .hbtn:hover {
        background: rgba(127, 127, 127, 0.12);
        background: color-mix(in srgb, var(--primary-text-color) 8%, transparent);
      }
      .hbtn.native.on,
      .hbtn.tilt.on,
      .hbtn.lock.on {
        color: var(--primary-color);
        background: rgba(3, 169, 244, 0.14);
        background: color-mix(in srgb, var(--primary-color) 14%, transparent);
      }
      .map-body {
        position: relative;
        flex: 1;
        min-height: 0;
      }
      /* Vue étroite (téléphone, tablette avec barre latérale, fenêtre) : une colonne qui défile, la carte d'abord. */
      :host([narrow]) .page-tabs {
        padding: 0 4px;
      }
      :host([narrow]) .page-tabs button {
        padding: 0 12px;
      }
      :host([narrow]) .content.with-map {
        grid-template-columns: minmax(0, 1fr);
        grid-template-areas: "map" "side";
        overflow-y: auto;
        align-content: start;
        padding: 8px;
        gap: 8px;
      }
      :host([narrow]) .content.no-map {
        padding: 8px;
      }
      :host([narrow]) .with-map .map-card {
        height: 55vh;
        min-height: 300px;
      }
      :host([narrow]) .side {
        overflow: visible;
        gap: 8px;
      }
    `],s([ft()],Wn.prototype,"_narrow",void 0),Wn=s([mt("dc-console-view")],Wn);let Zn=qn=class extends pt{constructor(){super(...arguments),this.heading="",this._onKey=t=>{if("Escape"!==t.key||t.defaultPrevented)return;const e=document.activeElement;!t.composedPath().includes(this)&&e&&e!==document.body||this._requestClose()},this._onDevicesChanged=async()=>{const t=this.hass,e=this.device?.entry_id;if(!t||!e)return;const o=(await Ht(t,()=>this.isConnected))?.find(t=>t.entry_id===e);o&&this.isConnected&&this.device?.entry_id===e&&(this.device=o)},this._focusFirst=()=>this.renderRoot.querySelector(".close")?.focus(),this._focusLast=()=>{const t=this.renderRoot.querySelector(".dialog"),e=t?(t=>{const e=[],o=t=>{for(const s of Array.from(t.children))s.matches('button, [href], input, select, textarea, [tabindex]:not([tabindex="-1"])')&&s.tabIndex>=0&&!s.disabled&&s.getClientRects().length&&e.push(s),s.shadowRoot&&o(s.shadowRoot),o(s)};return o(t),e})(t).filter(t=>!t.classList.contains("sentinel")):[];(e[e.length-1]??this.renderRoot.querySelector(".close"))?.focus()}}confirmClose(){const t=this.renderRoot.querySelector("dc-console-view");return!t||t.confirmLeave()}_requestClose(){this.confirmClose()&&this.close()}connectedCallback(){super.connectedCallback(),this.opener??=Oo(),window.addEventListener("keydown",this._onKey),this.addEventListener(Et,this._onDevicesChanged),0===qn._open++&&(document.documentElement.style.overflow="hidden")}disconnectedCallback(){super.disconnectedCallback(),window.removeEventListener("keydown",this._onKey),this.removeEventListener(Et,this._onDevicesChanged),window.clearInterval(this._follow),this._follow=void 0,0===--qn._open&&(document.documentElement.style.overflow="")}followHass(){void 0===this._follow&&(this._follow=window.setInterval(()=>{const t=document.querySelector("home-assistant")?.hass;t&&t!==this.hass&&(this.hass=t)},1e3))}close(){this.isConnected&&(window.clearInterval(this._follow),this._follow=void 0,this.remove(),this.dispatchEvent(new Event("closed")),this.opener?.focus(),this.opener=void 0)}firstUpdated(){this.renderRoot.querySelector(".close")?.focus()}render(){return B`
      <div class="backdrop" @click=${()=>this._requestClose()}></div>
      <div class="dialog" role="dialog" aria-modal="true" aria-label=${this.heading}>
        <span class="sentinel" tabindex="0" @focus=${this._focusLast}></span>
        <div class="head">
          <button class="close" title=${zt(this.hass,"close")} aria-label=${zt(this.hass,"close")} @click=${()=>this._requestClose()}>
            ${lo(De)}
          </button>
          <div class="title">${this.heading}</div>
        </div>
        <dc-console-view .hass=${this.hass} .device=${this.device}></dc-console-view>
        <span class="sentinel" tabindex="0" @focus=${this._focusFirst}></span>
      </div>
    `}};Zn._open=0,Zn.styles=c`
    :host {
      position: fixed;
      inset: 0;
      z-index: 1000;
      display: flex;
      align-items: center;
      justify-content: center;
    }
    .backdrop {
      position: absolute;
      inset: 0;
      background: var(--mdc-dialog-scrim-color, rgba(0, 0, 0, 0.5));
    }
    .dialog {
      position: relative;
      display: flex;
      flex-direction: column;
      width: min(1100px, calc(100vw - 48px));
      height: min(820px, calc(100vh - 48px));
      border-radius: var(--ha-dialog-border-radius, 24px);
      overflow: hidden;
      /* Surface opaque des boîtes de dialogue HA (les cartes peuvent être translucides). */
      background: var(--ha-dialog-surface-background, var(--mdc-theme-surface, var(--primary-background-color, #fff)));
      --card-background-color: var(--ha-dialog-surface-background, var(--mdc-theme-surface, var(--primary-background-color, #fff)));
      color: var(--primary-text-color);
      box-shadow: 0 8px 32px rgba(0, 0, 0, 0.4);
    }
    .head {
      display: flex;
      align-items: center;
      gap: 8px;
      padding: 8px 12px;
      border-bottom: 1px solid var(--divider-color);
      flex-shrink: 0;
    }
    .title {
      font-size: 18px;
      font-weight: 500;
    }
    .close {
      display: inline-flex;
      align-items: center;
      justify-content: center;
      width: 40px;
      height: 40px;
      border: none;
      border-radius: 20px;
      background: transparent;
      color: var(--primary-text-color);
      cursor: pointer;
    }
    .sentinel {
      position: absolute;
      width: 1px;
      height: 1px;
      overflow: hidden;
      opacity: 0;
    }
    dc-console-view {
      flex: 1;
      min-height: 0;
    }
    /* Téléphone : plein écran. */
    @media (max-width: 600px) {
      .dialog {
        width: 100vw;
        height: 100dvh;
        border-radius: 0;
        /* iPhone : ni sous l'encoche, ni sous la barre d'accueil. */
        padding-top: env(safe-area-inset-top);
        padding-bottom: env(safe-area-inset-bottom);
        box-sizing: border-box;
      }
    }
  `,s([bt({attribute:!1})],Zn.prototype,"hass",void 0),s([bt({attribute:!1})],Zn.prototype,"device",void 0),s([bt()],Zn.prototype,"heading",void 0),Zn=qn=s([mt("dc-popup")],Zn);const Bn=[{id:"start_pause",label:"start"},{id:"stop",label:"stop"},{id:"dock",label:"dock"},{id:"locate",label:"locate_sound"}];let Kn=class extends Dr{constructor(){super(...arguments),this.defaults={buttons:["start_pause","stop","dock","locate"]}}fields(){return[{name:"name",selector:{text:{}}},{name:"buttons",selector:{select:{multiple:!0,mode:"list",options:Bn.map(t=>({value:t.id,label:this._t(t.label)}))}}}]}labels(){return{name:this._t("editor_name"),buttons:this._t("editor_buttons")}}clean(t){t.name||delete t.name}};Kn=s([mt("dreame-control-tile-card-editor")],Kn);let Gn=class extends pt{constructor(){super(...arguments),this._list=new Me(this,()=>this._config?.entry_id),this._choice=new ye("tile",()=>this.requestUpdate()),this._sending=!1}disconnectedCallback(){super.disconnectedCallback(),requestAnimationFrame(()=>{this.isConnected||(!this._popup||this._popup.confirmClose()?(this._popup?.close(),this._popup=void 0):this._popup.followHass())})}setConfig(t){if(!t)throw new Error("Invalid configuration");this._config=t,this._choice.load(t.entry_id,!1!==t.selector)}static getStubConfig(){return{buttons:["start_pause","stop","dock","locate"]}}static getConfigElement(){return document.createElement("dreame-control-tile-card-editor")}getCardSize(){return 2}getGridOptions(){return{columns:6,rows:2,min_columns:4,min_rows:2}}willUpdate(t){t.has("hass")&&this._popup?.isConnected&&(this._popup.hass=this.hass)}get _devices(){return this._list.devices}get _device(){return this._choice.pick(this._devices??[])}_t(t){return zt(this.hass,t)}_open(){const t=this._device;if(this._popup?.isConnected)return;if(!this.hass||!t)return;const e=this.renderRoot.querySelector("button.badge")??void 0,o=((t,e,o,s)=>{const i=[...document.body.querySelectorAll("dc-popup")].find(t=>t.device?.entry_id===e.entry_id);if(i)return i.hass=t,s&&!i.opener?.isConnected&&(i.opener=s),i;const r=document.createElement("dc-popup");return r.opener=s??Oo(),r.hass=t,r.device=e,r.heading=o,document.body.append(r),r})(this.hass,t,this._config?.name||t.name,e);o.addEventListener("closed",()=>{this._popup===o&&(this._popup=void 0)}),this._popup=o}_press(t,e,o){t.stopPropagation(),this._sending=!0,window.setTimeout(()=>this._sending=!1,1500),this.hass?.callService("vacuum",e,{entity_id:o}).catch(()=>{})}_renderName(t){const e=this._devices??[],o=this._config?.name&&e.length<2?this._config.name:t.name;if(!1===this._config?.selector||e.length<2)return B`<div class="name">${o}</div>`;const s=t=>t.stopPropagation();return B`<label class="name pick" @click=${s} @pointerdown=${s}>
      <span>${o}</span>${lo(He,18)}
      <select
        aria-label=${this._t("device")}
        @change=${t=>this._choice.choose(t.target.value)}
      >
        ${e.map(e=>B`<option value=${e.entry_id} ?selected=${e===t}>${e.name}</option>`)}
      </select>
    </label>`}_status(t,e){const o=t.attributes,s=[this.hass?.formatEntityState?.(t)??t.state];if("cleaning"===t.state){const t=e.entities.sensor?.current_room,i=t?this.hass?.states[t]?.state:void 0;i&&!["unknown","unavailable","none"].includes(i)&&s.push(i),o.cleaned_area&&s.push(`${o.cleaned_area} m²`)}return null!=o.battery_level&&s.push(`${o.charging||"charging"===o.status?"⚡ ":""}${o.battery_level} %`),s.join(" · ")}render(){const t=this._device,e=Ut(this.hass,t),o=St(this,this.hass);if(!this._devices||!o)return B`<ha-card>${ho(this._t("loading"))}</ha-card>`;if(!e)return B`<ha-card class="empty">${this._t(this._devices.length&&!t?"device_not_found":"no_device")}</ha-card>`;const s="cleaning"===e.state,i="error"===e.state,r=mo(e),a={start_pause:{service:r.main.service,icon:r.main.icon,label:r.main.label,state:{visible:!0,enabled:r.main.enabled}},stop:{service:"stop",icon:io,label:"stop",state:r.stop},dock:{service:"return_to_base",icon:Fe,label:"dock",state:r.dock},locate:{service:"locate",icon:qe,label:"locate_sound",state:r.locate}},n=(this._config?.buttons??["start_pause","stop","dock","locate"]).filter(t=>a[t]?.state.visible);return B`
      <ha-card @click=${this._open} class=${s?"active":i?"error":""}>
        <div class="head">
          <!-- Ouverture au clavier : un vrai bouton (la tuile contient d'autres boutons et une
               liste ; elle ne peut pas être elle-même un bouton). -->
          <button class="badge" aria-label=${this._config?.name||t.name} aria-haspopup="dialog">
            ${lo(eo,22)}
          </button>
          <div class="text">
            ${this._renderName(t)}
            <div class="state">${this._status(e,t)}</div>
          </div>
        </div>
        ${n.length?B`<div class="buttons">
              ${n.map(t=>{const o=a[t];return B`<button
                  title=${this._t(o.label)}
                  ?disabled=${!o.state.enabled||this._sending}
                  @click=${t=>this._press(t,o.service,e.entity_id)}
                >
                  ${lo(o.icon,20)}
                </button>`})}
            </div>`:Y}
      </ha-card>
    `}};Gn.styles=c`
    ${po}
    .badge:focus-visible {
      outline: 2px solid var(--primary-color);
      outline-offset: 2px;
    }
    ha-card {
      display: flex;
      flex-direction: column;
      gap: 12px;
      padding: 12px;
      height: 100%;
      box-sizing: border-box;
      cursor: pointer;
    }
    .empty {
      cursor: default;
      color: var(--secondary-text-color);
    }
    .head {
      display: flex;
      align-items: center;
      gap: 12px;
    }
    .badge {
      border: none;
      padding: 0;
      cursor: pointer;
      font: inherit;
      display: flex;
      align-items: center;
      justify-content: center;
      width: 40px;
      height: 40px;
      border-radius: 50%;
      flex-shrink: 0;
      color: var(--secondary-text-color);
      background: rgba(127, 127, 127, 0.18);
      background: color-mix(in srgb, var(--secondary-text-color) 18%, transparent);
    }
    .active .badge {
      color: var(--primary-color);
      background: rgba(3, 169, 244, 0.2);
      background: color-mix(in srgb, var(--primary-color) 20%, transparent);
    }
    .error .badge {
      color: var(--error-color, #db4437);
      background: rgba(219, 68, 55, 0.2);
      background: color-mix(in srgb, var(--error-color, #db4437) 20%, transparent);
    }
    .text {
      min-width: 0;
    }
    .name {
      font-weight: 500;
      font-size: 14px;
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
    }
    .pick {
      position: relative;
      display: inline-flex;
      align-items: center;
      gap: 2px;
      max-width: 100%;
      cursor: pointer;
    }
    .pick span {
      overflow: hidden;
      text-overflow: ellipsis;
    }
    .pick select {
      position: absolute;
      inset: 0;
      width: 100%;
      opacity: 0;
      cursor: pointer;
    }
    .state {
      font-size: 12px;
      color: var(--secondary-text-color);
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
    }
    .buttons {
      display: flex;
      gap: 8px;
    }
    .buttons button[disabled] {
      opacity: 0.38;
      cursor: default;
    }
    .buttons button {
      flex: 1;
      height: 42px;
      display: flex;
      align-items: center;
      justify-content: center;
      border: none;
      border-radius: var(--ha-card-features-border-radius, 12px);
      background: rgba(127, 127, 127, 0.11);
      background: color-mix(in srgb, var(--primary-text-color) 7%, transparent);
      color: var(--primary-text-color);
      cursor: pointer;
    }
    .buttons button:hover {
      background: rgba(127, 127, 127, 0.18);
      background: color-mix(in srgb, var(--primary-text-color) 12%, transparent);
    }
  `,s([bt({attribute:!1})],Gn.prototype,"hass",void 0),s([ft()],Gn.prototype,"_config",void 0),s([ft()],Gn.prototype,"_sending",void 0),Gn=s([mt("dreame-control-tile-card")],Gn);const Yn="dreame_control.panel.device";let Xn=class extends pt{constructor(){super(...arguments),this.narrow=!1,this._list=new Me(this)}get _devices(){return this._list.devices}willUpdate(){const t=this._devices;if(!t||t.some(t=>t.entry_id===this._current))return;const e=localStorage.getItem(Yn);this._current=t.find(t=>t.entry_id===e)?.entry_id??t[0]?.entry_id}_select(t){const e=t.target,o=this.renderRoot.querySelector("dc-console-view");!o||o.confirmLeave()?(this._current=e.value,localStorage.setItem(Yn,this._current)):e.value=this._current??""}render(){const t=this._devices??[],e=t.find(t=>t.entry_id===this._current);return B`
      <div class="toolbar">
        <ha-menu-button .hass=${this.hass} .narrow=${this.narrow}></ha-menu-button>
        <div class="title">${e?.name??zt(this.hass,"title")}</div>
        ${t.length>1?B`<select aria-label=${zt(this.hass,"device")} @change=${this._select}>
              ${t.map(t=>B`<option value=${t.entry_id} ?selected=${t.entry_id===this._current}>${t.name}</option>`)}
            </select>`:Y}
      </div>
      <div class="content">
        ${this._devices&&St(this,this.hass)?e?B`<dc-console-view .hass=${this.hass} .device=${e}></dc-console-view>`:B`<div class="message">${zt(this.hass,"no_device")}</div>`:ho(zt(this.hass,"loading"))}
      </div>
    `}};Xn.styles=c`
    ${po}
    :host {
      display: flex;
      flex-direction: column;
      height: 100vh;
      height: 100dvh;
      background: var(--primary-background-color);
      color: var(--primary-text-color);
      font-family: var(--paper-font-body1_-_font-family, inherit);
    }
    .toolbar {
      display: flex;
      align-items: center;
      gap: 8px;
      height: var(--header-height, 56px);
      padding: 0 12px;
      box-sizing: border-box;
      background: var(--app-header-background-color, var(--primary-color));
      color: var(--app-header-text-color, var(--text-primary-color, #fff));
      border-bottom: var(--app-header-border-bottom, none);
      flex-shrink: 0;
    }
    .title {
      flex: 1;
      font-size: 20px;
      font-weight: 400;
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
      margin-left: 4px;
    }
    select {
      font: inherit;
      padding: 6px 8px;
      border-radius: 8px;
      border: 1px solid rgba(255, 255, 255, 0.4);
      background: transparent;
      color: inherit;
    }
    /* Liste ouverte : couleurs de la carte (en-tête coloré → blanc sur blanc sinon). */
    select option {
      background: var(--card-background-color, #fff);
      color: var(--primary-text-color, #212121);
    }
    .content {
      flex: 1;
      min-height: 0;
      display: flex;
    }
    .message {
      margin: auto;
      padding: 24px;
      color: var(--secondary-text-color);
    }
    dc-console-view {
      flex: 1;
      min-width: 0;
    }
  `,s([bt({attribute:!1})],Xn.prototype,"hass",void 0),s([bt({type:Boolean,reflect:!0})],Xn.prototype,"narrow",void 0),s([ft()],Xn.prototype,"_current",void 0),Xn=s([mt("dreame-control-panel")],Xn),(()=>{const t=window;t.customCards??=[];const e=[{type:"dreame-control-card",name:zt(void 0,"card_name"),description:zt(void 0,"card_description")},{type:"dreame-control-tile-card",name:zt(void 0,"tile_card_name"),description:zt(void 0,"tile_card_description")}];for(const o of e)t.customCards.some(t=>t.type===o.type)||t.customCards.push({...o,preview:!1})})();export{Di as $,Re as A,Hi as B,Ho as C,yi as D,ko as E,oo as F,so as G,Eo as H,Be as I,Qe as J,be as K,Ut as L,rr as M,fe as N,ls as O,Wt as P,ne as Q,Gr as R,Wa as S,zn as T,ve as U,Y as V,wi as W,Is as X,te as Y,Ci as Z,s as _,Rs as a,Zr as a$,Ai as a0,Ps as a1,Ro as a2,Po as a3,Pe as a4,Ie as a5,qt as a6,$i as a7,Vo as a8,fi as a9,Ti as aA,Oe as aB,ao as aC,Yi as aD,Fi as aE,Wi as aF,fa as aG,ba as aH,De as aI,ha as aJ,tr as aK,qr as aL,Qr as aM,Jr as aN,vi as aO,Ma as aP,Sa as aQ,pr as aR,ka as aS,Ca as aT,ea as aU,Fr as aV,Yr as aW,ta as aX,Ja as aY,Br as aZ,Kr as a_,Gt as aa,Vt as ab,Yt as ac,Xt as ad,Qt as ae,Ii as af,ji as ag,Pi as ah,ee as ai,Ue as aj,se as ak,zi as al,Li as am,Mi as an,Tn as ao,Hn as ap,xi as aq,Vn as ar,Nn as as,Dn as at,Rn as au,Pn as av,In as aw,kn as ax,Cn as ay,ir as az,bt as b,Xi as b0,jt as b1,Ga as b2,Wr as b3,Ba as b4,Qa as b5,Ya as b6,Je as b7,Ke as b8,Si as b9,It as bA,nr as bB,lr as bC,xn as bD,cr as bE,yn as bF,wn as bG,Ni as bH,to as ba,ae as bb,le as bc,Lt as bd,qa as be,Et as bf,Xr as bg,Pa as bh,Jt as bi,Ei as bj,ie as bk,re as bl,pe as bm,ca as bn,da as bo,Or as bp,Ur as bq,Ea as br,Na as bs,Da as bt,ma as bu,_a as bv,jr as bw,fn as bx,gn as by,$n as bz,Do as c,zo as d,vt as e,Ys as f,Nt as g,Ao as h,c as i,Pt as j,_e as k,ge as l,B as m,Os as n,To as o,Lo as p,lo as q,ft as r,ki as s,mt as t,Rt as u,je as v,Ve as w,ro as x,Ye as y,We as z};
