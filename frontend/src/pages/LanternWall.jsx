// The Lantern Wall — every memory as a card. Search, filter by mood, hover to preview,
// open one to watch the film with story + conversation, or play them all in Family TV mode.
import { useEffect, useMemo, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { deleteTile, listTiles } from '../lib/api';
import MemoryTile from '../components/MemoryTile';
import Lantern from '../components/Lantern';
import ModelChip from '../components/ModelChip';
import FilmPlayer from '../components/FilmPlayer';
import FamilyTV from '../components/FamilyTV';

const MOODS = [['all', '🏮', 'All'], ['nostalgic', '🌅', 'Nostalgic'], ['joyful', '☀️', 'Joyful'], ['peaceful', '🍃', 'Peaceful'], ['bittersweet', '🌧️', 'Bittersweet'], ['proud', '🏅', 'Proud']];

export default function LanternWall() {
  const [tiles, setTiles] = useState([]);
  const [loading, setLoading] = useState(true);
  const [open, setOpen] = useState(null);
  const [error, setError] = useState('');
  const [q, setQ] = useState('');
  const [mood, setMood] = useState('all');
  const [tv, setTv] = useState(false);
  const [params] = useSearchParams();

  useEffect(() => {
    listTiles()
      .then((d) => {
        setTiles(d.tiles);
        const id = params.get('open') || params.get('new');
        const t = id && d.tiles.find((x) => x.memory_id === id);
        if (t) setOpen(t);
      })
      .catch(() => setError('Cannot reach the backend. Is run.bat running?'))
      .finally(() => setLoading(false));
  }, []);

  useEffect(() => {
    if (!open) return;
    const onKey = (e) => e.key === 'Escape' && setOpen(null);
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [open]);

  const shown = useMemo(() => tiles.filter((t) => {
    if (mood !== 'all' && t.mood !== mood) return false;
    if (!q.trim()) return true;
    const hay = [t.title, t.title_native, t.place, t.people, t.year, t.story_native, t.story].join(' ').toLowerCase();
    return hay.includes(q.trim().toLowerCase());
  }), [tiles, q, mood]);

  const onDelete = async (t) => {
    if (!window.confirm('Delete this memory? This cannot be undone.')) return;
    await deleteTile(t.memory_id);
    setOpen(null);
    setTiles((ts) => ts.filter((x) => x.memory_id !== t.memory_id));
  };

  const filmLog = open && [...(open.ai_log || [])].reverse().find((l) => l.step === 'film');
  const filmsCount = tiles.filter((t) => t.tile_url).length;

  return (
    <div className="relative min-h-screen bg-gradient-to-b from-white via-orange-50/50 to-white px-5 py-6 text-cream overflow-hidden">
      <div className="blob bg-orange-200 w-96 h-96 -top-32 -left-24" />
      <div className="relative z-10 max-w-6xl mx-auto">
        <div className="flex items-center justify-between mb-6">
          <Link to="/" className="text-amber-soft text-sm hover:underline">← Home</Link>
          <Link to="/new" className="btn-primary !px-5 !py-2 !text-sm">+ New memory</Link>
        </div>

        <div className="flex flex-wrap items-end gap-4 mb-6">
          <Lantern size={56} />
          <div className="flex-1 min-w-[200px]">
            <h1 className="font-serif text-4xl font-bold">Lantern Wall <span className="text-orange-500">回憶牆</span></h1>
            <p className="text-stone-500 text-sm">{tiles.length} {tiles.length === 1 ? 'memory' : 'memories'} preserved · {filmsCount} films</p>
          </div>
          {filmsCount > 0 && (
            <button onClick={() => setTv(true)} className="btn-secondary !py-2.5">📺 Family TV — play all</button>
          )}
        </div>

        {tiles.length > 0 && (
          <div className="flex flex-wrap gap-2 items-center mb-6">
            <div className="relative flex-1 min-w-[220px]">
              <span className="absolute left-3 top-1/2 -translate-y-1/2 text-stone-400">🔍</span>
              <input value={q} onChange={(e) => setQ(e.target.value)} placeholder="Search a place, a name, a year…"
                className="w-full bg-white border-2 border-orange-100 focus:border-orange-400 outline-none rounded-2xl pl-10 pr-3 py-2.5 transition-colors" />
            </div>
            <div className="flex flex-wrap gap-1.5">
              {MOODS.map(([id, icon, label]) => (
                <button key={id} onClick={() => setMood(id)}
                  className={`text-sm px-3 py-2 rounded-full border-2 transition-all ${mood === id ? 'bg-orange-500 border-orange-500 text-white shadow-md' : 'bg-white border-orange-100 text-stone-600 hover:border-orange-300'}`}>
                  {icon} {label}
                </button>
              ))}
            </div>
          </div>
        )}

        {error && <div className="mb-6 bg-rose-50 border-2 border-rose-300 text-rose-700 px-4 py-3 rounded-xl text-sm">{error}</div>}

        {loading ? (
          <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-4 gap-5">
            {Array.from({ length: 8 }).map((_, i) => <div key={i} className="card aspect-[4/4] shimmer" />)}
          </div>
        ) : tiles.length === 0 ? (
          <div className="text-center py-20 card">
            <div className="text-7xl mb-4 lantern-sway inline-block">🏮</div>
            <p className="text-xl font-serif mb-2">The wall is waiting for its first lantern.</p>
            <p className="text-stone-500 text-sm">Upload an old photo and let Lantern ask about it.</p>
            <Link to="/new" className="btn-primary inline-flex mt-6">✨ Start a memory</Link>
          </div>
        ) : shown.length === 0 ? (
          <div className="text-center py-16 text-stone-500">No memories match. <button className="text-orange-600 underline" onClick={() => { setQ(''); setMood('all'); }}>Clear filters</button></div>
        ) : (
          <div key={`${mood}-${q}`} className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-4 gap-5 stagger">
            {shown.map((t) => <MemoryTile key={t.memory_id} tile={t} onPlay={setOpen} />)}
          </div>
        )}
      </div>

      {open && (
        <div className="fixed inset-0 bg-stone-900/50 backdrop-blur-sm z-50 overflow-y-auto fade-in" onClick={() => setOpen(null)}>
          <div className="relative max-w-6xl mx-auto my-8 mx-4 sm:mx-auto bg-white rounded-3xl shadow-2xl p-5 sm:p-8 pop-in" onClick={(e) => e.stopPropagation()}>
            <button onClick={() => setOpen(null)} aria-label="Close"
              className="absolute -top-3 -right-3 bg-orange-500 text-white w-10 h-10 rounded-full font-bold shadow-xl z-10 hover:rotate-90 transition-transform">✕</button>

            {open.tile_url
              ? <FilmPlayer src={open.tile_url} poster={open.photo_url} chapters={filmLog?.chapter_times || []} />
              : <img src={open.photo_url} alt="" className="w-full max-h-[60vh] object-contain rounded-2xl bg-orange-50" />}

            <div className="grid lg:grid-cols-2 gap-8 mt-8">
              <div>
                {open.title_native && <div className="font-serif text-3xl font-bold">{open.title_native}</div>}
                <div className="font-serif text-xl text-orange-600 italic">{open.title}</div>
                <div className="text-stone-500 text-sm mt-1">{[open.year, open.place, open.people].filter(Boolean).join(' · ')}</div>
                {open.story_native && <p className="mt-4 text-lg leading-loose">{open.story_native}</p>}
                {open.story && <p className="mt-3 text-stone-500 italic leading-relaxed">{open.story}</p>}
                {open.photo_observation && <p className="mt-4 text-xs text-stone-500 bg-orange-50 rounded-xl px-3 py-2">👁️ Lantern saw: {open.photo_observation}</p>}
              </div>

              <div className="space-y-3">
                <div className="text-xs font-bold tracking-widest text-orange-500">THE CONVERSATION · 對話</div>
                {(open.turns || []).filter((t) => t.transcript).map((t) => (
                  <div key={t.id} className="space-y-2">
                    {t.question && <div className="bg-orange-50 border border-orange-100 rounded-2xl rounded-tl-sm px-3 py-2 text-sm max-w-[90%]">🏮 {t.question}</div>}
                    <div className="bg-gradient-to-br from-orange-400 to-orange-500 text-white rounded-2xl rounded-tr-sm px-3 py-2 text-sm max-w-[90%] ml-auto">{t.transcript}</div>
                  </div>
                ))}
                {(open.ai_log || []).length > 0 && (
                  <div className="pt-3">
                    <div className="text-xs font-bold tracking-widest text-orange-500 mb-2">AI MODELS USED</div>
                    <div className="flex flex-wrap gap-1.5">
                      {open.ai_log.map((l, i) => <ModelChip key={i} provider={l.provider} model={l.model} ms={l.ms} extra={l.step} />)}
                    </div>
                  </div>
                )}
              </div>
            </div>

            <div className="mt-8 pt-5 border-t border-orange-100 flex flex-wrap gap-3 items-center">
              {open.tile_url && <a href={open.tile_url} download={`${open.title_native || 'memory'}.mp4`} className="btn-secondary !py-2 !px-4 !text-sm">⬇ Download film</a>}
              <Link to={`/card/${open.memory_id}`} className="btn-secondary !py-2 !px-4 !text-sm">🖨 Memory card</Link>
              {open.status !== 'ready' && <Link to={`/session/${open.memory_id}`} className="btn-primary !py-2 !px-4 !text-sm">💬 Continue talking</Link>}
              {open.story_native && <Link to={`/weave/${open.memory_id}`} className="btn-secondary !py-2 !px-4 !text-sm">🎬 Re-weave story &amp; film</Link>}
              <span className="flex-1" />
              <button onClick={() => onDelete(open)} className="text-rose-600 hover:underline text-sm">Delete</button>
            </div>
          </div>
        </div>
      )}

      {tv && <FamilyTV tiles={shown} onClose={() => setTv(false)} />}
    </div>
  );
}
