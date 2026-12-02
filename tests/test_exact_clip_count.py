import pytest
from clip_selection import fulfill_requested_count


def fill(result=None, duration=600, count=8, **settings):
    return fulfill_requested_count(result, duration,
        {"CLIP_TARGET_MIN": str(count), "CLIP_TARGET_MAX": str(count), **settings})


def clip(start=10, end=40, score=90):
    return {"start": start, "end": end, "predicted_score": score,
            "video_title_for_youtube_short": "Detected moment"}


def test_keeps_detected_moments_and_fills_exact_shortfall():
    original = {"shorts": [clip()], "cost_analysis": {"total_cost": 1}}
    out = fill(original)
    assert len(out["shorts"]) == 8
    assert out["fallback_clip_count"] == 7
    assert clip() in out["shorts"]
    assert out["cost_analysis"] == original["cost_analysis"]
    assert len(original["shorts"]) == 1
    assert all(0 <= c["start"] < c["end"] <= 600 for c in out["shorts"])


@pytest.mark.parametrize("result", [None, {}, {"shorts": []}])
def test_empty_ai_result_still_gives_requested_number(result):
    out = fill(result, count=15)
    assert len(out["shorts"]) == 15
    assert all(c["is_fallback"] and c["predicted_score"] == 0 for c in out["shorts"])


def test_overfilled_result_keeps_best_scores():
    out = fill({"shorts": [clip(0, 30, 10), clip(60, 90, 95), clip(100, 130, 80)]}, count=2)
    assert [c["predicted_score"] for c in out["shorts"]] == [95, 80]


def test_short_source_uses_distinct_ranges_instead_of_duplicates():
    out = fill(duration=8, count=5)
    spans = {(c["start"], c["end"]) for c in out["shorts"]}
    assert len(spans) == 5
    assert all(0 <= s < e <= 8 for s, e in spans)


def test_gaps_are_preferred_to_overlapping_good_moments():
    out = fill({"shorts": [clip(0, 30)]}, duration=120, count=4)
    ordered = out["shorts"]
    assert all(a["end"] <= b["start"] + 1e-6 for a, b in zip(ordered, ordered[1:]))


def test_bad_and_duplicate_ai_ranges_do_not_use_up_slots():
    out = fill({"shorts": [clip(), clip(), clip(80, 50), clip(float('nan'), 90)]}, count=4)
    assert len(out["shorts"]) == 4
    assert out["fallback_clip_count"] == 3


def test_explicit_duration_band_is_used_for_fallbacks():
    out = fill(count=3, CLIP_MIN_SECONDS="45", CLIP_MAX_SECONDS="55")
    assert all(45 <= c["end"] - c["start"] <= 55 for c in out["shorts"])


@pytest.mark.parametrize("env", [{}, {"CLIP_TARGET_MIN": "2", "CLIP_TARGET_MAX": "6"}])
def test_automatic_and_range_targets_are_unchanged(env):
    original = {"shorts": [clip()]}
    assert fulfill_requested_count(original, 600, env) is original


def test_no_usable_duration_fails_clearly():
    with pytest.raises(ValueError, match="duration"):
        fill(duration=0)
