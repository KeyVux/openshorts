"""Exercise the SFX route in isolation from the server's optional ML stack."""
import ast
import asyncio
import glob
import json
import os
import uuid
from pathlib import Path
from typing import List
from unittest.mock import AsyncMock, Mock

import httpx
import pytest
from fastapi import FastAPI, Request, Form, File, UploadFile, HTTPException


@pytest.mark.parametrize('case,expected', [('success', 200), ('timing', 400), ('owner', 403)])
def test_sfx_upload_authorization_and_persistence(tmp_path, monkeypatch, case, expected):
    import sfx
    import media_effects
    directory = tmp_path / 'job'
    directory.mkdir()
    (directory / 'clip.mp4').write_bytes(b'video')
    metadata = directory / 'test_metadata.json'
    metadata.write_text(json.dumps({'shorts': [{}]}))
    jobs = {'job': {'result': {'clips': [{}]}}}
    owner = AsyncMock(side_effect=HTTPException(403, 'Forbidden') if case == 'owner' else None)
    archive = Mock()
    def render(source, output, files, cues):
        assert len(files) == 2 and all(Path(p).read_bytes() == b'sound' for p in files)
        Path(output).write_bytes(b'mixed')
    mixer = Mock(side_effect=render)
    monkeypatch.setattr(sfx, 'render', mixer)
    monkeypatch.setattr(media_effects, 'probe', lambda _: {'format': {'duration': '3'}})
    async def deliver(request, job_id, name):
        return name
    app = FastAPI()
    scope = dict(app=app, Request=Request, Form=Form, File=File, List=List,
                 UploadFile=UploadFile, HTTPException=HTTPException, asyncio=asyncio,
                 os=os, json=json, glob=glob, uuid=uuid, jobs=jobs,
                 OUTPUT_DIR=str(tmp_path), _rerender_locks={},
                 require_managed_entitlement=AsyncMock(), _ensure_job_files=AsyncMock(),
                 _assert_job_owner=owner, _deliver=deliver, _archive_clip_edit_bg=archive,
                 write_json_atomic=lambda path, value, **kw: Path(path).write_text(json.dumps(value)))
    tree = ast.parse((Path(__file__).parents[1] / 'app.py').read_text(encoding='utf-8'))
    route = next(n for n in tree.body if isinstance(n, ast.AsyncFunctionDef) and n.name == 'add_clip_sfx')
    exec(compile(ast.Module(body=[route], type_ignores=[]), 'sfx_route', 'exec'), scope)
    async def exercise():
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url='http://test') as client:
            return await client.post('/api/clip/sfx', data={
                'job_id': 'job', 'clip_index': '0', 'input_filename': 'clip.mp4',
                'cues': json.dumps([{'start': 9 if case == 'timing' else 0}, {'start': 1}])},
                files=[('effects', ('one.wav', b'sound', 'audio/wav')),
                       ('effects', ('two.wav', b'sound', 'audio/wav'))])
    response = asyncio.run(exercise())
    assert response.status_code == expected, response.text
    owner.assert_awaited_once()
    if expected == 200:
        url = response.json()['new_video_url']
        assert jobs['job']['result']['clips'][0]['video_url'] == url
        assert json.loads(metadata.read_text())['shorts'][0]['video_url'] == url
        archive.assert_called_once()
        mixer.assert_called_once()
    else:
        mixer.assert_not_called()
        archive.assert_not_called()
        assert json.loads(metadata.read_text()) == {'shorts': [{}]}
