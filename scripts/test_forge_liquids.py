"""Render selected effects and inspect their actual exported four-second loops."""
import argparse
import base64
import functools
import hashlib
import json
from pathlib import Path
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / '_artefatos-agentes/forge-liquids'


class Handler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        if self.path == '/preview':
            html = '''<!doctype html><meta charset="utf-8"><style>
            body{font:16px system-ui;background:#f4f3f6;color:#283028;margin:24px}
            main{display:grid;grid-template-columns:repeat(3,340px);gap:12px}
            figure{margin:0;background:#e8e8e9;border-radius:12px;padding:12px}
            canvas{width:316px;height:316px}figcaption{font-weight:600;padding:8px}
            </style><h1>Forja — quadros do renderizador real</h1><main></main>
            <script src="/dndtools/static/js/forge-visual-render.js"></script>
            <script src="/dndtools/static/js/forge-visual-export.js"></script>'''
            body = html.encode()
            self.send_response(200)
            self.send_header('Content-Type', 'text/html; charset=utf-8')
            self.end_headers()
            self.wfile.write(body)
        else:
            super().do_GET()


def main():
    global OUT
    parser = argparse.ArgumentParser()
    parser.add_argument('--effects', nargs='+', choices=('acid', 'poison', 'negative', 'protection', 'light', 'sonic', 'fire', 'ice', 'lightning', 'abjuration', 'concealment', 'force', 'positive', 'healing'), default=['acid', 'poison'])
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    if args.output:
        OUT = args.output.resolve()
        OUT.relative_to(ROOT)
    OUT.mkdir(parents=True, exist_ok=True)
    server = ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Handler, directory=str(ROOT)))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    report = {'renderer_sha256': hashlib.sha256((ROOT / 'dndtools/static/js/forge-visual-render.js').read_bytes()).hexdigest(), 'effects': {}}
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch()
            page = browser.new_page(viewport={'width': 1110, 'height': 900}, reduced_motion='reduce')
            errors = []
            page.on('pageerror', lambda e: errors.append(str(e)))
            page.goto(f'http://127.0.0.1:{server.server_port}/preview')
            page.evaluate('''async effects=>{
              window.ctrl=await ForgeVisual.create({initialState:{effects:[],paused:true}});
              window.proof=[];
              for(const effect of effects)for(const dark of [false,true])for(const phase of [.12,.38,.72]){
                const figure=document.createElement('figure'),canvas=document.createElement('canvas'),caption=document.createElement('figcaption');
                if(dark){figure.style.background='#15121b';figure.style.color='#ece4fa';}
                canvas.width=canvas.height=640;caption.textContent=({acid:'Ácido',poison:'Veneno',negative:'Energia negativa',protection:'Proteção',light:'Luz e iluminação',sonic:'Sônico',fire:'Fogo',ice:'Frio',lightning:'Eletricidade',abjuration:'Abjuração',concealment:'Ocultação',force:'Força',positive:'Energia positiva',healing:'Cura'}[effect])+' · '+Math.round(phase*4*100)/100+' s';
                figure.append(canvas,caption);document.querySelector('main').append(figure);
                ctrl.update({effects:[effect],intensity:100});ctrl.render(phase);
                canvas.getContext('2d').drawImage(ctrl.canvas,0,0);proof.push({effect,phase,data:canvas.toDataURL()});
              }
            }''', args.effects)
            for frame in page.evaluate('proof'):
                (OUT / f"{frame['effect']}-{frame['phase']}.png").write_bytes(base64.b64decode(frame['data'].split(',', 1)[1]))
            page.screenshot(path=str(OUT / 'comparison.png'), full_page=True)
            checks = page.evaluate('''effects=>{
              const results={};
              for(const effect of effects){
                ctrl.update({effects:[],intensity:0});ctrl.render(.2);const base=ctrl.canvas.toDataURL();
                ctrl.update({effects:[effect],intensity:0});ctrl.render(.2);const zero=base===ctrl.canvas.toDataURL();
                ctrl.update({intensity:100});ctrl.render(0);const start=ctrl.canvas.toDataURL();ctrl.render(1);
                const seamless=start===ctrl.canvas.toDataURL();ctrl.render(.38);const before=ctrl.canvas.toDataURL();
                ctrl.update({model:'shield'});ctrl.render(.8);ctrl.update({model:'longsword'});ctrl.render(.38);
                const deterministic=before===ctrl.canvas.toDataURL();
                const clock=performance.now();for(let n=0;n<120;n++)ctrl.render(n/120);
                results[effect]={zero,seamless,deterministic,mean_ms:(performance.now()-clock)/120};
              }return results;
            }''', args.effects)
            for effect, check in checks.items():
                assert check['zero'] and check['seamless'] and check['deterministic'], check
                page.evaluate('(effect)=>ctrl.update({model:"longsword",effects:[effect],intensity:100})', effect)
                exported = page.evaluate('''async()=>{
                  const result=await ForgeVisualExport.exportAnimation({controller:ctrl,format:'webp'});
                  return await new Promise(resolve=>{const reader=new FileReader();reader.onload=()=>resolve(reader.result);reader.readAsDataURL(result.blob);});
                }''')
                path = OUT / (effect + '.webp')
                path.write_bytes(base64.b64decode(exported.split(',', 1)[1]))
                with Image.open(path) as im:
                    assert im.n_frames == 80 and im.size == (640, 640)
                    hashes = set()
                    for frame in range(im.n_frames):
                        im.seek(frame)
                        rgba = im.convert('RGBA')
                        assert rgba.getpixel((0, 0))[3] == 0
                        hashes.add(hashlib.sha256(rgba.tobytes()).hexdigest())
                    assert len(hashes) >= 75, 'Loop must actually animate'
                report['effects'][effect] = {**check, 'frames': 80, 'distinct_frames': len(hashes), 'bytes': path.stat().st_size}
                gif = page.evaluate('''async()=>{
                  const result=await ForgeVisualExport.exportAnimation({controller:ctrl,format:'gif'});
                  return await new Promise(resolve=>{const reader=new FileReader();reader.onload=()=>resolve(reader.result);reader.readAsDataURL(result.blob);});
                }''')
                gif_path = OUT / (effect + '.gif')
                gif_path.write_bytes(base64.b64decode(gif.split(',', 1)[1]))
                with Image.open(gif_path) as im:
                    assert im.n_frames == 80 and im.size == (400, 400)
                    duration = 0
                    for frame in range(im.n_frames):
                        im.seek(frame)
                        duration += im.info.get('duration', 0)
                    assert duration == 4000
                report['effects'][effect]['gif'] = {'frames': 80, 'duration_ms': duration, 'bytes': gif_path.stat().st_size}
            assert not errors, errors
            browser.close()
    finally:
        server.shutdown()
        server.server_close()
    (OUT / 'report.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    print(json.dumps(report))


if __name__ == '__main__':
    main()
