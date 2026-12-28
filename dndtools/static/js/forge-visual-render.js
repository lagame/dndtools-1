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
  const levels=value.effect_intensities===undefined?Object.fromEntries(Object.entries(state.effect_intensities||{}).filter(([id])=>effects.includes(id))):value.effect_intensities;
  if(!levels||typeof levels!=='object'||Array.isArray(levels)||Object.entries(levels).some(([id,n])=>!effects.includes(id)||!Number.isFinite(n)||n<0||n>150))throw new Error('Invalid effect intensity.');
  return {model:state.model,effect:effects[0]||'none',effects:[...effects],art_tier:state.art_tier,intensity:state.intensity,effect_intensities:{...levels},duration:4,paused:state.paused};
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
    // Liquid can wet only the selected surface and detach from its lower edge.
    const wetPixels=sc.createImageData(m,m), lowerEdge=[];
    const wetInside=new Uint8Array(count);
    for(let y=1;y<m-1;y++)for(let x=1;x<m-1;x++){
      const i=y*m+x, excluded=region.exclude_rect;
      if(!inside[i] || (region.diagonal_min!==undefined && x-y<region.diagonal_min) ||
         (excluded && x>excluded[0]&&y>excluded[1]&&x<excluded[2]&&y<excluded[3]))continue;
      wetInside[i]=1;wetPixels.data[i*4+3]=pix[i*4+3];
    }
    for(let x=2;x<m-2;x++)for(let y=m-3;y>1;y--){
      if(wetInside[y*m+x]&&!inside[(y+1)*m+x]){lowerEdge.push([x*2,y*2]);break;}
    }
    const wetMask=make(m);get(wetMask).putImageData(wetPixels,0,0);
    const liquidMask=make(size);get(liquidMask).drawImage(wetMask,0,0,size,size);
    const drips=[];
    for(let attempt=0;attempt<160&&drips.length<13&&lowerEdge.length;attempt++){
      const [x,y]=lowerEdge[Math.floor(random()*lowerEdge.length)];
      if(drips.some(drop=>Math.hypot(drop.x-x,drop.y-y)<23))continue;
      let top=y;
      while(top>2&&wetInside[Math.floor((top-2)/2)*m+Math.floor(x/2)])top-=2;
      drips.push({x,y,top,offset:random(),radius:1.65+random()*1.3,
                  length:14+random()*15,fall:58+random()*60,lean:(random()-.5)*2});
    }
    const smokePoints=[],lightPoints=[];
    for(let i=0;i<count;i++){
      if(dist[i]<44||mask[i]>.001)smokePoints.push(i);
      if(dist[i]<64)lightPoints.push(i);
    }
    // Protection envelops the complete piece, including hilt/guard, rather than
    // reusing the blade-only damage emitters. Cache a signed silhouette distance.
    let wardDistance=new Float32Array(count).fill(999);
    const wardPoints=[];
    for(let y=1;y<m-1;y++)for(let x=1;x<m-1;x++){
      const i=y*m+x;
      if(inside[i]&&(!inside[i-1]||!inside[i+1]||!inside[i-m]||!inside[i+m]))wardDistance[i]=0;
    }
    for(let i=m+1;i<count-m-1;i++)wardDistance[i]=Math.min(wardDistance[i],wardDistance[i-1]+1,wardDistance[i-m]+1,wardDistance[i-m-1]+1.414,wardDistance[i-m+1]+1.414);
    for(let i=count-m-2;i>m;i--)wardDistance[i]=Math.min(wardDistance[i],wardDistance[i+1]+1,wardDistance[i+m]+1,wardDistance[i+m+1]+1.414,wardDistance[i+m-1]+1.414);
    for(let i=0;i<count;i++)if(inside[i])wardDistance[i]=-wardDistance[i];
    // Smooth small silhouette notches into one rounded field, rather than a
    // traced outline. Two separable box passes approximate a soft convolution.
    for(let pass=0;pass<2;pass++)for(const vertical of [false,true]){
      const softened=new Float32Array(count);
      for(let line=0;line<m;line++){
        const at=position=>vertical?Math.max(0,Math.min(m-1,position))*m+line:line*m+Math.max(0,Math.min(m-1,position));
        let sum=0;for(let k=-4;k<=4;k++)sum+=wardDistance[at(k)];
        for(let p=0;p<m;p++){
          softened[at(p)]=sum/9;
          sum+=wardDistance[at(p+5)]-wardDistance[at(p-4)];
        }
      }
      wardDistance=softened;
    }
    for(let i=0;i<count;i++)if(wardDistance[i]<40)wardPoints.push(i);
    const shine=Float32Array.from(dist,d=>Math.exp(-d/12)), core=Float32Array.from(dist,d=>Math.exp(-d/2.6));
    return props[cacheKey]={art,inside,dist,mask,embers,rim,shine,core,liquidMask,drips,coatings:{},
      wardDistance,wardPoints:Uint32Array.from(wardPoints),smokePoints:Uint32Array.from(smokePoints),lightPoints:Uint32Array.from(lightPoints),points:Uint32Array.from(points)};
  }
  function lightning(g,info,t,power){
    // Os arcos nascem em segmentos aleatórios do contorno, com pequenas ramificações.
    let step=Math.floor(t*32),random=(step+1)*613;
    const next=()=>{random=random*16807%2147483647;return random/2147483647};
    g.save();g.globalCompositeOperation='lighter';
    const reach=.4+.6*power;
    for(let bolt=0;bolt<Math.ceil(9*power);bolt++){
      const pair=info.rim[Math.floor(next()*info.rim.length)];
      let x=pair[0]*2,y=pair[1]*2;const destX=x+(next()-.5)*150*reach,destY=y-(50+next()*52)*reach;
      let a=x,b=y;g.beginPath();g.moveTo(x,y);
      for(let i=1;i<=12;i++){a=x+(destX-x)*i/12+(next()-.5)*17;b=y+(destY-y)*i/12+(next()-.5)*12;g.lineTo(a,b);
        if(i===5){g.lineTo(a+12,b-9);g.lineTo(a+21,b-8);g.lineTo(a+28,b-23);g.moveTo(a,b)}}
      g.globalAlpha=.17*power;g.lineWidth=6;g.strokeStyle='#7833ff';g.stroke();
      g.globalAlpha=Math.min(.83,power*(.40+next()*.42));g.lineWidth=1.6;g.strokeStyle='#cea7ff';g.stroke();
    }g.restore()
  }

  const liquidFilm=make(size),film=get(liquidFilm);
  function drawLiquid(g,obj,family,t,power){
    const viscous=family==='poison', strength=power, flow=.35+.65*power;
    const activeDrips=obj.drips.filter(drop=>drop.offset<Math.min(1,power));
    const palette=viscous
      ? {dark:'#142f22',body:'#386b39',light:'#b5cb86',shine:'#e9ecc6'}
      : {dark:'#35491b',body:'#82ac35',light:'#c2df71',shine:'#edf3c2'};
    if(!obj.coatings[family]){
      const coating=make(size),ctx=get(coating);
      const wash=ctx.createLinearGradient(80,540,560,80);
      wash.addColorStop(0,palette.dark);wash.addColorStop(.43,palette.body);wash.addColorStop(1,palette.light);
      ctx.fillStyle=wash;ctx.fillRect(0,0,size,size);
      ctx.globalCompositeOperation='destination-in';ctx.drawImage(obj.liquidMask,0,0);
      obj.coatings[family]=coating;
    }
    g.save();g.globalCompositeOperation='source-over';
    g.globalAlpha=(viscous?.38:.28)*strength;g.drawImage(obj.coatings[family],0,0);g.globalAlpha=1;
    film.clearRect(0,0,size,size);film.globalCompositeOperation='source-over';
    // Fine moving rivulets are clipped to the blade instead of floating beside it.
    for(const drop of activeDrips){
      const pulse=.5+.5*Math.sin(t*tau*(viscous?1:2)+drop.offset*tau);
      film.lineCap='round';film.lineWidth=(viscous?2.6:1.4)*strength;
      film.strokeStyle=palette.body;film.globalAlpha=.32+.20*pulse;
      film.beginPath();film.moveTo(drop.x-2,drop.top-1);
      film.bezierCurveTo(drop.x+2,drop.top+(drop.y-drop.top)*.3,drop.x-1,drop.y-5,drop.x,drop.y+2);film.stroke();
      film.strokeStyle=palette.shine;film.lineWidth=.65;film.globalAlpha=.13+.16*pulse;
      film.beginPath();film.moveTo(drop.x-1,drop.top);film.lineTo(drop.x-1,drop.y);film.stroke();
    }
    film.globalAlpha=1;film.globalCompositeOperation='destination-in';film.drawImage(obj.liquidMask,0,0);
    film.globalCompositeOperation='source-over';g.drawImage(liquidFilm,0,0);
    for(const drop of activeDrips){
      const age=(t*(viscous?1:(drop.offset>.55?3:2))+drop.offset)%1, release=(viscous?.70:.43)/Math.sqrt(flow);
      const attached=age<release, growth=Math.min(1,age/release);
      const fall=attached?0:(age-release)/(1-release);
      const radius=drop.radius*(viscous?1.85:1.45)*(.7+.3*strength)*(.22+.78*Math.sqrt(growth));
      const neck=drop.length*(viscous?1.35:.75)*flow*Math.pow(growth,2.7);
      const distance=neck+(attached?0:drop.fall*(viscous?.70:1.2)*flow*fall*fall+fall*8);
      const x=drop.x+drop.lean*fall*3,y=drop.y+distance;
      const alpha=strength*clamp(age/.055)*(1-clamp((fall-.73)/.27));
      if(alpha<=0)continue;
      // The attached meniscus stretches, narrows, then separates under gravity.
      if(attached){
        const width=radius*(viscous?.65:.44)*(1-.78*Math.pow(growth,3));
        const liquid=g.createLinearGradient(drop.x-radius,drop.y,drop.x+radius,drop.y);
        liquid.addColorStop(0,palette.dark);liquid.addColorStop(.35,palette.light);liquid.addColorStop(1,palette.body);
        g.fillStyle=liquid;g.globalAlpha=alpha*.76;
        g.beginPath();g.moveTo(drop.x-radius*.8,drop.y-2);
        g.bezierCurveTo(drop.x-width,drop.y+neck*.35,x-width,y-radius*.7,x-radius*.6,y);
        g.lineTo(x+radius*.6,y);
        g.bezierCurveTo(x+width,y-radius*.7,drop.x+width,drop.y+neck*.35,drop.x+radius*.8,drop.y-2);
        g.closePath();g.fill();
      }else if(fall<.17){
        g.globalAlpha=alpha*(1-fall/.17)*.6;g.strokeStyle=palette.body;g.lineWidth=.8;
        g.beginPath();g.moveTo(drop.x,drop.y-1);g.lineTo(drop.x,drop.y+drop.length*(1-fall/.17));g.stroke();
      }
      g.save();g.translate(x,y);g.scale(1,attached?1.12:1.2+.35*fall);
      const body=g.createRadialGradient(-radius*.35,-radius*.45,radius*.08,0,0,radius*1.2);
      body.addColorStop(0,palette.light);body.addColorStop(.48,palette.body);body.addColorStop(1,palette.dark);
      g.globalAlpha=alpha*(viscous?.90:.79);g.fillStyle=body;
      g.beginPath();g.ellipse(0,0,radius,radius,0,0,tau);g.fill();
      g.globalAlpha=alpha*.65;g.strokeStyle=palette.shine;g.lineWidth=.7;
      g.beginPath();g.ellipse(-radius*.18,-radius*.2,radius*.53,radius*.55,-.35,Math.PI,Math.PI*1.57);g.stroke();
      g.restore();
      // Sparse microdroplets follow the same falling stream, never rising bubbles.
      if(!viscous&&fall>.25&&fall<.85&&drop.offset>.55){
        g.globalAlpha=alpha*.45;g.fillStyle=palette.light;
        g.beginPath();g.ellipse(x-drop.lean,y-6-7*fall,radius*.28,radius*.40,0,0,tau);g.fill();
      }
    }
    g.restore();
  }

  function drawNegative(g,obj,t,power){
    const data=heat.data;data.fill(0);
    const cycle=t*tau, cx=Math.cos(cycle),sy=Math.sin(cycle);
    const flow=.25+.75*power, radius=4+12*power, extent=14+20*power;
    const orbit=.4+1.4*power, veinWidth=25/(.5+.5*power);
    // A continuous density field curls around the actual silhouette. It is not
    // a collection of circles or outlined particles; violet lives inside it.
    for(const i of obj.smokePoints){
      const x=i%m,y=(i/m)|0,d=obj.dist[i];
      const wx=(noise(x*.029+cx*flow*1.2,y*.029+sy*flow*1.2)-.5)*16*flow;
      const wy=(noise(x*.029+37-sy*flow,y*.029+13+cx*flow)-.5)*13*flow;
      const xx=Math.max(0,Math.min(m-1,Math.round(x+wx)));
      const yy=Math.max(0,Math.min(m-1,Math.round(y+wy)));
      const warped=yy*m+xx;
      const attached=Math.exp(-obj.dist[warped]/radius)*clamp((extent-d)/12);
      const plume=Math.pow(Math.max(0,obj.mask[warped]),2.7/(.8+power))*clamp(obj.mask[i]*4);
      const envelope=Math.max(attached,plume*.85);
      if(envelope<.003)continue;
      const broad=noise((x+wx)*.064+cx*orbit,(y+wy)*.064+sy*orbit);
      const fine=noise(x*.15+wx*.10-sy*2*flow,y*.15+wy*.10+cx*2*flow);
      const detail=noise(x*.32+cx*3*flow,y*.32+sy*3*flow);
      const billow=.60*broad+.28*fine+.12*detail;
      const density=clamp((billow-(.36-.13*power))*2.3)*envelope;
      const veins=Math.pow(clamp(1-Math.abs(fine-.51)*veinWidth),2)*clamp((broad-(.53-.18*power))*3);
      const pulse=.15+.85*Math.pow(.5+.5*Math.sin(cycle*2+Math.sin(cycle*3)*power*.7+broad*9+x*.018),3);
      const energy=veins*pulse*Math.pow(envelope,.6);
      const border=clamp(x/12)*clamp(y/12)*clamp((m-1-x)/12)*clamp((m-1-y)/12);
      const alpha=clamp(power*(density*(obj.inside[i]?.42:.92)+energy*.24))*border;
      if(alpha<.003)continue;
      const light=clamp(energy*3),offset=i*4;
      data[offset]=11+light*149;
      data[offset+1]=8+light*42;
      data[offset+2]=20+light*225;
      data[offset+3]=alpha*255;
    }
    paint.putImageData(heat,0,0);
    g.save();g.globalCompositeOperation='source-over';g.imageSmoothingEnabled=true;
    g.drawImage(fx,0,0,size,size);g.restore();
  }

  function drawProtection(g,obj,t,power){
    const data=heat.data;data.fill(0);
    const cycle=t*tau,cx=Math.cos(cycle),sy=Math.sin(cycle);
    const reach=5+10*power,activity=.35+.65*power;
    // A translucent, continuous membrane with travelling grazing reflections.
    // The field stays attached to the silhouette; no expanding polygon sprites.
    for(const i of obj.wardPoints){
      const x=i%m,y=(i/m)|0,d=obj.wardDistance[i];
      const flow=noise(x*.025+cx*.5*activity,y*.025+sy*.5*activity);
      const bend=Math.sin(x*.028+y*.019-cycle)*1.1*activity+(flow-.5)*2;
      const edge=d-reach-bend;
      const grazing=Math.pow(.5+.5*Math.sin(x*.018+y*.025-cycle+flow*2),8);
      const sweep=Math.pow(.5+.5*Math.sin(x*.025-y*.016+cycle*2+flow*3),14);
      const rim=Math.exp(-Math.pow(edge/(1.6+.55*power),2));
      const bloom=Math.exp(-Math.pow(edge/(4+3*power),2));
      const film=clamp((reach+3-d)/6)*clamp((d+6)/8);
      const ripple=Math.pow(.5+.5*Math.sin(d*.32-cycle*2+flow*4),10)*film*grazing;
      const reflection=rim*.40*grazing+ripple*.20*activity;
      const halo=Math.exp(-Math.pow(Math.max(0,d)/(reach+4),2));
      const surface=obj.inside[i]?sweep*.09*activity:film*(.012+.02*flow)+sweep*film*.08*activity+halo*.035;
      const border=clamp(x/10)*clamp(y/10)*clamp((m-1-x)/10)*clamp((m-1-y)/10);
      const alpha=clamp((surface+reflection+bloom*(.01+.14*grazing))*Math.sqrt(power))*border;
      if(alpha<.003)continue;
      const pearl=clamp(reflection*2+sweep*.35),offset=i*4;
      data[offset]=71+pearl*163;data[offset+1]=151+pearl*93;data[offset+2]=204+pearl*49;
      data[offset+3]=alpha*255;
    }
    paint.putImageData(heat,0,0);
    g.save();g.globalCompositeOperation='source-over';g.imageSmoothingEnabled=true;
    g.drawImage(fx,0,0,size,size);g.restore();
  }

  function drawLight(g,obj,t,power){
    const data=heat.data;data.fill(0);
    const cycle=t*tau,cx=Math.cos(cycle),sy=Math.sin(cycle);
    const reach=5+18*Math.pow(power,1.4),activity=.35+.65*power,gain=Math.sqrt(power);
    // Light is emitted by the metal itself: a warm diffuse bloom and a white
    // travelling sheen. No detached stars, crosses or polygon particles.
    for(const i of obj.lightPoints){
      const x=i%m,y=(i/m)|0,d=obj.dist[i],solid=obj.inside[i];
      const flow=noise(x*.023+cx*.7*activity,y*.023+sy*.7*activity);
      const sweep=Math.pow(.5+.5*Math.sin((x-y)*.020-cycle+(flow-.5)*1.5),10/(.5+.5*power));
      const glint=Math.pow(.5+.5*Math.sin((x+y)*.035+cycle*2+flow),12);
      const halo=Math.exp(-Math.pow(d/reach,2))*(.65+.35*sweep);
      const core=Math.exp(-Math.pow(d/(1+2*power),2))*(.40+.50*sweep+.10*glint*activity);
      const surface=Math.exp(-d/8)*(.10+.13*power+sweep*.28*activity+glint*.08*activity);
      const border=clamp(x/10)*clamp(y/10)*clamp((m-1-x)/10)*clamp((m-1-y)/10)*clamp((64-d)/16);
      const emission=((solid?surface:halo*(.32+.25*power))+core*.65)*gain;
      const alpha=Math.min(solid?.72:1,emission)*border;
      if(alpha<.003)continue;
      const white=clamp(core*1.6+(solid?sweep*.55:0)),offset=i*4;
      data[offset]=255;data[offset+1]=202+white*52;data[offset+2]=95+white*151;
      data[offset+3]=alpha*255;
    }
    paint.putImageData(heat,0,0);
    g.save();g.globalCompositeOperation='source-over';g.imageSmoothingEnabled=true;
    g.drawImage(fx,0,0,size,size);g.restore();
  }

  function sonicField(obj){
    if(obj.sonicDistance)return;
    // Exact Euclidean distance keeps pressure fronts curved at tips/corners;
    // the cheaper chamfer field used by other effects makes visible octagons.
    let squared=new Float64Array(count).fill(1e9);
    for(const [x,y] of obj.rim)squared[y*m+x]=0;
    const sites=new Int32Array(m),cuts=new Float64Array(m+1),line=new Float64Array(m);
    for(const vertical of [false,true]){
      const next=new Float64Array(count);
      for(let row=0;row<m;row++){
        const at=q=>vertical?q*m+row:row*m+q;
        for(let q=0;q<m;q++)line[q]=squared[at(q)];
        let k=0;sites[0]=0;cuts[0]=-Infinity;cuts[1]=Infinity;
        for(let q=1;q<m;q++){
          let split;
          do{
            const v=sites[k];split=((line[q]+q*q)-(line[v]+v*v))/(2*(q-v));
            if(split>cuts[k])break;k--;
          }while(k>=0);
          k++;sites[k]=q;cuts[k]=split;cuts[k+1]=Infinity;
        }
        k=0;
        for(let q=0;q<m;q++){
          while(cuts[k+1]<q)k++;
          next[at(q)]=(q-sites[k])**2+line[sites[k]];
        }
      }
      squared=next;
    }
    obj.sonicDistance=Float32Array.from(squared,value=>Math.sqrt(value));
    const points=[];for(let i=0;i<count;i++)if(obj.sonicDistance[i]<64)points.push(i);
    obj.sonicPoints=Uint32Array.from(points);
  }

  function drawSonic(g,obj,t,power){
    sonicField(obj);
    const data=heat.data;data.fill(0);
    const cycle=t*tau,cx=Math.cos(cycle),sy=Math.sin(cycle);
    const reach=8+25*power,wavelength=20/(.65+.35*power),gain=Math.sqrt(power);
    // Coherent pressure fronts propagate from the actual surface. Paired light
    // and dark ridges suggest compression/refraction instead of floating rings.
    for(const i of obj.sonicPoints){
      const x=i%m,y=(i/m)|0,d=obj.sonicDistance[i],solid=obj.inside[i];
      const flow=noise(x*.018+cx*.35,y*.018+sy*.35);
      const phase=d/wavelength*tau-cycle*3+(flow-.5)*3;
      const compression=Math.pow(.5+.5*Math.cos(phase),12);
      const refraction=Math.pow(.5+.5*Math.cos(phase-.70),10);
      const direction=Math.pow(clamp((Math.sin((x-y)*.027+flow*4+sy*.3)-.05)/.95),2);
      const envelope=Math.exp(-Math.pow(d/reach,2))*clamp((reach+12-d)/12)*clamp(d/3);
      const resonance=Math.pow(.5+.5*Math.sin((x+y)*.09-cycle*8),8)*Math.exp(-d/2.4);
      const bright=compression*direction*envelope,shade=refraction*direction*envelope;
      const border=clamp(x/10)*clamp(y/10)*clamp((m-1-x)/10)*clamp((m-1-y)/10)*clamp((64-d)/12);
      const alpha=clamp((solid?resonance*.20:bright*.58+shade*.25+resonance*.10)*gain)*border;
      if(alpha<.003)continue;
      const silver=solid?1:bright/(bright+shade*.65+.001),offset=i*4;
      data[offset]=64+silver*162;data[offset+1]=93+silver*149;data[offset+2]=108+silver*141;
      data[offset+3]=alpha*255;
    }
    paint.putImageData(heat,0,0);
    g.save();g.globalCompositeOperation='source-over';g.imageSmoothingEnabled=true;
    g.drawImage(fx,0,0,size,size);g.restore();
  }

  // Distinct families share geometry, never gameplay bonuses or renamed colors.
  function drawExtra(g,obj,definition,t,power){
    const family=definition.family,c=definition.particle_rgb;
    if(family==='acid'||family==='poison'){drawLiquid(g,obj,family,t,power);return;}
    if(family==='negative'){drawNegative(g,obj,t,power);return;}
    if(family==='protection'){drawProtection(g,obj,t,power);return;}
    if(family==='light'){drawLight(g,obj,t,power);return;}
    if(family==='sonic'){drawSonic(g,obj,t,power);return;}
    if(!['acid','sonic','protection','abjuration','concealment','force','light','negative','positive','healing','poison'].includes(family))throw new Error('Visual family has no renderer.');
    const color=(alpha=1)=>`rgba(${c[0]},${c[1]},${c[2]},${Math.min(1,alpha)})`;
    const path=(points,alpha,width=1)=>{g.strokeStyle=color(alpha*power);g.lineWidth=width;g.beginPath();points.forEach((p,i)=>i?g.lineTo(...p):g.moveTo(...p));g.stroke();};
    g.save();g.globalCompositeOperation='source-over';
    const cycle=t*tau;
    for(let i=0;i<64;i++){
      const e=obj.embers[i],age=(t*e.cycles+e.offset)%1,x=e.x,y=e.y;
      if(e.offset>Math.min(1,power))continue;
      const spacing={abjuration:3,concealment:3,force:3,healing:2}[family]||1;
      if(i%spacing)continue;
      // Scale each motif around its emitter, never scale the equipment artwork.
      const spread=.4+.6*power;
      g.save();g.translate(x,y);g.scale(spread,spread);g.translate(-x,-y);
      const fade=Math.sin(age*Math.PI),a=Math.min(.8,power*.64*fade);
      if(family==='abjuration'){
        const span=8+4*fade;g.save();g.translate(x,y);g.rotate(e.offset*tau+cycle*.12);
        path([[-span,-span],[span,-span],[span,span],[-span,span],[-span,-span]],a,1);
        path([[-span,0],[0,-span*.6],[span,0],[0,span*.6],[-span,0]],a*.7,1);
        path([[0,-span-3],[0,span+3]],a*.6,.8);g.restore();
      }else if(family==='concealment'){
        const xx=x+Math.sin(cycle+e.offset*tau)*22,yy=y-12+Math.cos(cycle+e.offset*9)*9;
        const fog=g.createRadialGradient(xx,yy,0,xx,yy,27);fog.addColorStop(0,color(.12*power));fog.addColorStop(1,color(0));g.fillStyle=fog;g.fillRect(xx-27,yy-27,54,54);
        path([[xx-22,yy+2],[xx-8,yy-5],[xx+7,yy-2],[xx+24,yy-9]],a*.13,4);
      }else if(family==='force'){
        const span=7+age*13;g.fillStyle=color(.07*power*fade);g.strokeStyle=color(a*.6);g.lineWidth=1;
        g.beginPath();g.moveTo(x-span,y);g.lineTo(x,y-span*.6);g.lineTo(x+span,y);g.lineTo(x,y+span*.6);g.closePath();g.fill();g.stroke();
        path([[x-span,y],[x+span,y]],a*.65,1);
      }else if(family==='positive'){
        const xx=x+Math.cos(age*tau+e.offset*tau)*age*17,yy=y-age*45;
        g.fillStyle=color(a);g.beginPath();g.arc(xx,yy,1+fade*2,0,tau);g.fill();
        if(i%6===0){g.strokeStyle=color(a*.5);g.beginPath();g.arc(x,y,3+age*12,0,tau);g.stroke();}
      }else if(family==='healing'){
        const gap=(1-age)*8;path([[x-9,y-4],[x-gap,y+3],[x+gap,y-3],[x+9,y+4]],a,1.6);
        path([[x-5,y-7],[x-3,y+6]],a*.6,.8);path([[x+3,y-6],[x+5,y+7]],a*.6,.8);
        g.fillStyle=color(a*.55);g.beginPath();g.arc(x,y,1.5+fade,0,tau);g.fill();
      }
      g.restore();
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
    const shift=128*t,spread=.4+.6*power;
    for(let j=0;j<points.length;j++){
      const i=points[j],x=i%m,y=(i/m)|0;
      const d=dist[i],solid=inside[i],s=shine[i],edge=core[i];
      const h=noise(x*.067+2*sy*spread,y*.046+3*cx*spread);
      const turbulence=noise(x*.104+1.3*sy*spread,y*.065+shift);
      const k=noise(x*.21+4*h,y*.12+shift*2);
      const l=noise(x*.46+2*k,y*.31+shift*3);
      const n=.58*turbulence+.29*k+.13*l;
      let red=0,green=0,blue=0;
      if(style===0){
        let xx=x+Math.round((h-.5)*12+(n-.5)*18-(1-s)*4),yy=y+Math.round((k-.5)*9);
        let plume=Math.pow(mask[xx+m*yy]||0,1/spread);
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
      if(e.offset>Math.min(1,power))continue;
      const dx=(style===0?10:18)*Math.sin(age*6.28+e.x)*age*spread;
      const x=e.x+e.dir*age*spread+dx,y=e.y-e.reach*age*(style===0?1:style===1?-.54:.62)*spread;
      const strength=clamp(Math.sin(age*Math.PI)*(.50+.5*Math.cos(e.offset*31+age*6.28)**2)*power);
      const sz=e.size*(1-.62*age)*spread;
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
  function renderStack(model,effects,t,intensity,tier='base',levels={}){
    compose.clearRect(0,0,size,size);compose.globalCompositeOperation='source-over';compose.globalAlpha=1;
    compose.drawImage(render(model,'none',t,0,false,tier),0,0);
    const amount=intensity/Math.sqrt(Math.max(1,effects.length));
    for(const effect of effects){compose.drawImage(render(model,effect,t,levels[effect]??amount,true,tier),0,0);}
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
    context.clearRect(0,0,640,640);context.drawImage(engine.renderStack(state.model,state.effects,phase,state.intensity,state.art_tier,state.effect_intensities),0,0);
    return canvas;
  }
  function tick(now) {
    if (destroyed)return;
    if (state.paused || (typeof document!=='undefined' && document.hidden))last=0;
    else if (!last || now-last>=1000/30) {phase=(phase+(last?(now-last)/4000:0))%1;last=now;render();}
    handle=requestAnimationFrame(tick);
  }
  const snapshot=()=>({...state,effects:[...state.effects],effect_intensities:{...state.effect_intensities}});
  function update(value) {state=normalizeState(value,registry,state);last=0;render();return snapshot();}
  function preferenceChanged(event){if(event.matches)update({paused:true});}
  if(preference && preference.addEventListener)preference.addEventListener('change',preferenceChanged);
  render();if(typeof requestAnimationFrame==='function')handle=requestAnimationFrame(tick);
  return {canvas,assetUrl,registry,render,update,pause:value=>update({paused:!!value}),getState:snapshot,
    destroy(){if(destroyed)return;destroyed=true;if(handle!==null)cancelAnimationFrame(handle);if(preference&&preference.removeEventListener)preference.removeEventListener('change',preferenceChanged);for(const bitmap of Object.values(images))if(bitmap.close)bitmap.close();canvas.width=canvas.height=1;}};
}
scope.ForgeVisual={create,createEngine:ForgeEngine,makeCanvas,loadBitmap,loadRegistryAssets,normalizeState,validateRegistry,defaultAsset,defaultRegistry};
})(typeof self!=='undefined'?self:globalThis);
