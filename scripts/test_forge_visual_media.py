"""Real isolated browser/media verification; no application/database mutations."""
from pathlib import Path
import argparse, base64, functools, hashlib, json, subprocess, threading, time
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / '_artefatos-agentes/forja-visual-a/media-tests'
OUT.parent.mkdir(parents=True,exist_ok=True)
OUT.mkdir(exist_ok=True)
CSP = "default-src 'self'; script-src 'self' 'wasm-unsafe-eval'; worker-src 'self'; connect-src 'self'; img-src 'self' blob: data:; style-src 'self' 'unsafe-inline'"
class Handler(SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header('Content-Security-Policy', CSP)
        super().end_headers()
    def log_message(self, *args): pass
    def do_GET(self):
        if self.path == '/test':
            data = b'<canvas id="frame" width="640" height="640"></canvas><script src="/dndtools/static/js/forge-visual-render.js"></script><script src="/dndtools/static/js/forge-visual-export.js"></script>'
            self.send_response(200); self.send_header('Content-Type', 'text/html'); self.end_headers(); self.wfile.write(data)
        else: super().do_GET()

def save_data(name, data):
    (OUT/name).write_bytes(base64.b64decode(data.split(',', 1)[1]))

def main():
    global OUT
    parser=argparse.ArgumentParser();parser.add_argument('--fast',action='store_true');parser.add_argument('--ffprobe');parser.add_argument('--output',type=Path);args=parser.parse_args()
    if args.output:
      OUT=args.output.resolve();OUT.relative_to(ROOT);OUT.mkdir(parents=True,exist_ok=True)
    server = ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Handler, directory=str(ROOT)))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    errors, requests, checks, exports = [], [], [], []
    report = {'csp': CSP, 'mode':'fast' if args.fast else 'final', 'checks': checks, 'exports': exports, 'errors': errors,
              'source_hashes':{str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in [ROOT/'dndtools/static/js/forge-visual-render.js',ROOT/'dndtools/static/js/forge-visual-export.js',ROOT/'dndtools/static/images/forge-visual/registry.json',ROOT/'dndtools/static/vendor/forge-visual/h264-mp4-encoder-1.0.12-csp.js']}}
    try:
      with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(reduced_motion='reduce')
        page.on('pageerror', lambda e: errors.append(str(e)))
        page.on('console', lambda m: errors.append(m.text) if m.type=='error' and 'favicon' not in m.text else None)
        page.on('request', lambda r: requests.append({'method':r.method,'url':r.url}))
        page.goto(f'http://127.0.0.1:{server.server_port}/test')
        page.evaluate('async()=>{window.ctrl=await ForgeVisual.create({canvas:document.querySelector("canvas")});}')
        assert page.evaluate('ctrl.getState().paused')
        assert not any('/vendor/' in r['url'] for r in requests)
        checks += ['reduced-motion starts paused', 'encoders are lazy']
        report['capabilities'] = page.evaluate('ForgeVisualExport.getCapabilities()')
        families = page.evaluate('ForgeVisual.FAMILIES.filter(x=>x!=="none")')
        for model in ['longsword', 'shield']:
          for effect in families:
            data=page.evaluate('([model,effect])=>{ctrl.update({model,effects:[effect],intensity:35,art_tier:"base"});ctrl.render(.22);return ctrl.canvas.toDataURL();}', [model,effect])
            save_data(f'{model}-{effect}.png',data)
            im=Image.open(OUT/f'{model}-{effect}.png').convert('RGBA')
            alpha=im.getchannel('A'); hist=alpha.histogram()
            assert alpha.getpixel((0,0)) == 0 and hist[0]>10000 and sum(hist[1:255])>100
        checks.append('14 families on two pieces: transparent corners and partial alpha')
        result=page.evaluate('''()=>{
          ctrl.update({model:'longsword',effects:[],intensity:0});ctrl.render(.22);const a=ctrl.canvas.toDataURL();
          ctrl.update({effects:['fire'],intensity:0});ctrl.render(.22);const b=ctrl.canvas.toDataURL();
          ctrl.update({effects:['fire'],intensity:100});ctrl.render(.22);const c=ctrl.canvas.toDataURL();
          ctrl.update({model:'shield'});ctrl.render(.7);ctrl.update({model:'longsword'});ctrl.render(.22);
          return {zero:a===b,deterministic:c===ctrl.canvas.toDataURL()};}''')
        assert all(result.values()); checks.extend(result)
        for config in [{'model':'dagger'}, {'art_tier':'greater'}, {'effects':['fire','ice','lightning','acid']}, {'effects':['fire','fire']}, {'intensity':151}, {'intensity':-1}]:
          assert page.evaluate('(x)=>{try{ctrl.update(x);return false;}catch(e){return true;}}',config)
        checks.append('unknown artwork/tier, duplicate/too-many effects, intensity limits rejected')
        for label, config in [('baseline', {'model':'longsword','effects':['fire'],'art_tier':'base'}), ('composite', {'model':'longsword','effects':['fire','lightning','protection'],'art_tier':'enhanced'})]:
          page.evaluate('(x)=>ctrl.update({...x,intensity:70})',config)
          for fmt in (['png'] if args.fast else ['png','gif','webp','mp4']):
            started=time.monotonic()
            value=page.evaluate('''async format=>{const r=await ForgeVisualExport.exportAnimation({controller:ctrl,format});
            const data=await new Promise(resolve=>{const f=new FileReader();f.onload=()=>resolve(f.result);f.readAsDataURL(r.blob);});
            return {...r,blob:undefined,data};}''',fmt)
            filename=f'{label}.{fmt}';save_data(filename,value.pop('data'))
            exports.append({'file':filename,**value,'elapsed_seconds':round(time.monotonic()-started,3)})
            print('EXPORTED',filename,flush=True)
        assert page.evaluate('''async()=>{const a=new AbortController();const promise=ForgeVisualExport.exportAnimation({controller:ctrl,format:'webp',signal:a.signal,onProgress:p=>{if(p.completed>1)a.abort();}});try{await promise;return false;}catch(e){return e.name==='AbortError';}}''')
        checks.append('active worker export cancellation')
        # Main-thread fallback exercises separate library load path, with tiny static export.
        assert page.evaluate('async()=>{const r=await ForgeVisualExport.exportAnimation({controller:ctrl,format:"png",useWorker:false});return r.blob.type==="image/png";}')
        checks.append('export after abort and main-thread fallback')
        assert page.evaluate('''async()=>{try{await ForgeVisualExport.exportAnimation({controller:ctrl,format:'png',onProgress:()=>{throw Error('callback failure')}});return false;}catch(e){return e.message==='callback failure';}}''')
        assert page.evaluate('async()=>{const r=await ForgeVisualExport.exportAnimation({controller:ctrl,format:"png"});return r.blob.size>0;}')
        checks.append('progress callback failure releases worker and busy flag')
        if not args.fast:
          extra=page.evaluate('''async()=>{const r=await ForgeVisualExport.exportAnimation({controller:ctrl,format:'gif',useWorker:false});return await new Promise(resolve=>{const f=new FileReader();f.onload=()=>resolve(f.result);f.readAsDataURL(r.blob);});}''')
          save_data('fallback.gif',extra)
          assert Image.open(OUT/'fallback.gif').n_frames==80
          checks.append('GIF main-thread fallback actual80frames')
        assert page.evaluate('()=>{ctrl.destroy();try{ctrl.render();return false;}catch(e){return true;}}')
        checks.append('dispose prevents rendering')
        assert all(r['method']=='GET' and r['url'].startswith(f'http://127.0.0.1:{server.server_port}/') for r in requests)
        report['requests']=requests
        cards=''.join(f'<figure><img src="{model}-{effect}.png"><figcaption>{model} / {effect} / 35%</figcaption></figure>' for effect in families for model in ['longsword','shield'])
        (OUT/'contact-sheet.html').write_text('<style>body{margin:0;background:#ddd;display:grid;grid-template-columns:repeat(4,240px);font:12px sans-serif}figure{margin:2px;background:repeating-conic-gradient(#ddd 0% 25%,#fff 0% 50%) 0/16px 16px}img{width:240px;height:240px}figcaption{background:white;padding:5px}</style>'+cards,encoding='utf-8')
        page.goto(f'http://127.0.0.1:{server.server_port}/{OUT.relative_to(ROOT).as_posix()}/contact-sheet.html')
        page.screenshot(path=str(OUT/'contact-sheet.png'),full_page=True)
        browser.close()
      for row in exports:
        path=OUT/row['file']; row['sha256']=hashlib.sha256(path.read_bytes()).hexdigest();row['bytes']=path.stat().st_size
        if path.suffix in ('.png','.gif','.webp'):
          im=Image.open(path);row['decoded_frames']=getattr(im,'n_frames',1);row['decoded_size']=im.size
          durations=[];alphas=set()
          for i in range(row['decoded_frames']):
            im.seek(i);im.load();durations.append(im.info.get('duration',0));alphas.update(im.convert('RGBA').getchannel('A').getdata())
          row['decoded_duration_ms']=sum(durations);row['alpha_levels']=len(alphas);row['alpha_extrema']=[min(alphas),max(alphas)]
          assert im.size==(row['width'],row['height']) and row['decoded_frames']==row['frames']
          assert min(alphas)==0 and max(alphas)==255
          if path.suffix=='.gif': assert alphas=={0,255} and sum(durations)==4000
          if path.suffix=='.webp': assert len(alphas)>2 and sum(durations)==4000
        else:
          probe=Path(args.ffprobe) if args.ffprobe else ROOT/'_artefatos-agentes/forja-visual-a/test-tools/ffprobe.exe'
          result=subprocess.run([str(probe),'-v','error','-count_frames','-show_streams','-show_format','-of','json',str(path)],capture_output=True,text=True,check=True)
          meta=json.loads(result.stdout);row['ffprobe']=meta
          assert len(meta['streams'])==1
          s=meta['streams'][0]
          assert s['codec_name']=='h264' and s['width']==640 and s['height']==640 and s['nb_read_frames']=='96'
          assert s['avg_frame_rate']=='24/1' and float(meta['format']['duration'])==4
      assert not errors, errors
      report['accepted']=True
    finally:
      (OUT/('report-fast.json' if args.fast else 'report.json')).write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
      server.shutdown()

if __name__=='__main__': main()
