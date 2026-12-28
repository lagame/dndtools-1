"""Download real MP4s, inspect AAC/H.264 tracks and decode their audio."""
import base64
import json
from pathlib import Path
import subprocess

import imageio_ffmpeg
import numpy as np
from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / '_artefatos-agentes/forge-mp4-audio'
PROBE = ROOT / '_artefatos-agentes/forja-visual-a/test-tools/ffprobe.exe'


def inspect(path, sound):
    meta = json.loads(subprocess.run([str(PROBE), '-v', 'error', '-show_streams', '-show_format', '-of', 'json', str(path)],
                                    capture_output=True, text=True, check=True).stdout)
    video = next(s for s in meta['streams'] if s['codec_type'] == 'video')
    assert video['codec_name'] == 'h264' and (video['width'], video['height']) == (640, 640)
    assert video['nb_frames'] == '96' and abs(float(video['duration']) - 4) < .001
    tracks = [s for s in meta['streams'] if s['codec_type'] == 'audio']
    row = {'file': path.name, 'video_frames': 96, 'duration': meta['format']['duration'], 'audio_tracks': len(tracks)}
    if sound:
        assert len(tracks) == 1 and tracks[0]['codec_name'] == 'aac' and tracks[0]['channels'] == 2
        assert abs(float(tracks[0]['duration']) - 4) < .05
        data = subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), '-v', 'error', '-i', str(path),
                               '-map', '0:a:0', '-f', 'f32le', '-ar', '48000', '-ac', '2', '-'], capture_output=True, check=True).stdout
        audio = np.frombuffer(data, dtype='<f4').reshape(-1, 2)
        row.update(rms=float(np.sqrt(np.mean(audio**2))), peak=float(np.max(np.abs(audio))))
        assert row['peak'] < 1
        return row, audio
    assert not tracks
    return row, None


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={'width': 390, 'height': 1000}, reduced_motion='reduce')
        errors = []; downloads = []
        page.on('pageerror', lambda e: errors.append(str(e)))
        page.on('download', lambda d: downloads.append(d))
        url = 'http://127.0.0.1:8765/pt-br/tools/forge/?equipment=longsword&mode=advanced&visual_effects=sonic'
        page.goto(url, wait_until='networkidle'); expect(page.locator('#forge-visual-loading')).to_be_hidden()
        dismiss = page.get_by_role('button', name='Entendi', exact=True)
        if dismiss.count() and dismiss.is_visible(): dismiss.click()
        page.locator('.forge-media-options').evaluate('e=>e.open=true')
        include = page.locator('#forge-export-audio'); expect(include).to_be_checked()
        button = page.locator('[data-forge-media-format=mp4]')
        expect(button).to_have_text('MP4 com som')

        def download(name):
            with page.expect_download(timeout=120000) as item: button.click()
            path = OUT / name; item.value.save_as(path); return path

        # Sound export works even if preview sound was never enabled or motion is paused.
        first, actual = inspect(download('sonic-with-audio.mp4'), True)
        assert first['rms'] > .005
        reference = page.evaluate('''async()=>{
          const b=await ForgeVisualAudio.renderTrack({state:{effects:['sonic'],effect_intensities:{sonic:100},intensity:100},volume:.25,sonicVariant:'riser'});
          let raw='';for(const n of new Uint8Array(b.getChannelData(0).buffer))raw+=String.fromCharCode(n);return btoa(raw);
        }''')
        expected = np.frombuffer(base64.b64decode(reference), dtype='<f4')
        correlation = float(np.corrcoef(expected[4800:-4800], actual[4800:len(expected)-4800, 0])[0, 1])
        assert correlation > .96, correlation
        first['decoded_audio_correlation'] = correlation; rows.append(first)
        page.locator('#forge-sound-toggle').click(); expect(page.locator('#forge-sound-toggle')).to_have_attribute('aria-pressed', 'true')
        page.locator('#forge-sound-volume').fill('75'); page.locator('#forge-sonic-sound').select_option('tech')
        page.locator('#forge-visual-effects input[value=poison]').check()
        page.locator('#forge-visual-effects input[value=fire]').check()
        mixed, _ = inspect(download('tech-poison-fire-with-audio.mp4'), True)
        assert mixed['rms'] > .002; rows.append(mixed)
        page.locator('#forge-sound-volume').fill('0')
        zero, _ = inspect(download('zero-volume.mp4'), True)
        assert zero['rms'] < .00001; rows.append(zero)
        include.uncheck(); expect(button).to_have_text('MP4 sem som')
        silent, _ = inspect(download('explicitly-silent.mp4'), False); rows.append(silent)
        include.check(); page.locator('#forge-sound-volume').fill('50')
        completed = len(downloads)
        button.click(); expect(page.locator('#forge-media-cancel')).to_be_visible(); page.locator('#forge-media-cancel').click()
        expect(page.locator('#forge-media-status')).to_have_text('Exportação cancelada.')
        assert len(downloads) == completed
        # Cancellation releases the busy flag and native encoders for the next job.
        recovered, _ = inspect(download('after-cancel.mp4'), True); rows.append(recovered)
        assert not errors, errors
        page.locator('.forge-media-options').evaluate('e=>e.scrollIntoView({block:"center"})')
        page.locator('.forge-media-options').screenshot(path=str(OUT / 'download-controls.png'))
        page.close()
        context = browser.new_context()
        context.add_init_script('window.AudioEncoder=undefined')
        page = context.new_page(); page.goto(url, wait_until='networkidle')
        expect(page.locator('#forge-visual-loading')).to_be_hidden()
        page.locator('.forge-media-options').evaluate('e=>e.open=true')
        expect(page.locator('#forge-export-audio')).to_be_disabled()
        expect(page.locator('#forge-export-audio')).not_to_be_checked()
        expect(page.locator('[data-forge-media-format=mp4]')).to_have_text('MP4 sem som')
        expect(page.locator('#forge-export-audio-help')).to_contain_text('não consegue exportar MP4 com som')
        context.close(); browser.close()
    report = {'exports': rows, 'cancel_and_recover': True, 'unsupported_browser_explicit': True, 'page_errors': errors}
    (OUT / 'report.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    print(json.dumps(report))


if __name__ == '__main__':
    main()
