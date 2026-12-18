import shutil
import subprocess

import pytest

from gaming_layout import filtergraph, gameplay_crop
from sfx import render, validate_cues
from media_effects import probe


@pytest.mark.parametrize('box', [(0, 0, 320, 240), (1600, 0, 320, 240),
                                 (0, 840, 320, 240), (1600, 840, 320, 240),
                                 (700, 300, 320, 240), (1, 1, 321, 241)])
def test_gameplay_excludes_webcam(box):
    x, y, w, h = gameplay_crop(1920, 1080, box, 1080 / 960)
    bx, by, bw, bh = box
    assert x >= 0 and y >= 0 and x + w <= 1920 and y + h <= 1080
    assert x + w <= bx or x >= bx + bw or y + h <= by or y >= by + bh
    assert abs(w / h - 1080 / 960) < .01


@pytest.mark.parametrize('cues,count', [([], 1), ([{'start': -1}], 1),
    ([{'start': 4}], 1), ([{'start': float('nan')}], 1),
    ([{'start': 0, 'volume': 3}], 1)])
def test_invalid_sfx_timing(cues, count):
    with pytest.raises(ValueError):
        validate_cues(cues, count, 4)


def ffmpeg(*args):
    if not shutil.which('ffmpeg'):
        pytest.skip('ffmpeg unavailable')
    subprocess.run(['ffmpeg', '-y', '-v', 'error', *map(str, args)],
                   capture_output=True, check=True, timeout=45)


@pytest.mark.parametrize('with_audio', [False, True])
def test_render_geometry_and_timed_multiple_sfx(tmp_path, with_audio):
    source, rendered = tmp_path / 'source.mp4', tmp_path / 'gaming.mp4'
    sound, mixed = tmp_path / 'sfx.wav', tmp_path / 'mixed.mp4'
    audio_args = ['-f', 'lavfi', '-i', 'anullsrc=r=44100:cl=stereo', '-t', '3'] if with_audio else []
    ffmpeg('-f', 'lavfi', '-i', 'color=blue:s=640x360:r=10:d=3', *audio_args,
           '-vf', 'drawbox=x=0:y=0:w=120:h=100:color=red:t=fill',
           '-c:v', 'libx264', '-pix_fmt', 'yuv420p', source)
    ffmpeg('-i', source, '-filter_complex', filtergraph(640, 360, 180, 320, (0, 0, 120, 100)),
           '-map', '[v]', '-map', '0:a?', '-c:v', 'libx264', '-pix_fmt', 'yuv420p', rendered)
    info = probe(rendered)
    video = next(s for s in info['streams'] if s['codec_type'] == 'video')
    assert (video['width'], video['height']) == (180, 320)
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(rendered), '-frames:v', '1',
                          '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True, check=True).stdout
    top = raw[(80 * 180 + 90) * 3:][:3]
    bottom = raw[(240 * 180 + 90) * 3:][:3]
    assert top[0] > 200 and top[2] < 30
    assert bottom[2] > 200 and bottom[0] < 30
    ffmpeg('-f', 'lavfi', '-i', 'sine=frequency=1000:duration=0.3', sound)
    render(str(rendered), str(mixed), [str(sound), str(sound)],
           [{'start': 1, 'volume': .5}, {'start': 2, 'volume': .5}])
    info = probe(mixed)
    assert abs(float(info['format']['duration']) - 3) < .1
    assert any(s['codec_type'] == 'audio' for s in info['streams'])
    import array
    samples = array.array('h', subprocess.run(
        ['ffmpeg', '-v', 'error', '-i', str(mixed), '-vn', '-ar', '8000', '-ac', '1',
         '-f', 's16le', '-'], capture_output=True, check=True).stdout)
    def peak(start, end):
        return max(abs(v) for v in samples[int(start * 8000):int(end * 8000)])
    assert peak(.1, .8) < 40
    assert peak(1.05, 1.2) > 500
    assert peak(2.05, 2.2) > 500
