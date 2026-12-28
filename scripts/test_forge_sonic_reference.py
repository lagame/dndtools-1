"""Verify that the supplied sonic reference keeps its waveform and stereo."""
import argparse
import functools
import hashlib
import json
from pathlib import Path
import threading
from http.server import ThreadingHTTPServer

from playwright.sync_api import sync_playwright, expect
from test_forge_liquids import Handler, ROOT

OUT = ROOT / '_artefatos-agentes/forge-sonic-reference'


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--reference', type=Path, required=True)
    parser.add_argument('--tech-reference', type=Path, required=True)
    args = parser.parse_args()
    source = args.reference.read_bytes()
    asset = ROOT / 'dndtools/static/audio/forge/sonic-reference-v2.mp3'
    assert asset.read_bytes() == source, 'Reference was modified'
    tech_source = args.tech_reference.read_bytes()
    assert (ROOT / 'dndtools/static/audio/forge/sonic-tech-v1.mp3').read_bytes() == tech_source
    OUT.mkdir(parents=True, exist_ok=True)
    server = ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Handler, directory=str(ROOT)))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch()
            page = browser.new_page()
            page.goto(f'http://127.0.0.1:{server.server_port}/preview')
            page.add_script_tag(url='/dndtools/static/js/forge-visual-audio.js')
            report = page.evaluate('''async()=>{
              const rate=48000,decoder=new OfflineAudioContext(2,rate,rate);
              const recordings=await ForgeVisualAudio.loadRecordings(decoder),results=[];
              for(const [variant,key,seconds,trim] of [['riser','sonic',6.024,1.2],['tech','sonic_tech',3.504,.478]]){
              const original=recordings.get(key);
              if(original.numberOfChannels!==2||Math.abs(original.duration-seconds)>.05)throw Error('Reference format');
              async function render(level,volume=1,phase=.38,effects=['sonic']){
                const ctx=new OfflineAudioContext(2,rate*13,rate),mixer=ForgeVisualAudio.createMixer(ctx,ctx.destination,recordings);
                const levels=Object.fromEntries(effects.map(id=>[id,level]));
                mixer.update({effects,effect_intensities:levels,intensity:100},phase,volume,true,variant);
                const buffer=await ctx.startRendering();mixer.destroy();return buffer;
              }
              function rms(b){let sum=0;for(let c=0;c<b.numberOfChannels;c++)for(const x of b.getChannelData(c))sum+=x*x;return Math.sqrt(sum/(b.length*b.numberOfChannels));}
              const low=await render(35),normal=await render(100),high=await render(150),zero=await render(0),quiet=await render(150,.25);
              const levels=[low,normal,high].map(rms);if(!(levels[0]>0&&levels[0]<levels[1]&&levels[1]<levels[2])||rms(zero)!==0)throw Error('Intensity');
              if(Math.abs(rms(quiet)/rms(high)-.25)>.00001)throw Error('Master volume');
              let maxError=0,peak=0,stereoDifference=0;
              const gain=.24*trim;
              for(let channel=0;channel<2;channel++){
                const expected=original.getChannelData(channel),actual=high.getChannelData(channel);
                // Ignore the initial 350 ms gain ramp. Check TWO entire cycles,
                // including the join: only a constant scalar may differ.
                for(let i=Math.round(rate*.35);i<actual.length;i++){
                  maxError=Math.max(maxError,Math.abs(actual[i]-expected[i%expected.length]*gain));
                  peak=Math.max(peak,Math.abs(actual[i]));
                }
              }
              for(let i=0;i<high.length;i++)stereoDifference+=Math.abs(high.getChannelData(0)[i]-high.getChannelData(1)[i]);
              if(maxError>.00002||stereoDifference<1)throw Error('Filtered, shifted, mono or discontinuous: '+maxError);
              const otherPhase=await render(150,1,.91);
              if(!otherPhase.getChannelData(0).every((x,i)=>x===high.getChannelData(0)[i]))throw Error('Crescendo starts halfway');
              const mixed=await render(150,1,.38,['sonic','fire','lightning']);
              let mixedPeak=0;for(let c=0;c<2;c++)for(const x of mixed.getChannelData(c))mixedPeak=Math.max(mixedPeak,Math.abs(x));
              if(mixedPeak>=.9)throw Error('Mix clips');
              results.push({variant,seconds:original.duration,channels:original.numberOfChannels,rms_35_100_150:levels,
                max_waveform_error:maxError,peak,mixed_peak:mixedPeak,stereo_preserved:true,two_cycles_preserved:true,
                visual_phase_does_not_skip_intro:true,zero_silent:true,master_linear:true});
              }return {variants:results};
            }''')
            page.close()
            cases = []
            for width in (390, 1440):
                context = browser.new_context(viewport={'width': width, 'height': 900}, reduced_motion='reduce')
                context.add_init_script('''window.audioContexts=[];const Native=AudioContext;
                  window.AudioContext=class extends Native {constructor(...args){super(...args);this.sources=[];audioContexts.push(this);}
                    createBufferSource(){const source=super.createBufferSource();this.sources.push(source);return source;}};''')
                page = context.new_page(); requests = []; errors = []
                page.on('request', lambda r: requests.append(r.url) if '/audio/forge/' in r.url else None)
                page.on('pageerror', lambda e: errors.append(str(e)))
                url = 'http://127.0.0.1:8765/pt-br/tools/forge/?equipment=longsword&mode=advanced&visual_effects=sonic'
                page.goto(url, wait_until='networkidle')
                expect(page.locator('#forge-visual-loading')).to_be_hidden()
                dismiss = page.get_by_role('button', name='Entendi', exact=True)
                if dismiss.count() and dismiss.is_visible(): dismiss.click()
                assert not requests and page.evaluate('audioContexts.length') == 0
                page.locator('#forge-sound-toggle').click()
                expect(page.locator('#forge-sound-toggle')).to_have_attribute('aria-pressed', 'true')
                assert any('sonic-reference-v2.mp3' in u for u in requests)
                assert not any('sonic-v1.wav' in u for u in requests)
                assert any('sonic-tech-v1.mp3' in u for u in requests)
                page.locator('#forge-visual-pause').click()
                page.wait_for_function("audioContexts[0].state==='running'")
                for level in (35, 100, 150, 0):
                    page.locator('#forge-intensity-sonic').fill(str(level))
                    page.wait_for_function('(s)=>audioContexts[0].state===s', arg='suspended' if level == 0 else 'running')
                choice=page.locator('#forge-sonic-sound')
                choice.select_option('tech')
                expect(choice).to_have_value('tech')
                page.wait_for_function("audioContexts[0].sources.some(s=>Math.abs(s.buffer.duration-3.504)<.05)")
                page.locator('#forge-visual-effects input[value=fire]').check()
                expect(page.locator('#forge-sonic-sound')).to_have_value('tech')
                fire_count=page.evaluate("audioContexts[0].sources.filter(s=>Math.abs(s.buffer.duration-7.65)<.01).length")
                page.locator('#forge-sonic-sound').select_option('riser')
                assert page.evaluate("audioContexts[0].sources.filter(s=>Math.abs(s.buffer.duration-7.65)<.01).length") == fire_count
                page.locator('#forge-visual-effects input[value=fire]').uncheck()
                for theme in ('standard','dark','oled','simple'):
                    page.locator('#theme-select').select_option(theme)
                    assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
                page.locator('#theme-select').select_option('standard')
                page.locator('.forge-effect-control[data-effect=sonic]').screenshot(path=str(OUT/f'choices-{width}.png'))
                page.locator('#forge-intensity-sonic').fill('100')
                page.wait_for_function("audioContexts[0].state==='running'")
                page.locator('#forge-visual-pause').click()
                page.wait_for_function("audioContexts[0].state==='suspended'")
                assert not errors, errors
                cases.append({'width':width,'new_asset_loaded':True,'no_autoplay':True,'intensity_zero_pause':True})
                context.close()
            browser.close()
        report.update(source_sha256=hashlib.sha256(source).hexdigest(), tech_source_sha256=hashlib.sha256(tech_source).hexdigest(), byte_identical=True, browser_cases=cases)
        (OUT / 'report.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
        print(json.dumps(report))
    finally:
        server.shutdown(); server.server_close()


if __name__ == '__main__':
    main()
