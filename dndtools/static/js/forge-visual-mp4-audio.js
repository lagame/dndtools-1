/* Deterministic local H.264 + AAC export. Nothing is recorded from a microphone
 * or uploaded; the same renderer and sound mixer supply both tracks. */
(() => {
  'use strict';
  const base = document.currentScript.src;
  const libraryURL = new URL('../vendor/forge-visual/mediabunny-1.66.8.mjs', base).href;
  const workerURL = new URL('../vendor/forge-visual/mediabunny-1.66.8.worker.js', base).href;
  let capability;
  function isSupported() {
    if (!capability) capability = (async () => {
      if (!window.VideoEncoder || !window.AudioEncoder || !window.OfflineAudioContext) return false;
      try {
        const [video, audio] = await Promise.all([
          VideoEncoder.isConfigSupported({codec:'avc1.42001f',width:640,height:640,framerate:24,bitrate:4000000}),
          AudioEncoder.isConfigSupported({codec:'mp4a.40.2',sampleRate:48000,numberOfChannels:2,bitrate:160000})
        ]);
        return video.supported && audio.supported;
      } catch (_) { return false; }
    })();
    return capability;
  }
  async function encode(job, settings, onProgress, signal) {
    const check = () => { if (signal?.aborted) throw new DOMException('Export cancelled.', 'AbortError'); };
    check();
    if (!await isSupported()) throw new Error('MP4 audio encoding is unavailable.');
    globalThis[Symbol.for('mediabunny:workerUrl')] = workerURL;
    const M = await import(libraryURL); check();
    const F = window.ForgeVisual, state = F.normalizeState(job.state, job.registry);
    let images = {}, output;
    const canvas = F.makeCanvas(640,640), context = canvas.getContext('2d');
    const duration = 4, fps = 24, count = duration * fps;
    const progress = (percent, phase) => onProgress({percent,phase,completed:Math.round(percent*count/100),total:count});
    try {
      progress(0,'loading');
      images = await F.loadRegistryAssets(job.assetUrl, job.registry); check();
      const track = await window.ForgeVisualAudio.renderTrack({state, duration, volume:settings.volume, sonicVariant:settings.sonicVariant, signal}); check();
      progress(15,'audio');
      const engine = F.createEngine(images,F.makeCanvas,job.registry);
      output = new M.Output({format:new M.Mp4OutputFormat(),target:new M.BufferTarget()});
      const video = new M.CanvasSource(canvas,{codec:'avc',fullCodecString:'avc1.42001f',quality:new M.Quality({bitrate:4000000}),latencyMode:'quality'});
      const audio = new M.AudioBufferSource({codec:'aac',quality:new M.Quality({bitrate:160000})});
      output.addVideoTrack(video,{frameRate:fps});output.addAudioTrack(audio);
      await output.start();check();
      await audio.add(track);audio.close();check();
      for (let i=0;i<count;i++) {
        check();context.fillStyle='#18222c';context.fillRect(0,0,640,640);
        context.drawImage(engine.renderStack(state.model,state.effects,i/count,state.intensity,state.art_tier,state.effect_intensities),0,0);
        await video.add(i/fps,1/fps);
        progress(15+Math.round((i+1)/count*80),'encoding');
        if(i%4===0)await new Promise(resolve=>setTimeout(resolve,0));
      }
      video.close();check();await output.finalize();check();
      const blob = new Blob([output.target.buffer],{type:'video/mp4'});
      if(blob.size>64*1024*1024)throw new Error('The export exceeds the local memory limit.');
      progress(100,'complete');
      return {blob,mime:'video/mp4',width:640,height:640,fps,duration,frames:count,alpha:'none',audio:true,
        filename:`forge-${state.model}-${state.art_tier}-${state.effects.join('-')||'none'}-sound.mp4`};
    } catch(error) { if(output)await output.cancel().catch(()=>{});throw error; }
    finally { for(const image of Object.values(images))image.close?.();canvas.width=canvas.height=1; }
  }
  window.ForgeVisualMP4Audio = {isSupported,encode};
})();
