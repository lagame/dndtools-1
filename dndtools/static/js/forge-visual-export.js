/* Local-only Forge animation encoding. No frame, image, or media upload.
 * GIF: gifenc 1.0.3 (MIT). MP4: h264-mp4-encoder 1.0.12 (MIT),
 * narrowly adapted Emscripten wrappers; original and licenses are preserved.
 * Animated WebP: RIFF/ANIM/ANMF muxing per Google's container specification. */
(function(scope){
'use strict';
const workerContext=typeof document==='undefined'&&typeof importScripts==='function';
const ownURL=workerContext?scope.location.href:document.currentScript.src;
const localURL=path=>new URL(path,ownURL).href;
const RENDER_URL=localURL('forge-visual-render.js');
const GIF_URL=localURL('../vendor/forge-visual/gifenc-1.0.3.js');
const GIF_ESM_URL=localURL('../vendor/forge-visual/gifenc-1.0.3.esm.js');
const MP4_URL=localURL('../vendor/forge-visual/h264-mp4-encoder-1.0.12-csp.js');
const MAX_BYTES=64*1024*1024;
const FORMATS=Object.freeze({
 png:{mime:'image/png',width:640,height:640,fps:0,duration:0,alpha:'full'},
 gif:{mime:'image/gif',width:400,height:400,fps:20,duration:4,alpha:'1-bit'},
 mp4:{mime:'video/mp4',width:640,height:640,fps:24,duration:4,alpha:'none',background:'#18222c'},
 webp:{mime:'image/webp',width:640,height:640,fps:20,duration:4,alpha:'full'}
});
let gifLibrary=null,mp4Promise=null,busy=false;
function abortError(){return new DOMException('Export cancelled.','AbortError');}
function check(signal){if(signal&&signal.aborted)throw abortError();}
const yieldTime=()=>new Promise(resolve=>setTimeout(resolve,0));
function script(src){return new Promise((resolve,reject)=>{const tag=document.createElement('script');tag.src=src;tag.onload=resolve;tag.onerror=()=>reject(new Error('Local encoder could not be loaded.'));document.head.append(tag);});}
async function loadGIF(){
 if(gifLibrary)return gifLibrary;
 if(workerContext){const previous=scope.exports;scope.exports={};try{importScripts(GIF_URL);gifLibrary=scope.exports;}finally{if(previous===undefined)delete scope.exports;else scope.exports=previous;}}
 else gifLibrary=await import(GIF_ESM_URL);
 return gifLibrary;
}
async function loadMP4(){
 if(!mp4Promise)mp4Promise=(async()=>{if(workerContext)importScripts(MP4_URL);else await script(MP4_URL);if(!scope.HME)throw new Error('H.264 encoder unavailable.');return scope.HME;})();
 return mp4Promise;
}
async function canvasBlob(canvas,type,quality){
 const blob=typeof canvas.convertToBlob==='function'?await canvas.convertToBlob({type,quality}):await new Promise(resolve=>canvas.toBlob(resolve,type,quality));
 if(!blob||blob.type!==type)throw new Error('This browser cannot encode the requested format.');
 return blob;
}
function join(parts){const n=parts.reduce((sum,p)=>sum+p.length,0);if(n>MAX_BYTES)throw new Error('The export exceeds the local memory limit.');const out=new Uint8Array(n);let at=0;for(const p of parts){out.set(p,at);at+=p.length;}return out;}
function le24(value){return Uint8Array.of(value&255,(value>>>8)&255,(value>>>16)&255);}
function le32(value){return Uint8Array.of(value&255,(value>>>8)&255,(value>>>16)&255,(value>>>24)&255);}
function ascii(text){return Uint8Array.from(text,c=>c.charCodeAt(0));}
function chunk(tag,data){return join([ascii(tag),le32(data.length),data,data.length%2?Uint8Array.of(0):new Uint8Array(0)]);}
function stillWebPChunks(bytes){
 const text=(at,len)=>String.fromCharCode(...bytes.subarray(at,at+len));
 if(text(0,4)!=='RIFF'||text(8,4)!=='WEBP')throw new Error('The browser did not produce a WebP image.');
 const view=new DataView(bytes.buffer,bytes.byteOffset,bytes.byteLength),parts=[];
 let bitstreams=0;
 for(let at=12;at+8<=bytes.length;){const tag=text(at,4),n=view.getUint32(at+4,true),end=at+8+n+(n%2);if(end>bytes.length)throw new Error('Invalid WebP chunk.');
  if(['ALPH','VP8 ','VP8L'].includes(tag)){parts.push(bytes.slice(at,end));if(tag!=='ALPH')bitstreams++;}at=end;
 }
 if(bitstreams!==1)throw new Error('Invalid still WebP frame.');return join(parts);
}
function animatedWebP(frames,width,height,delay){
 const extended=join([Uint8Array.of(0x12,0,0,0),le24(width-1),le24(height-1)]); // animation + alpha
 const animation=new Uint8Array(6); // transparent background; infinite loop
 const parts=[ascii('WEBP'),chunk('VP8X',extended),chunk('ANIM',animation)];
 for(const frame of frames){const header=join([le24(0),le24(0),le24(width-1),le24(height-1),le24(delay),Uint8Array.of(2)]);parts.push(chunk('ANMF',join([header,frame])));}
 const payload=join(parts);return join([ascii('RIFF'),le32(payload.length),payload]);
}
function transparentPixels(pixels){
 // Quantization uses one alpha bit, not a promise of smooth alpha.
 for(let i=0;i<pixels.length;i+=4){if(pixels[i+3]<=48){pixels[i]=pixels[i+1]=pixels[i+2]=pixels[i+3]=0;}else pixels[i+3]=255;}
 return pixels;
}
async function encode(job,onProgress,signal){
 if(!FORMATS[job.format])throw new Error('Unsupported export format.');
 const format=FORMATS[job.format],registry=scope.ForgeVisual.validateRegistry(job.registry);
 const state=scope.ForgeVisual.normalizeState(job.state,registry);
 const asset=new URL(job.assetUrl,scope.location.href);
 if(asset.origin!==scope.location.origin)throw new Error('Visual assets must use the same origin.');
 let images={},encoder=null;
 const canvas=scope.ForgeVisual.makeCanvas(format.width,format.height),ctx=canvas.getContext('2d',{willReadFrequently:true});
 try{
  check(signal);onProgress({completed:0,total:format.fps*4||1,percent:0,phase:'loading'});
  images=await scope.ForgeVisual.loadRegistryAssets(asset.href,registry);check(signal);
  const engine=scope.ForgeVisual.createEngine(images,scope.ForgeVisual.makeCanvas,registry);
  const count=format.fps*4||1;
  function frame(index){
   ctx.clearRect(0,0,format.width,format.height);
   if(job.format==='mp4'){ctx.fillStyle=format.background;ctx.fillRect(0,0,format.width,format.height);}
   ctx.drawImage(engine.renderStack(state.model,state.effects,job.format==='png'?.22:index/count,state.intensity,state.art_tier,state.effect_intensities),0,0,format.width,format.height);
   return ctx.getImageData(0,0,format.width,format.height).data;
  }
  let blob;
  if(job.format==='png'){frame(0);blob=await canvasBlob(canvas,'image/png');}
  else if(job.format==='webp'){
   const frames=[];let accumulated=0;
   for(let i=0;i<count;i++){check(signal);frame(i);const bytes=new Uint8Array(await(await canvasBlob(canvas,'image/webp',.9)).arrayBuffer());const parts=stillWebPChunks(bytes);accumulated+=parts.length;if(accumulated>MAX_BYTES)throw new Error('The export exceeds the local memory limit.');frames.push(parts);onProgress({completed:i+1,total:count,percent:Math.round((i+1)/count*100),phase:'encoding'});if(i%4===0)await yieldTime();}
   blob=new Blob([animatedWebP(frames,format.width,format.height,1000/format.fps)],{type:format.mime});
  }else if(job.format==='gif'){
   const lib=await loadGIF();check(signal);encoder=lib.GIFEncoder();
   const mixed=new Uint8Array(format.width*format.height*4);
   for(let i=0;i<5;i++){const data=transparentPixels(frame(i*Math.floor(count/5)));for(let j=i*4;j<data.length;j+=20)mixed.set(data.subarray(j,j+4),j);}
   let palette=lib.quantize(mixed,255,{format:'rgba4444',oneBitAlpha:true,clearAlpha:true});
   let transparentIndex=palette.findIndex(color=>color[3]===0);
   if(transparentIndex<0){transparentIndex=palette.length;palette.push([0,0,0,0]);}
   for(let i=0;i<count;i++){check(signal);const pixels=transparentPixels(frame(i));const indices=lib.applyPalette(pixels,palette,'rgba4444');
    // Explicit index assignment preserves the transparent bit for every frame.
    for(let k=0;k<indices.length;k++)if(pixels[k*4+3]===0)indices[k]=transparentIndex;
    encoder.writeFrame(indices,format.width,format.height,{palette:i===0?palette:undefined,delay:1000/format.fps,repeat:0,transparent:true,transparentIndex,dispose:2});
    onProgress({completed:i+1,total:count,percent:Math.round((i+1)/count*100),phase:'encoding'});if(i%4===0)await yieldTime();
   }
   encoder.finish();blob=new Blob([encoder.bytes()],{type:format.mime});
  }else{
   const HME=await loadMP4();check(signal);encoder=await HME.createH264MP4Encoder();check(signal);
   encoder.width=format.width;encoder.height=format.height;encoder.frameRate=format.fps;encoder.quantizationParameter=18;encoder.speed=4;encoder.groupOfPictures=48;encoder.initialize();
   for(let i=0;i<count;i++){check(signal);encoder.addFrameRgba(frame(i));onProgress({completed:i+1,total:count,percent:Math.round((i+1)/count*100),phase:'encoding'});if(i%4===0)await yieldTime();}
   encoder.finalize();blob=new Blob([encoder.FS.readFile(encoder.outputFilename)],{type:format.mime});
  }
  check(signal);if(blob.size>MAX_BYTES)throw new Error('The export exceeds the local memory limit.');
  onProgress({completed:count,total:count,percent:100,phase:'complete'});
  return {...format,frames:count,blob,filename:`forge-${state.model}-${state.art_tier}-${state.effects.join('-')||'none'}.${job.format}`};
 }finally{
  if(encoder&&job.format==='mp4')encoder.delete();
  for(const image of Object.values(images))if(image.close)image.close();
  canvas.width=canvas.height=1;
 }
}
if(workerContext){
 importScripts(RENDER_URL);
 scope.onmessage=async event=>{
  if(event.data?.type!=='encode')return;
  try {const result=await encode(event.data.job,progress=>scope.postMessage({type:'progress',progress}));scope.postMessage({type:'complete',result});}
  catch(error){scope.postMessage({type:'error',name:error.name,message:error.message});}
 };
}else{
 async function getCapabilities(){
  const formats={png:true,gif:true,mp4:typeof WebAssembly!=='undefined',webp:false,webm:false,avif:false};
  try{const c=document.createElement('canvas');c.width=c.height=2;formats.webp=(await canvasBlob(c,'image/webp',.8)).type==='image/webp';}catch(_error){}
  const mp4Audio=!!scope.ForgeVisualMP4Audio&&await scope.ForgeVisualMP4Audio.isSupported();
  return {formats,mp4Audio,descriptions:FORMATS,worker:typeof Worker!=='undefined'&&typeof OffscreenCanvas!=='undefined'};
 }
 async function exportAnimation(options){
  if(busy)throw new Error('An export is already running.');
  const {controller,format,onProgress=()=>{},signal}=options||{};
  if(!controller||!FORMATS[format])throw new Error('A renderer and supported format are required.');
  check(signal);busy=true;
  const job={format,state:controller.getState(),registry:controller.registry,assetUrl:controller.assetUrl};
  try{
   if(format==='mp4'&&options.audio){
    if(!scope.ForgeVisualMP4Audio)throw new Error('MP4 audio export is unavailable.');
    return await scope.ForgeVisualMP4Audio.encode(job,{...options.audio},onProgress,signal);
   }
   if(options.useWorker!==false&&typeof Worker!=='undefined'&&typeof OffscreenCanvas!=='undefined'){
    return await new Promise((resolve,reject)=>{
     const worker=new Worker(ownURL);let done=false;
     const finish=(error,result)=>{if(done)return;done=true;worker.terminate();if(signal)signal.removeEventListener('abort',abort);error?reject(error):resolve(result);};
     const abort=()=>finish(abortError());
     if(signal)signal.addEventListener('abort',abort,{once:true});
     worker.onmessage=event=>{const data=event.data;try{if(data.type==='progress')onProgress(data.progress);else if(data.type==='complete')finish(null,data.result);else if(data.type==='error'){const error=new Error(data.message);error.name=data.name;finish(error);}}catch(error){finish(error);}};
     worker.onerror=()=>finish(new Error('Local export worker failed.'));
     if(signal?.aborted){abort();return;}worker.postMessage({type:'encode',job});
    });
   }
   return await encode(job,onProgress,signal);
  }finally{busy=false;}
 }
 scope.ForgeVisualExport={exportAnimation,getCapabilities,FORMATS};
}
})(typeof self!=='undefined'?self:globalThis);
