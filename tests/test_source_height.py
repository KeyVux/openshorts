import pytest
import yt_dlp

from yt_clients import download_format


def select(formats, *, capped=False, height="720"):
    with yt_dlp.YoutubeDL({"quiet": True}) as ydl:
        selector = ydl.build_format_selector(
            download_format(capped, {"SOURCE_MAX_HEIGHT": height}))
        return list(selector({"formats": formats, "incomplete_formats": False,
                              "has_merged_format": True}))


def progressive(height, ext="mp4"):
    return {"format_id": str(height), "height": height, "ext": ext,
            "vcodec": "avc1", "acodec": "mp4a", "url": "https://example.com/video"}


def test_selects_720_instead_of_1080():
    assert select([progressive(360), progressive(720), progressive(1080)])[0]["height"] == 720


def test_fallback_cannot_escape_cap():
    assert select([progressive(1080)]) == []
    assert select([progressive(1080)], capped=True) == []
    assert select([progressive(1080), progressive(None)]) == []


def test_non_mp4_fallback_respects_cap():
    assert select([progressive(480, "webm"), progressive(1080)])[0]["height"] == 480


def test_paid_route_keeps_lower_ceiling():
    assert select([progressive(720), progressive(1080)], capped=True, height="1080")[0]["height"] == 720


@pytest.mark.parametrize("height", ["0", "-1", "bad"])
def test_invalid_setting_fails_clearly(height):
    with pytest.raises(ValueError, match="SOURCE_MAX_HEIGHT"):
        download_format(env={"SOURCE_MAX_HEIGHT": height})


def test_unset_keeps_existing_preferences():
    assert download_format(env={}).endswith('/best[ext=mp4]/best')
    assert 'height<=1080' in download_format(env={})
    assert 'height<=720' in download_format(True, env={})
