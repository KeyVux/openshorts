"""Mix bounded, timed custom sound effects over a rendered video."""
import math
import subprocess
from media_effects import probe


def validate_cues(cues, count, duration):
    if not isinstance(cues, list) or not 1 <= count <= 20 or len(cues) != count:
        raise ValueError('Upload 1 to 20 effects with one timing entry each')
    result = []
    for cue in cues:
        start, volume = float(cue['start']), float(cue.get('volume', 1))
        if not math.isfinite(start) or not 0 <= start < duration:
            raise ValueError('SFX start must be inside the clip')
        if not math.isfinite(volume) or not 0 <= volume <= 2:
            raise ValueError('SFX volume must be between 0 and 2')
        result.append((start, volume))
    return result


def render(source, output, files, cues):
    info = probe(source)
    duration = float(info['format']['duration'])
    timings = validate_cues(cues, len(files), duration)
    command = ['ffmpeg', '-y', '-v', 'error', '-i', source]
    graphs = []
    inputs = []
    if any(s['codec_type'] == 'audio' for s in info['streams']):
        graphs.append('[0:a]asetpts=PTS-STARTPTS[original]')
        inputs.append('[original]')
    for i, (path, (start, volume)) in enumerate(zip(files, timings), 1):
        if not any(s['codec_type'] == 'audio' for s in probe(path)['streams']):
            raise ValueError('Each SFX must contain an audio track')
        command += ['-i', path]
        graphs.append(f'[{i}:a]atrim=duration={duration-start},asetpts=PTS-STARTPTS,'
                      f'volume={volume},adelay={round(start*1000)}:all=1[s{i}]')
        inputs.append(f'[s{i}]')
    graphs.append(''.join(inputs) + f'amix=inputs={len(inputs)}:duration=longest:'
                  f'normalize=0,alimiter=limit=0.95:latency=1,apad,atrim=duration={duration}[audio]')
    command += ['-filter_complex', ';'.join(graphs), '-map', '0:v:0', '-map', '[audio]',
                '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-t', str(duration),
                '-movflags', '+faststart', output]
    subprocess.run(command, capture_output=True, check=True, timeout=600)
