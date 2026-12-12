// Pick the background music for memory films. Each track can be previewed.
import { useEffect, useRef, useState } from 'react';

const ICON = { harbour_memories: '⛵', rainy_afternoon: '🌧️', temple_fair: '🏮', evening_lullaby: '🌙' };

export default function MusicPicker({ tracks = [], value = 'auto', onChange, busy = false, compact = false, autoLabel }) {
  const [playing, setPlaying] = useState(null);
  const audio = useRef(null);

  useEffect(() => () => audio.current?.pause(), []);

  const preview = (t) => {
    if (!t.url) return;
    if (playing === t.id) { audio.current?.pause(); setPlaying(null); return; }
    audio.current?.pause();
    const a = new Audio(t.url);
    a.volume = 0.6;
    a.onended = () => setPlaying(null);
    a.play().catch(() => setPlaying(null));
    audio.current = a;
    setPlaying(t.id);
  };

  const options = [
    { id: 'auto', name: autoLabel || 'Match the story mood', name_native: '自動配樂', feel: 'AI picks by mood', icon: '✨' },
    ...tracks.map((t) => ({ ...t, icon: ICON[t.id] || '🎵' })),
    { id: 'off', name: 'No music', name_native: '不要音樂', feel: 'voices only', icon: '🔇' },
  ];

  return (
    <div className={`grid gap-2 ${compact ? 'grid-cols-2 sm:grid-cols-3' : 'sm:grid-cols-2'}`}>
      {options.map((t) => {
        const on = value === t.id;
        return (
          <div key={t.id}
            className={`flex items-center gap-2 rounded-xl border px-3 py-2 transition ${on ? 'border-amber-lantern bg-amber-lantern/15' : 'border-amber-lantern/25 hover:border-amber-lantern/60'} ${busy ? 'opacity-60' : ''}`}>
            <button disabled={busy} onClick={() => onChange?.(t.id)} className="flex-1 text-left flex items-center gap-2 min-w-0">
              <span className="text-xl">{t.icon}</span>
              <span className="min-w-0">
                <span className="block text-sm truncate">{t.name_native}{on && ' ✓'}</span>
                <span className="block text-[11px] text-amber-soft/70 truncate">{t.name} · {t.feel}</span>
              </span>
            </button>
            {t.url && (
              <button onClick={() => preview(t)} title="Preview"
                className="w-8 h-8 shrink-0 rounded-full border border-amber-lantern/50 text-amber-soft text-xs hover:bg-amber-lantern/20">
                {playing === t.id ? '■' : '▶'}
              </button>
            )}
            {t.ready === false && <span className="text-[10px] text-amber-soft/60">composing…</span>}
          </div>
        );
      })}
    </div>
  );
}
