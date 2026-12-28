/* Adapted from the user-provided Forja-Visual-Codex.zip src/fx.js.
 * Original art is byte-preserved. No backdrop or external shadow is rendered.
 * Deterministic RGBA frames; gameplay rules are owned by forge.py, not this file. */
(function (scope) {
'use strict';
const scriptURL = typeof document !== 'undefined' && document.currentScript ? document.currentScript.src : '';
const defaultAsset = scriptURL ? new URL('../images/forge-visual/items.webp', scriptURL).href : '';
const defaultRegistry = scriptURL ? new URL('../images/forge-visual/registry.json', scriptURL).href : '';
function safeLocalURL(value) {
  const u = new URL(value, scope.location.href);
  if (u.origin !== scope.location.origin || !['http:','https:'].includes(u.protocol)) throw new Error('Visual assets must use the same origin.');
  return u.href;
}
function makeCanvas(width,height) {
  if (typeof document === 'undefined') return new OffscreenCanvas(width,height);
  const canvas=document.createElement('canvas');canvas.width=width;canvas.height=height;return canvas;
}
function validateRegistry(r) {
  if (!r || r.schema!=='dndtools.forge-visual.registry.v1' || r.size!==640 || r.mask_size!==320 || r.duration!==4) throw new Error('Unsupported visual registry.');
  for (const model of Object.values(r.models || {})) {
    if (!Array.isArray(model.source)||model.source.length!==4||!Array.isArray(model.destination)||model.destination.length!==4) throw new Error('Invalid model region.');
    if (![...model.source,...model.destination].every(Number.isFinite)) throw new Error('Invalid model coordinates.');
  }
  return r;
}
function normalizeState(value,registry,previous) {
  value=value || {};
  const state=Object.assign({model:'longsword',effect:'fire',effects:['fire'],art_tier:'base',intensity:100,duration:4,paused:false},previous || {},value);
  let effects=value.effects!==undefined?value.effects:value.effect!==undefined?(value.effect==='none'?[]:[value.effect]):state.effects;
  if (!Array.isArray(effects)||effects.length>3||new Set(effects).size!==effects.length||effects.some(id=>typeof id!=='string'||id==='none'||!registry.effects[id]))throw new Error('Invalid visual composition.');
  if (!registry.models[state.model] || registry.models[state.model].available===false || !registry.models[state.model].tiers?.[state.art_tier]?.available || !Number.isFinite(state.intensity) || state.intensity<0 || state.intensity>150 || state.duration!==4 || typeof state.paused!=='boolean') throw new Error('Invalid visual configuration.');
  return {model:state.model,effect:effects[0]||'none',effects:[...effects],art_tier:state.art_tier,intensity:state.intensity,duration:4,paused:state.paused};
}
async function loadBitmap(url) {
  const response=await fetch(safeLocalURL(url),{credentials:'same-origin',cache:'force-cache'});
  if (!response.ok) throw new Error('Visual artwork could not be loaded.');
  const blob=await response.blob();
  if (typeof createImageBitmap==='function') return createImageBitmap(blob);
  const objectURL=URL.createObjectURL(blob);
  try { return await new Promise((resolve,reject)=>{const image=new Image();image.onload=()=>resolve(image);image.onerror=()=>reject(new Error('Visual artwork could not be decoded.'));image.src=objectURL;}); }
  finally { URL.revokeObjectURL(objectURL); }
}
// Motor visual. Uma textura estática por peça, um emissor reutilizado por efeito.
// O tempo é uma fração do ciclo. Cada quadro é determinístico, inclusive na exportação.
function ForgeEngine(sheet,create,registry){
  const size=640, m=320, count=m*m, tau=2*Math.PI;
  const make=n=>{const c=create(n,n); c.width=n;c.height=n;return c};
  const get=c=>c.getContext('2d',{willReadFrequently:true});
  const frame=make(size),out=get(frame), fx=make(m),paint=get(fx),heat=paint.createImageData(m,m);
  let seed=19371;
  function rng(){seed=seed*16807%2147483647;return seed/2147483647}
  const clamp=v=>Math.min(1,Math.max(v,0));
  // Ruído contínuo e periódico para reproduzir o mesmo movimento no fim do ciclo.
  const field=Float32Array.from({length:128*128},rng);
  function noise(x,y){let a=Math.floor(x),c=Math.floor(y);let u=x-a,v=y-c;u*=u*(3-2*u);v*=v*(3-2*v);
    const l=a&127,h=(a+1)&127, t=(c&127)*128, f=((c+1)&127)*128;
    return (field[l+t]*(1-u)+field[h+t]*u)*(1-v)+(field[l+f]*(1-u)+field[h+f]*u)*v}
  const props={};
  function piece(id,tier='base'){
    const cacheKey=id+':'+tier;if(props[cacheKey])return props[cacheKey];
    const base=registry.models[id],variation=base.tiers?.[tier];
    if(!variation?.available)throw new Error('This artwork tier is not available.');
    const model={...base,...variation},region=model.mask||{};
    const art=make(size),ac=get(art);
    let particleSeed=19371+Object.keys(registry.models).indexOf(id)*1009;
    const random=()=>{particleSeed=particleSeed*16807%2147483647;return particleSeed/2147483647;};
    ac.imageSmoothingQuality='high';
    ac.drawImage(sheet[model.asset || registry.asset],...model.source,...model.destination);
    const small=make(m), sc=get(small);sc.drawImage(art,0,0,m,m);
    const pix=sc.getImageData(0,0,m,m).data;
    const inside=new Uint8Array(count),dist=new Float32Array(count).fill(999);
    const mask=new Float32Array(count),embers=[],rim=[],points=[];
    for(let i=0;i<count;i++)inside[i]=pix[4*i+3]>122?1:0;
    // A silhueta limita o contorno. A espada ganha um recorte adicional entre a guarda e a ponta.
    for(let y=1;y<m-1;y++)for(let x=1;x<m-1;x++){
      let i=y*m+x;
      if(inside[i]&&(!inside[i-1]||!inside[i+1]||!inside[i-m]||!inside[i+m])){
        if(region.diagonal_min!==undefined && x-y<region.diagonal_min)continue;
        if(region.exclude_rect){const r=region.exclude_rect;if(x>r[0]&&y>r[1]&&x<r[2]&&y<r[3])continue;}
        dist[i]=0;rim.push([x,y]);
      }
    }
    // Distância à borda e rastro ascendente do calor.
    for(let i=m+1;i<count-m-1;i++)dist[i]=Math.min(dist[i],dist[i-1]+1,dist[i-m]+1,dist[i-m-1]+1.414,dist[i-m+1]+1.414);
    for(let i=count-m-2;i>m;i--)dist[i]=Math.min(dist[i],dist[i+1]+1,dist[i+m]+1,dist[i+m+1]+1.414,dist[i+m-1]+1.414);
    for(let y=m-2;y>0;y--)for(let x=1;x<m-1;x++){
      const i=y*m+x;mask[i]=Math.max(1-dist[i]/10,mask[i+m]-.018,mask[i+m-1]-.052,mask[i+m+1]-.052,0);
      if(dist[i]<32||mask[i]>.01)points.push(i)
    }
    for(let k=0;k<260;k++){const [x,y]=rim[Math.floor(random()*rim.length)];embers.push({x:x*2,y:y*2,offset:random(),cycles:2+Math.floor(random()*3),size:.56+random()*1.52,reach:38+random()*126,dir:random()*60-23})}
    const shine=Float32Array.from(dist,d=>Math.exp(-d/12)), core=Float32Array.from(dist,d=>Math.exp(-d/2.6));
    return props[cacheKey]={art,inside,dist,mask,embers,rim,shine,core,points:Uint32Array.from(points)};
  }
  function lightning(g,info,t,power){
    // Os arcos nascem em segmentos aleatórios do contorno, com pequenas ramificações.
    let step=Math.floor(t*32),random=(step+1)*613;
    const next=()=>{random=random*16807%2147483647;return random/2147483647};
    g.save();g.globalCompositeOperation='lighter';
    for(let bolt=0;bolt<9;bolt++){
      const pair=info.rim[Math.floor(next()*info.rim.length)];
      let x=pair[0]*2,y=pair[1]*2;const destX=x+(next()-.5)*150,destY=y-50-next()*52;
      let a=x,b=y;g.beginPath();g.moveTo(x,y);
      for(let i=1;i<=12;i++){a=x+(destX-x)*i/12+(next()-.5)*17;b=y+(destY-y)*i/12+(next()-.5)*12;g.lineTo(a,b);
        if(i===5){g.lineTo(a+12,b-9);g.lineTo(a+21,b-8);g.lineTo(a+28,b-23);g.moveTo(a,b)}}
      g.globalAlpha=.17*power;g.lineWidth=6;g.strokeStyle='#7833ff';g.stroke();
      g.globalAlpha=Math.min(.83,power*(.40+next()*.42));g.lineWidth=1.6;g.strokeStyle='#cea7ff';g.stroke();
    }g.restore()
  }

  // Distinct families share geometry, never gameplay bonuses or renamed colors.
  function drawExtra(g,obj,definition,t,power){
    const family=definition.family,c=definition.particle_rgb;
    if(!['acid','sonic','protection','abjuration','concealment','force','light','negative','positive','healing','poison'].includes(family))throw new Error('Visual family has no renderer.');
    const color=(alpha=1)=>`rgba(${c[0]},${c[1]},${c[2]},${Math.min(1,alpha)})`;
    const path=(points,alpha,width=1)=>{g.strokeStyle=color(alpha*power);g.lineWidth=width;g.beginPath();points.forEach((p,i)=>i?g.lineTo(...p):g.moveTo(...p));g.stroke();};
    g.save();g.globalCompositeOperation='source-over';
    const cycle=t*tau;
    for(let i=0;i<64;i++){
      const e=obj.embers[i],age=(t*e.cycles+e.offset)%1,x=e.x,y=e.y;
      const fade=Math.sin(age*Math.PI),a=Math.min(.8,power*.64*fade),r=2+e.size*2;
      if(family==='acid'){
        const xx=x+Math.sin(age*8+e.offset*6)*7,yy=y+age*45;
        g.fillStyle=color(a);g.beginPath();g.ellipse(xx,yy,r*(1-age*.4),r*(1.5+age),0,0,tau);g.fill();
        g.strokeStyle=color(a*.8);g.lineWidth=1;g.beginPath();g.arc(x+Math.sin(cycle+i)*5,y-age*13,2+age*7,0,tau);g.stroke();
      }else if(family==='sonic'){
        if(i%5)continue;
        g.strokeStyle=color(a*.7);g.lineWidth=1.4;g.beginPath();g.ellipse(x,y,4+age*45,3+age*22,e.offset*3,0,tau);g.stroke();
        path([[x-10-age*20,y],[x-4-age*20,y-4],[x+4+age*20,y+4],[x+10+age*20,y]],a*.4,.8);
      }else if(family==='protection'){
        if(i%2)continue;
        const radius=7+3*Math.sin(cycle+e.offset*tau),points=[];
        for(let k=0;k<=6;k++)points.push([x+radius*Math.cos(k*tau/6),y+radius*Math.sin(k*tau/6)]);
        path(points,.35+.2*Math.sin(cycle+e.offset*tau),1.2);
        g.fillStyle=color(.055*power);g.fill();
      }else if(family==='abjuration'){
        if(i%3)continue;
        const span=8+4*fade;g.save();g.translate(x,y);g.rotate(e.offset*tau+cycle*.12);
        path([[-span,-span],[span,-span],[span,span],[-span,span],[-span,-span]],a,1);
        path([[-span,0],[0,-span*.6],[span,0],[0,span*.6],[-span,0]],a*.7,1);
        path([[0,-span-3],[0,span+3]],a*.6,.8);g.restore();
      }else if(family==='concealment'){
        if(i%3)continue;
        const xx=x+Math.sin(cycle+e.offset*tau)*22,yy=y-12+Math.cos(cycle+e.offset*9)*9;
        const fog=g.createRadialGradient(xx,yy,0,xx,yy,27);fog.addColorStop(0,color(.12*power));fog.addColorStop(1,color(0));g.fillStyle=fog;g.fillRect(xx-27,yy-27,54,54);
        path([[xx-22,yy+2],[xx-8,yy-5],[xx+7,yy-2],[xx+24,yy-9]],a*.13,4);
      }else if(family==='force'){
        if(i%3)continue;
        const span=7+age*13;g.fillStyle=color(.07*power*fade);g.strokeStyle=color(a*.6);g.lineWidth=1;
        g.beginPath();g.moveTo(x-span,y);g.lineTo(x,y-span*.6);g.lineTo(x+span,y);g.lineTo(x,y+span*.6);g.closePath();g.fill();g.stroke();
        path([[x-span,y],[x+span,y]],a*.65,1);
      }else if(family==='light'){
        if(i%3)continue;
        const length=5+fade*14;path([[x-length,y],[x+length,y]],a,1);path([[x,y-length],[x,y+length]],a,1);
        path([[x-length*.6,y-length*.6],[x+length*.6,y+length*.6]],a*.6,.7);
        g.fillStyle=`rgba(255,251,220,${a})`;g.fillRect(x-1,y-1,2,2);
      }else if(family==='negative'){
        if(i%2)continue;
        const dx=(320-x)*.08,dy=(320-y)*.08;
        g.strokeStyle=color(a*.75);g.lineWidth=1.3;g.beginPath();g.moveTo(x+e.dir*(1-age),y-e.reach*.35*(1-age));
        g.bezierCurveTo(x+25*Math.sin(cycle+i),y-20,x+dx,y+dy,x,y);g.stroke();
        g.fillStyle=`rgba(30,10,44,${a*.5})`;g.beginPath();g.arc(x,y,2+fade*3,0,tau);g.fill();
      }else if(family==='positive'){
        const xx=x+Math.cos(age*tau+e.offset*tau)*age*17,yy=y-age*45;
        g.fillStyle=color(a);g.beginPath();g.arc(xx,yy,1+fade*2,0,tau);g.fill();
        if(i%6===0){g.strokeStyle=color(a*.5);g.beginPath();g.arc(x,y,3+age*12,0,tau);g.stroke();}
      }else if(family==='healing'){
        if(i%2)continue;
        const gap=(1-age)*8;path([[x-9,y-4],[x-gap,y+3],[x+gap,y-3],[x+9,y+4]],a,1.6);
        path([[x-5,y-7],[x-3,y+6]],a*.6,.8);path([[x+3,y-6],[x+5,y+7]],a*.6,.8);
        g.fillStyle=color(a*.55);g.beginPath();g.arc(x,y,1.5+fade,0,tau);g.fill();
      }else if(family==='poison'){
        if(i%2)continue;
        const xx=x+Math.sin(cycle*2+e.offset*8)*5,yy=y+Math.cos(cycle+e.offset*9)*3;
        g.fillStyle=color(.25*power+.3*power*fade);g.beginPath();g.arc(xx,yy,1.8+e.size,0,tau);g.fill();
        g.strokeStyle=color(a*.55);g.lineWidth=1.3;g.beginPath();g.moveTo(x,y);g.bezierCurveTo(x-12,y-13,x+17,y-21,x+Math.sin(cycle+i)*12,y-32);g.stroke();
      }
    }
    g.restore();
  }
  function render(id,effect,t,intensity=100,effectsOnly=false,tier='base'){
    if(!registry.models[id]||!registry.effects[effect])throw new Error('Unknown visual model or effect.');
    if(!Number.isFinite(t)||!Number.isFinite(intensity)||intensity<0||intensity>150)throw new Error('Invalid visual time or intensity.');
    t=((t%1)+1)%1;
    const definition=registry.effects[effect],style=['fire','ice','lightning','none'].indexOf(definition.family),power=intensity/100;

    const region=registry.models[id].tiers?.[tier]?.mask||registry.models[id].mask||{};
    const obj=piece(id,tier),{art,inside,mask,shine,core,dist,points}=obj;
    const T=t*tau,sy=Math.sin(T),cx=Math.cos(T);
    out.globalCompositeOperation='source-over';out.globalAlpha=1;out.clearRect(0,0,size,size);
    if(!effectsOnly)out.drawImage(art,0,0);
    if(style===3||power===0)return frame;
    if(style<0){drawExtra(out,obj,definition,t,power);return frame;}
    const data=heat.data;data.fill(0);
    const shift=128*t;
    for(let j=0;j<points.length;j++){
      const i=points[j],x=i%m,y=(i/m)|0;
      const d=dist[i],solid=inside[i],s=shine[i],edge=core[i];
      const h=noise(x*.067+2*sy,y*.046+3*cx);
      const turbulence=noise(x*.104+1.3*sy,y*.065+shift);
      const k=noise(x*.21+4*h,y*.12+shift*2);
      const l=noise(x*.46+2*k,y*.31+shift*3);
      const n=.58*turbulence+.29*k+.13*l;
      let red=0,green=0,blue=0;
      if(style===0){
        let xx=x+Math.round((h-.5)*12+(n-.5)*18-(1-s)*4),yy=y+Math.round((k-.5)*9);
        let plume=mask[xx+m*yy]||0;
        let energy=clamp((plume*.95+n*.89+h*.38-.970)*1.71);
        let fire=clamp(energy*(solid?.18:1)*clamp((y-2)/18)+edge*(.70+.43*n));
        let halo=s*(.53+.43*n)*(solid?.85:1);
        red=clamp(fire*2.8)*244+halo*116;
        green=Math.pow(fire,1.77)*176+halo*30;
        blue=Math.pow(fire,3.6)*72+halo*5;
      }else if(style===1){
        const frost=clamp((noise(x*.17+3*sy,y*.18+4*cx)*.47+h*.53-.32)*2.7);
        const v=edge*1.2+frost*s*(1+n);
        red=v*80;green=v*186+s*22;blue=v*244+s*34;
      }else{
        const arc=clamp(.6+Math.sin(T*14+x*.008-y*.018)*.18+.38*k);
        const v=(edge*1.6+s*(.5+1.45*n))*arc;
        red=113*v;green=55*v+edge*44;blue=v*233;
      }
      const o=i*4; const mult=power*(solid?(style===0?.56:.74):1)*clamp(y/16)*clamp((32-d)/10+(style===0?mask[i]*6:0))*(region.diagonal_fade_start!==undefined?clamp((x-y-region.diagonal_fade_start)/region.diagonal_fade_width):1);
      // Encode emitted light with real per-pixel alpha. Zero light stays transparent.
      const rr=red*mult,gg=green*mult,bb=blue*mult,a=clamp(Math.max(rr,gg,bb)/255);
      if(a>0){data[o]=rr/a;data[o+1]=gg/a;data[o+2]=bb/a;data[o+3]=a*255;}
    }
    paint.putImageData(heat,0,0);
    out.save();out.globalCompositeOperation='lighter';out.imageSmoothingEnabled=true;out.drawImage(fx,0,0,size,size);
    if(style===2)lightning(out,obj,t,power);
    const [r,g,b]=definition.particle_rgb;
    for(let index=0;index<obj.embers.length;index++){
      const e=obj.embers[index];const age=(t*e.cycles+e.offset)%1;
      const dx=(style===0?10:18)*Math.sin(age*6.28+e.x)*age;
      const x=e.x+e.dir*age+dx,y=e.y-e.reach*age*(style===0?1:style===1?-.54:.62);
      const strength=clamp(Math.sin(age*Math.PI)*(.50+.5*Math.cos(e.offset*31+age*6.28)**2)*power);
      const sz=e.size*(1-.62*age);
      if(x<=1||y<=2||y>637||x>638)continue;
      out.globalAlpha=strength*clamp(y/30)*clamp((638-y)/26);
      out.fillStyle='rgb('+r+','+g+','+b+')';
      out.fillRect(x,y,sz,(style===0?1.9:1)*sz);
      if(index%6===0){
        out.fillStyle=style===0?'#ffb143':'#d5f3ff';
        out.fillRect(x,y,sz,sz);
        if(style===1){out.fillRect(x-3*sz,y,7*sz,.75);out.fillRect(x,y-3*sz,.75,7*sz)}
      }
    }
    out.restore();return frame;
  }
  const composite=make(size),compose=get(composite);
  function renderStack(model,effects,t,intensity,tier='base'){
    compose.clearRect(0,0,size,size);compose.globalCompositeOperation='source-over';compose.globalAlpha=1;
    compose.drawImage(render(model,'none',t,0,false,tier),0,0);
    const amount=intensity/Math.sqrt(Math.max(1,effects.length));
    for(const effect of effects){compose.drawImage(render(model,effect,t,amount,true,tier),0,0);}
    return composite;
  }
  return {render,renderStack,frame};
}

async function loadRegistryAssets(assetUrl,registry) {
  const names=new Set([registry.asset]);
  for(const model of Object.values(registry.models))for(const tier of Object.values(model.tiers||{}))if(tier.available&&tier.asset)names.add(tier.asset);
  const images={};
  try {for(const name of names)images[name]=await loadBitmap(name===registry.asset?assetUrl:new URL(name,assetUrl).href);return images;}
  catch(error){for(const image of Object.values(images))if(image.close)image.close();throw error;}
}
async function create(options={}) {
  const assetUrl=safeLocalURL(options.assetUrl || defaultAsset);
  const registry=validateRegistry(options.registry || await (await fetch(safeLocalURL(options.registryUrl || defaultRegistry),{credentials:'same-origin',cache:'force-cache'})).json());
  scope.ForgeVisual.FAMILIES=Object.freeze(Object.keys(registry.effects));
  scope.ForgeVisual.MODELS=Object.freeze(Object.keys(registry.models));
  const preference=typeof matchMedia==='function' ? matchMedia('(prefers-reduced-motion: reduce)') : null;
  let state=normalizeState(Object.assign({paused:!!(preference && preference.matches)},options.initialState || {}),registry);
  const images=await loadRegistryAssets(assetUrl,registry);
  const engine=ForgeEngine(images,makeCanvas,registry);
  const canvas=options.canvas || makeCanvas(640,640);canvas.width=640;canvas.height=640;
  const context=canvas.getContext('2d');
  let phase=.22,last=0,handle=null,destroyed=false;
  function render(time=phase) {
    if (destroyed) throw new Error('Visual renderer has been disposed.');
    phase=((time%1)+1)%1;
    context.clearRect(0,0,640,640);context.drawImage(engine.renderStack(state.model,state.effects,phase,state.intensity,state.art_tier),0,0);
    return canvas;
  }
  function tick(now) {
    if (destroyed)return;
    if (state.paused || (typeof document!=='undefined' && document.hidden))last=0;
    else if (!last || now-last>=1000/30) {phase=(phase+(last?(now-last)/4000:0))%1;last=now;render();}
    handle=requestAnimationFrame(tick);
  }
  function update(value) {state=normalizeState(value,registry,state);last=0;render();return {...state,effects:[...state.effects]};}
  function preferenceChanged(event){if(event.matches)update({paused:true});}
  if(preference && preference.addEventListener)preference.addEventListener('change',preferenceChanged);
  render();if(typeof requestAnimationFrame==='function')handle=requestAnimationFrame(tick);
  return {canvas,assetUrl,registry,render,update,pause:value=>update({paused:!!value}),getState:()=>({...state,effects:[...state.effects]}),
    destroy(){if(destroyed)return;destroyed=true;if(handle!==null)cancelAnimationFrame(handle);if(preference&&preference.removeEventListener)preference.removeEventListener('change',preferenceChanged);for(const bitmap of Object.values(images))if(bitmap.close)bitmap.close();canvas.width=canvas.height=1;}};
}
scope.ForgeVisual={create,createEngine:ForgeEngine,makeCanvas,loadBitmap,loadRegistryAssets,normalizeState,validateRegistry,defaultAsset,defaultRegistry};
})(typeof self!=='undefined'?self:globalThis);
