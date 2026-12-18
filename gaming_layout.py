"""Synchronous streamer/game panels, using the existing blurred backdrop."""
from ffmpeg_utils import blurred_backdrop


def gameplay_crop(orig_w, orig_h, box, aspect):
    """Largest crop at the panel aspect that excludes the webcam entirely."""
    x, y, w, h = box
    candidates = [(0, 0, x, orig_h), (x + w, 0, orig_w - x - w, orig_h),
                  (0, 0, orig_w, y), (0, y + h, orig_w, orig_h - y - h)]
    crops = []
    for left, top, width, height in candidates:
        cw = int(min(width, height * aspect)) // 2 * 2
        ch = int(cw / aspect) // 2 * 2
        if min(cw, ch) >= 2:
            # Round inward so even alignment cannot expose the webcam edge.
            cx = int(left + (width - cw) / 2 + 1) // 2 * 2
            cy = int(top + (height - ch) / 2 + 1) // 2 * 2
            crops.append((cx, cy, cw, ch))
    if not crops:
        raise ValueError('No gameplay region remains outside the webcam')
    return max(crops, key=lambda crop: crop[2] * crop[3])


def filtergraph(orig_w, orig_h, out_w, out_h, box):
    if not box:
        raise ValueError('Gaming Clipping requires a visible streamer webcam in the source')
    x, y, w, h = [int(v) // 2 * 2 for v in box]
    if min(w, h) < 2 or x < 0 or y < 0 or x + w > orig_w or y + h > orig_h:
        raise ValueError('Invalid streamer webcam region')
    half = out_h // 4 * 2
    gx, gy, gw, gh = gameplay_crop(orig_w, orig_h, box, out_w / (out_h-half))
    # Both branches read the same frame: no independent seek or timing offset.
    return (
        '[0:v]split=4[cb][cf][gb][gf];'
        f'[cb]crop={w}:{h}:{x}:{y},{blurred_backdrop(out_w, half, 14)}[ct];'
        f'[cf]crop={w}:{h}:{x}:{y},scale={out_w}:{half}:force_original_aspect_ratio=decrease[cam];'
        '[ct][cam]overlay=(W-w)/2:(H-h)/2[top];'
        f'[gb]crop={gw}:{gh}:{gx}:{gy},{blurred_backdrop(out_w, out_h-half, 14)}[bt];'
        f'[gf]crop={gw}:{gh}:{gx}:{gy},scale={out_w}:{out_h-half}[game];'
        '[bt][game]overlay=(W-w)/2:(H-h)/2[bottom];'
        '[top][bottom]vstack=inputs=2,setsar=1[v]'
    )
