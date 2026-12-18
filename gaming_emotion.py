"""Refine gaming reactions from the cut source's video AND audio."""
import os
import time
import json

PROMPT = '''Watch and listen to this streamer clip. Classify the streamer's reaction,
using face, voice, words and the matching game event together. Ignore emotions of
game characters. Return emotion, emotion_reason (short concrete observed evidence),
emotion_confidence (0 to 1).
Shock: startled/surprised by a game event.
Funny: laughing, trolling or joking.
Angry: frustrated by a loss, bug or difficulty.
Hype: excited about a win or achievement.
Confused: puzzled by strange logic.
Emotional: moved by story or a meaningful moment.
Interact: reads/responds to chat questions or donations.
Unknown: insufficient evidence or no clear dominant reaction.
Distinguish surprise from celebration and sarcastic anger from real frustration.
Never invent events, facial expressions or dialogue. Use Unknown when uncertain.'''


def classify(path):
    import gemini_worker as worker
    client = worker.genai.Client(api_key=os.environ.get('GEMINI_API_KEY'))
    uploaded = worker.upload_media(client, path)
    try:
        deadline = time.monotonic() + 180
        while True:
            info = client.files.get(name=uploaded.name)
            state = getattr(getattr(info, 'state', None), 'name', '')
            if state == 'ACTIVE':
                break
            if state == 'FAILED' or time.monotonic() >= deadline:
                raise ValueError('Emotion video processing unavailable')
            time.sleep(2)
        model = os.environ.get('GEMINI_MODEL') or 'gemini-3.1-flash-lite'
        response = client.models.generate_content(
            model=model, contents=[uploaded, PROMPT],
            config=worker.genai_types.GenerateContentConfig(
                response_mime_type='application/json', response_schema=worker.EmotionResult))
        worker.raise_if_blocked(response)
        result = worker.EmotionResult(**json.loads(response.text)).model_dump()
        result['emotion_confidence'] = max(0, min(1, result['emotion_confidence']))
        result['emotion_source'] = 'video_audio'
        return result, worker._calculate_cost_analysis(response, model)
    finally:
        try:
            client.files.delete(name=uploaded.name)
        except Exception:
            pass
