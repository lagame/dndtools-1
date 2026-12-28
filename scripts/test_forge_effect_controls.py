"""Real renderer: structural intensity, independent layers and export parity."""
import functools
import argparse
import hashlib
import json
import threading
from http.server import ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright
from test_forge_liquids import Handler, ROOT

OUT = ROOT / '_artefatos-agentes/forge-negative/controls'


def main():
    global OUT
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path)
    parser.add_argument('--effects', nargs='+', choices=('acid', 'poison', 'negative', 'protection', 'light', 'sonic', 'fire', 'ice', 'lightning', 'abjuration', 'concealment', 'force', 'positive', 'healing'), default=['negative', 'acid', 'poison'])
    args = parser.parse_args()
    if args.output:
        OUT = args.output.resolve()
        OUT.relative_to(ROOT)
    OUT.mkdir(parents=True, exist_ok=True)
    server = ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Handler, directory=str(ROOT)))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch()
            page = browser.new_page(viewport={'width': 1110, 'height': 900}, reduced_motion='reduce')
            errors = []
            page.on('pageerror', lambda error: errors.append(str(error)))
            page.goto(f'http://127.0.0.1:{server.server_port}/preview')
            report = page.evaluate('''async effects=>{
              const F=ForgeVisual,ctrl=await F.create({initialState:{effects:[],paused:true}});
              const images=await F.loadRegistryAssets(ctrl.assetUrl,ctrl.registry);
              const engine=F.createEngine(images,F.makeCanvas,ctrl.registry),rows=[];
              const pixels=c=>new Uint8ClampedArray(c.getContext('2d').getImageData(0,0,640,640).data);
              const same=(a,b)=>a.length===b.length&&a.every((v,i)=>v===b[i]);
              for(const model of ['longsword','shield'])for(const effect of Object.keys(ctrl.registry.effects).filter(id=>id!=='none')){
                const low=pixels(engine.render(model,effect,.38,35,true));
                const high=pixels(engine.render(model,effect,.38,150,true));
                let aa=0,bb=0,ab=0;
                for(let i=3;i<low.length;i+=4){aa+=low[i]**2;bb+=high[i]**2;ab+=low[i]*high[i];}
                // A mere uniform opacity multiplier has zero residual after
                // fitting the best multiplier. Geometry/density must change.
                const residual=1-ab*ab/(aa*bb);
                if(!(residual>.01))throw Error(model+'/'+effect+' opacity-only: '+residual);
                rows.push({model,effect,non_opacity_residual:residual});
              }
              const primary=effects.find(id=>!['acid','poison'].includes(id))||'negative';
              const levels={[primary]:150,acid:0,poison:35};
              ctrl.update({model:'longsword',effects:[primary,'acid','poison'],effect_intensities:levels});ctrl.render(.22);
              const before=pixels(ctrl.canvas),snapshot=ctrl.getState();snapshot.effect_intensities[primary]=0;
              if(ctrl.getState().effect_intensities[primary]!==150)throw Error('Mutable public state');
              ctrl.update({effects:[primary,'poison']});ctrl.render(.22);
              if(!same(before,pixels(ctrl.canvas)))throw Error('Zero layer altered the other effects');
              for(const useWorker of [true,false]){
                const exported=await ForgeVisualExport.exportAnimation({controller:ctrl,format:'png',useWorker});
                const image=await createImageBitmap(exported.blob),canvas=F.makeCanvas(640,640);
                canvas.getContext('2d').drawImage(image,0,0);image.close();
                if(!same(before,pixels(canvas)))throw Error('Export lost individual levels: worker='+useWorker);
              }
              for(const effect of effects)for(const model of ['longsword','shield'])for(const level of [35,100,150]){
                const figure=document.createElement('figure'),canvas=F.makeCanvas(640,640),caption=document.createElement('figcaption');
                ctrl.update({model,effects:[effect],effect_intensities:{[effect]:level}});ctrl.render(.38);
                canvas.getContext('2d').drawImage(ctrl.canvas,0,0);
                caption.textContent=({negative:'Energia negativa',acid:'Ácido',poison:'Veneno',protection:'Proteção',light:'Luz e iluminação',sonic:'Sônico',fire:'Fogo',ice:'Frio',lightning:'Eletricidade',abjuration:'Abjuração',concealment:'Ocultação',force:'Força',positive:'Energia positiva',healing:'Cura'}[effect])+' · '+(model==='shield'?'escudo · ':'')+level+'%';
                figure.append(canvas,caption);document.querySelector('main').append(figure);
              }
              for(const bad of [{negative:151},{negative:-1},{negative:true},{negative:'80'},{fire:80},[],null]){
                try{ctrl.update({effects:['negative'],effect_intensities:bad});throw Error('Accepted invalid levels');}
                catch(e){if(e.message==='Accepted invalid levels')throw e;}
              }
              ctrl.destroy();for(const image of Object.values(images))image.close();
              return {structural_intensity:rows,zero_layer_independence:true,snapshot_isolated:true,png_worker_and_fallback_match:true};
            }''', args.effects)
            page.screenshot(path=str(OUT / 'intensity-comparison.png'), full_page=True)
            assert not errors, errors
            browser.close()
        report['source_hashes'] = {name: hashlib.sha256((ROOT / 'dndtools/static/js' / name).read_bytes()).hexdigest()
                                   for name in ('forge-visual-render.js', 'forge-visual-export.js')}
        (OUT / 'report.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
        print(json.dumps(report))
    finally:
        server.shutdown()
        server.server_close()


if __name__ == '__main__':
    main()
