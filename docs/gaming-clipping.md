# Gaming Clipping

Choose **advanced setup → vertical layout → Gaming Clipping**. Output is 9:16:

- Top half: the streamer webcam, with the existing blurred backdrop filling unused space.
- Bottom half: gameplay from the same frame, cropped and zoomed to exclude the detected webcam region.

Webcam detection checks each scene. A scene without a detectable streamer webcam
fails with an explanation instead of producing an unrelated face crop. Detection
is approximate; check the result for unusual webcam borders or moving overlays.

Gaming selection watches video and listens to audio through Gemini. It searches
for trigger/reaction/payoff moments, then refines the emotion on each selected
source clip. Categories: Shock, Funny, Angry, Hype, Confused, Emotional, Interact.
Unknown means insufficient evidence or unavailable analysis. Cards show the
label, evidence and model confidence; confidence is not a measured accuracy rate.
Requires a Gemini key; these video calls incur model usage recorded in metadata.
Transcript analysis remains available for other layouts.

After generation, click **Edit SFX** on a clip. Upload one or more custom audio
files, preview each sound, set its start in seconds on the finished clip, and
adjust its volume. Apply SFX renders a new video that mixes overlapping sounds
over the existing audio. Limits: 20 sounds, 30 MB each, 100 MB total. Effects are
trimmed at the clip end; the video's duration stays the same. Applying again
adds sounds to the currently selected server version.

API: send `"layouts": ["gaming"]` to `/api/process`. For SFX, POST multipart
`job_id`, `clip_index`, `input_filename`, `effects` (repeated audio uploads), and
`cues` (JSON array with one `{ "start": 1.5, "volume": 0.8 }` per file) to
`/api/clip/sfx`. Timing is relative to the finished clip. Existing job ownership
and entitlement checks apply.
