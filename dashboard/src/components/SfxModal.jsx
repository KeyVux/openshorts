import { useEffect, useState } from 'react';
import Modal from './ui/Modal';
import { apiFetch } from '../lib/api';

function SoundPreview({ file }) {
    const [url, setUrl] = useState('');
    useEffect(() => {
        const preview = URL.createObjectURL(file);
        setUrl(preview);
        return () => URL.revokeObjectURL(preview);
    }, [file]);
    return <audio controls src={url} className="w-full" />;
}

export default function SfxModal({ jobId, index, filename, videoUrl, onClose, onApplied }) {
    const [effects, setEffects] = useState([]);
    const [busy, setBusy] = useState(false);
    const [error, setError] = useState('');
    const [duration, setDuration] = useState(0);
    const update = (i, key, value) => setEffects(rows => rows.map((row, j) => j === i ? { ...row, [key]: value } : row));
    const save = async () => {
        setBusy(true); setError('');
        try {
            const body = new FormData();
            body.append('job_id', jobId); body.append('clip_index', index);
            body.append('input_filename', filename);
            body.append('cues', JSON.stringify(effects.map(e => ({ start: Number(e.start), volume: Number(e.volume) }))));
            effects.forEach(e => body.append('effects', e.file));
            const response = await apiFetch('/api/clip/sfx', { method: 'POST', body });
            const data = await response.json();
            if (!response.ok) throw new Error(data.detail || 'Could not apply SFX');
            await onApplied(data); onClose();
        } catch (e) { setError(e.message); }
        finally { setBusy(false); }
    };
    return <Modal isOpen title="Custom SFX" onClose={busy ? () => {} : onClose}>
        <video controls src={videoUrl} className="w-full max-h-64" onLoadedMetadata={e => setDuration(e.currentTarget.duration)} />
        <p className="text-xs text-muted my-3">Add one or more sounds. Start times are seconds from the beginning of this finished clip. Overlapping effects are mixed together.</p>
        <fieldset disabled={busy} className="space-y-3">
            <label className="block text-sm">Add custom sounds (up to 20)
                <input type="file" accept="audio/*" multiple onChange={e => {
                    const files = [...e.target.files];
                    if (effects.length + files.length > 20 || files.some(f => f.size > 30 * 1024 * 1024)) {
                        setError('Maximum 20 sounds, 30 MB each'); return;
                    }
                    setEffects(rows => [...rows, ...files.map(file => ({ file, start: 0, volume: 1 }))]);
                    e.target.value = '';
                }} />
            </label>
            {effects.map((effect, i) => <div key={i} className="border border-rule p-3 rounded space-y-2">
                <p className="text-sm break-all">{effect.file.name}</p>
                <SoundPreview file={effect.file} />
                <label className="block text-xs">Start (seconds)
                    <input aria-label={`SFX ${i + 1} start`} className="input-field" type="number" min="0" max={duration || undefined} step="0.01" value={effect.start} onChange={e => update(i, 'start', e.target.value)} />
                </label>
                <label className="block text-xs">Volume: {Math.round(effect.volume * 100)}%
                    <input aria-label={`SFX ${i + 1} volume`} type="range" min="0" max="2" step="0.05" value={effect.volume} onChange={e => update(i, 'volume', e.target.value)} />
                </label>
                <button type="button" className="btn-ghost text-xs" onClick={() => setEffects(rows => rows.filter((_, j) => j !== i))}>Remove</button>
            </div>)}
            {error && <p role="alert" className="text-sm text-red-500">{error}</p>}
            <button type="button" className="btn-primary" disabled={!effects.length || busy} onClick={save}>{busy ? 'Mixing…' : 'Apply SFX'}</button>
        </fieldset>
    </Modal>;
}
