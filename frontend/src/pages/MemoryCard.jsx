// A printable memory card: photo + story + the elder's own words.
// Families can print it for the photo album, the fridge, or the care-home room.
import { useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { getTile } from '../lib/api';
import Lantern from '../components/Lantern';

export default function MemoryCard() {
  const { memoryId } = useParams();
  const [m, setM] = useState(null);
  const [err, setErr] = useState('');

  useEffect(() => { getTile(memoryId).then(setM).catch((e) => setErr(e.message)); }, [memoryId]);

  if (err) return <div className="p-10 text-center">{err} · <Link to="/" className="underline">Home</Link></div>;
  if (!m) return <div className="p-10 text-center text-amber-soft">Loading…</div>;

  const turns = (m.turns || []).filter((t) => t.transcript);
  const meta = [m.year, m.place, m.people].filter(Boolean).join(' · ');
  const made = m.created_at ? new Date(m.created_at).toLocaleDateString() : '';

  return (
    <div className="min-h-screen bg-stone-200 print:bg-white py-8 print:py-0">
      <div className="max-w-[820px] mx-auto mb-4 flex justify-between px-4 print:hidden">
        <Link to={`/wall?open=${memoryId}`} className="text-indigo-lantern text-sm">← Back</Link>
        <button onClick={() => window.print()} className="bg-amber-lantern text-indigo-deep font-semibold px-5 py-2 rounded-full shadow">
          🖨 Print / Save as PDF
        </button>
      </div>

      <article className="memory-card max-w-[820px] mx-auto bg-[#fffaf0] text-stone-800 shadow-2xl print:shadow-none px-12 py-10 print:px-10 print:py-6"
        style={{ fontFamily: '"Noto Serif TC", "Microsoft JhengHei", serif' }}>
        <header className="flex items-center gap-3 border-b-2 border-amber-600/40 pb-4 mb-6">
          <Lantern size={40} />
          <div className="flex-1">
            <div className="text-xs tracking-[0.3em] text-amber-700 uppercase">AI Memory Lantern · 回憶燈籠</div>
            <div className="text-sm text-stone-500">{meta}</div>
          </div>
        </header>

        <div className="grid grid-cols-5 gap-8 items-start">
          {m.photo_url && (
            <div className="col-span-2">
              <div className="bg-white p-2 pb-8 shadow-md rotate-[-1.5deg] border border-stone-200">
                <img src={m.photo_url} alt="memory" className="w-full" />
              </div>
            </div>
          )}
          <div className={m.photo_url ? 'col-span-3' : 'col-span-5'}>
            {m.title_native && <h1 className="text-4xl font-bold leading-tight">{m.title_native}</h1>}
            <h2 className="text-xl italic text-amber-700 mt-1">{m.title}</h2>
            {m.story_native && <p className="mt-5 text-xl leading-loose">{m.story_native}</p>}
            {m.story && <p className="mt-4 text-base italic text-stone-600 leading-relaxed">{m.story}</p>}
          </div>
        </div>

        {turns.length > 0 && (
          <section className="mt-8 pt-5 border-t border-dashed border-stone-400">
            <div className="text-sm tracking-widest text-amber-700 mb-3">在他們自己的話裡 · IN THEIR OWN WORDS</div>
            <div className="space-y-3">
              {turns.map((t, i) => (
                <div key={i} className="break-inside-avoid">
                  {t.question && <div className="text-sm text-stone-500">問：{t.question}</div>}
                  <div className="text-lg">「{t.transcript}」</div>
                </div>
              ))}
            </div>
          </section>
        )}

        <footer className="mt-8 pt-3 border-t border-stone-300 text-xs text-stone-500 flex justify-between">
          <span>Made with love by the family · {made}</span>
          <span>Film: {m.tile_url ? 'saved on the family computer' : '—'}</span>
        </footer>
      </article>
    </div>
  );
}
