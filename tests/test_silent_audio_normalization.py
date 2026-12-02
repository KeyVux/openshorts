import math
import shutil
import struct
import subprocess

import pytest
from ffmpeg_utils import LOUDNORM_FILTER


@pytest.mark.skipif(not shutil.which('ffmpeg'), reason='FFmpeg not installed')
@pytest.mark.parametrize('layout', ['mono', 'stereo'])
def test_silent_normalized_audio_is_encodable_and_finite(tmp_path, layout):
    path = tmp_path / 'silent.m4a'
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-f', 'lavfi', '-i',
                    f'anullsrc=r=16000:cl={layout}', '-t', '2', '-af',
                    LOUDNORM_FILTER, '-c:a', 'aac', str(path)],
                   capture_output=True, check=True)
    pcm = subprocess.check_output(['ffmpeg', '-v', 'error', '-i', str(path),
                                   '-f', 'f32le', '-acodec', 'pcm_f32le', '-'])
    samples = struct.unpack(f'<{len(pcm) // 4}f', pcm)
    assert samples and all(math.isfinite(s) and abs(s) < 1e-6 for s in samples)
