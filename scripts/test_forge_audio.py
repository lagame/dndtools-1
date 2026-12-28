"""Offline signal checks and local browser sound/slider lifecycle regression."""
import base64
import functools
import hashlib
import json
from pathlib import Path
import threading
import wave
from http.server import ThreadingHTTPServer

from playwright.sync_api import sync_playwright, expect
from test_forge_liquids import Handler, ROOT

OUT = ROOT / '_artefatos-agentes/forge-refinement/audio'


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    server = ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Handler, directory=str(ROOT)))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch()
            page = browser.new_page()
            page.goto(f'http://127.0.0.1:{server.server_port}/preview')
            page.add_script_tag(url='/dndtools/static/js/forge-visual-audio.js')
            result = page.evaluate('''async () => {
              const decoding=new OfflineAudioContext(1,16000,16000);
              const recordings=await ForgeVisualAudio.loadRecordings(decoding);
              async function render(effects, levels, volume=1, audible=true) {
                const ctx=new OfflineAudioContext(1,16000*4,16000);
                const mix=ForgeVisualAudio.createMixer(ctx,ctx.destination,recordings);
                mix.update({effects,effect_intensities:levels,intensity:100},.38,volume,audible);
                const buffer=await ctx.startRendering(),samples=buffer.getChannelData(0);
                let square=0,peak=0;for(const n of samples){if(!Number.isFinite(n))throw Error('Nonfinite audio');square+=n*n;peak=Math.max(peak,Math.abs(n));}
                mix.destroy();return {rms:Math.sqrt(square/samples.length),peak,samples};
              }
              const rows=[],signatures=new Set(),proof={};
              for(const effect of ForgeVisualAudio.families){
                const levels=[];
                for(const level of [0,35,100,150]){
                  const a=await render([effect],{[effect]:level});
                  levels.push({level,rms:a.rms,peak:a.peak});
                  if(level===100){
                    signatures.add(Array.from(a.samples.slice(12000,12040)).join(','));
                    const pcm=new Int16Array(a.samples.length);a.samples.forEach((v,i)=>pcm[i]=Math.round(v*32767));
                    let binary='';for(const byte of new Uint8Array(pcm.buffer))binary+=String.fromCharCode(byte);
                    proof[effect]=btoa(binary);
                  }
                }
                if(levels[0].rms!==0 || !(levels[1].rms>0 && levels[1].rms<levels[2].rms && levels[2].rms<levels[3].rms))throw Error('Intensity: '+effect);
                rows.push({effect,levels});
              }
              if(signatures.size!==14)throw Error('Repeated textures');
              const effects=['fire','lightning','negative'],levels=Object.fromEntries(effects.map(id=>[id,150]));
              const mix=await render(effects,levels),quiet=await render(effects,levels,.25),muted=await render(effects,levels,1,false);
              if(mix.peak>=.9||muted.rms!==0||Math.abs(quiet.rms/mix.rms-.25)>.001)throw Error('Mix headroom/master/mute');
              const single=await render(['fire'],{fire:100}),zeroLayer=await render(['fire','poison'],{fire:100,poison:0});
              if(!single.samples.every((v,i)=>v===zeroLayer.samples[i]))throw Error('Zero layer changes sound');
              return {rows,distinct_textures:signatures.size,mix_peak:mix.peak,master_ratio:quiet.rms/mix.rms,zero_independent:true,proof};
            }''')
            for effect, pcm in result.pop('proof').items():
                with wave.open(str(OUT / (effect + '.wav')), 'wb') as audio:
                    audio.setnchannels(1); audio.setsampwidth(2); audio.setframerate(16000)
                    audio.writeframes(base64.b64decode(pcm))
            page.close()
            cases = []
            for language in ('pt-br', 'en'):
                for width in (360, 1440):
                    context = browser.new_context(viewport={'width': width, 'height': 1000}, reduced_motion='reduce')
                    context.add_init_script('''window.audioContexts=[];
                      const Native=window.AudioContext;
                      window.AudioContext=class extends Native{constructor(...args){super(...args);audioContexts.push(this);}};
                    ''')
                    page = context.new_page(); errors = []
                    audio_requests = []
                    page.on('request', lambda r: audio_requests.append(r.url) if '/audio/forge/' in r.url else None)
                    page.on('pageerror', lambda e: errors.append(str(e)))
                    prefix = '/pt-br' if language == 'pt-br' else ''
                    url = 'http://127.0.0.1:8765' + prefix + '/tools/forge/?equipment=longsword&mode=advanced&visual_effects=fire'
                    page.goto(url, wait_until='networkidle')
                    expect(page.locator('#forge-visual-loading')).to_be_hidden()
                    dismiss = page.get_by_role('button', name='Entendi' if prefix else 'Got it', exact=True)
                    if dismiss.count() and dismiss.is_visible(): dismiss.click()
                    assert page.evaluate('audioContexts.length') == 0
                    assert not audio_requests
                    toggle = page.locator('#forge-sound-toggle')
                    expect(toggle).to_have_text('Ativar som' if prefix else 'Enable sound')
                    await_state = lambda value: page.wait_for_function('(s)=>audioContexts[0]?.state===s', arg=value)
                    toggle.click(); expect(toggle).to_have_attribute('aria-pressed', 'true')
                    assert len(audio_requests) == 4 and all(u.startswith('http://127.0.0.1:8765/') for u in audio_requests)
                    await_state('suspended')  # Reduced motion also pauses sound.
                    page.locator('#forge-visual-pause').click(); await_state('running')
                    slider = page.locator('#forge-intensity-fire')
                    slider.fill('0'); await_state('suspended')
                    slider.fill('150'); await_state('running')
                    volume = page.locator('#forge-sound-volume')
                    volume.fill('0'); await_state('suspended')
                    volume.fill('60'); await_state('running')
                    page.locator('#forge-visual-pause').click(); await_state('suspended')
                    page.locator('#forge-visual-pause').click(); await_state('running')
                    # Exercise the real controller's visibility handler deterministically.
                    page.evaluate("Object.defineProperty(document,'hidden',{configurable:true,get:()=>true});document.dispatchEvent(new Event('visibilitychange'))")
                    await_state('suspended')
                    page.evaluate("delete document.hidden;document.dispatchEvent(new Event('visibilitychange'))")
                    await_state('running')
                    toggle.click(); await_state('suspended')
                    for theme in ('standard', 'dark', 'oled', 'simple'):
                        page.locator('#theme-select').select_option(theme)
                        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
                        for level, key in ((0, 'Home'), (150, 'End')):
                            slider.focus(); slider.press(key)
                            expect(slider).to_have_value(str(level))
                            geometry = slider.evaluate('e=>({padding:getComputedStyle(e).padding,border:getComputedStyle(e).borderWidth,height:e.getBoundingClientRect().height,fill:e.style.getPropertyValue("--forge-level")})')
                            assert geometry['padding'] == '0px' and geometry['border'] == '0px' and geometry['height'] >= 44, geometry
                            assert geometry['fill'] == ('0%' if level == 0 else '100%')
                            if language == 'pt-br' and theme == 'standard':
                                page.locator('.forge-effect-control').screenshot(path=str(OUT / f'slider-{width}-{level}.png'))
                    toggle.click(); await_state('running')
                    page.locator('#forge-visual-effects input[value=fire]').uncheck(); await_state('suspended')
                    page.locator('#forge-visual-effects input[value=healing]').check(); await_state('running')
                    # Missing artwork also pauses audio without resetting effect levels.
                    page.locator('#forge-form select[name=equipment]').select_option('dagger'); await_state('suspended')
                    page.locator('#forge-visual-model').select_option('longsword'); await_state('running')
                    if language == 'pt-br':
                        expect(page.locator('#forge-effect-controls')).not_to_contain_text('Changes')
                    assert page.locator('#forge-effect-controls').evaluate('e=>e.nextElementSibling.id') == 'forge-visual-controls'
                    page.locator('#forge-visual-controls').evaluate('e=>e.open=false')
                    page.locator('#forge-visual-panel').screenshot(path=str(OUT / f'preview-{language}-{width}.png'))
                    page.evaluate("window.dispatchEvent(new PageTransitionEvent('pagehide'))"); await_state('closed')
                    page.goto(url, wait_until='networkidle'); expect(page.locator('#forge-visual-loading')).to_be_hidden()
                    assert page.evaluate('audioContexts.length') == 0
                    page.locator('[data-forge-mode=guided]').click()
                    step = page.locator('#forge-guide-position')
                    expect(step).to_have_text('1 de 3' if prefix else '1 of 3')
                    expect(step).to_have_attribute('aria-label', 'Etapa 1 de 3' if prefix else 'Step 1 of 3')
                    assert step.evaluate('e=>parseFloat(getComputedStyle(e).fontSize)') <= 12
                    controls = page.locator('.forge-guide-controls')
                    boxes = controls.locator(':scope > button, :scope > span').evaluate_all('nodes=>nodes.map(e=>({y:e.getBoundingClientRect().y,h:e.getBoundingClientRect().height}))')
                    assert abs(boxes[0]['y']-boxes[2]['y']) < 2 and boxes[0]['h'] >= 44 and boxes[2]['h'] >= 44, boxes
                    page.locator('#theme-select').select_option('standard')
                    controls.screenshot(path=str(OUT / f'steps-{language}-{width}.png'))
                    page.locator('#forge-guide-next').click()
                    expect(step).to_have_text('2 de 3' if prefix else '2 of 3')
                    page.locator('#forge-guide-back').click()
                    expect(step).to_have_text('1 de 3' if prefix else '1 of 3')
                    assert not errors, errors
                    cases.append({'language':language,'width':width,'themes':4,'activation_pause_mute_zero_hidden_disposal_reload':True,'slider_endpoints':True})
                    context.close()
            browser.close()
        result['browser_cases'] = cases
        result['hashes'] = {name: hashlib.sha256((ROOT / 'dndtools/static/js' / name).read_bytes()).hexdigest()
                            for name in ('forge-visual-audio.js','forge-visual-ui.js','forge-visual-render.js')}
        (OUT / 'report.json').write_text(json.dumps(result, indent=2), encoding='utf-8')
        print(json.dumps({'families':len(result['rows']),'mix_peak':result['mix_peak'],'cases':cases}))
    finally:
        server.shutdown(); server.server_close()


if __name__ == '__main__':
    main()
