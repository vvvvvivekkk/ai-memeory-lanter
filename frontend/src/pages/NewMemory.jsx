// Step 1: upload an old photo (tap or drag & drop) + a few details, then start the conversation.
import { useState } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { uploadMemory } from '../lib/api';
import Lantern from '../components/Lantern';

const TIPS = [
  ['👀', 'Pick a photo with people or a place they know well.'],
  ['📸', 'Phone photo of a printed picture works fine.'],
  ['🗓️', 'A rough year is enough — "around 1965".'],
  ['❤️', 'Sit beside them. Let them hold the phone or look at the screen.'],
];

const field = 'w-full bg-white border-2 border-orange-100 rounded-xl px-4 py-3 focus:border-orange-400 focus:ring-4 focus:ring-orange-100 outline-none transition-all';

export default function NewMemory() {
  const navigate = useNavigate();
  const [photoFile, setPhotoFile] = useState(null);
  const [preview, setPreview] = useState(null);
  const [year, setYear] = useState('');
  const [place, setPlace] = useState('');
  const [people, setPeople] = useState('');
  const [dialect, setDialect] = useState('mandarin');
  const [loading, setLoading] = useState(false);
  const [drag, setDrag] = useState(false);
  const [err, setErr] = useState('');

  const take = (file) => {
    if (!file) return;
    if (!file.type.startsWith('image/') && !/\.(heic|heif)$/i.test(file.name)) { setErr('Please choose an image file.'); return; }
    setErr('');
    setPhotoFile(file);
    setPreview(URL.createObjectURL(file));
  };

  const onSubmit = async (e) => {
    e.preventDefault();
    if (!photoFile) { setErr('Please choose a photo first.'); return; }
    setErr('');
    setLoading(true);
    try {
      const res = await uploadMemory({ photoFile, year, place, people, dialect });
      navigate(`/session/${res.memory_id}`);
    } catch (e) {
      setErr(e.message || 'Upload failed');
      setLoading(false);
    }
  };

  return (
    <div className="relative min-h-screen px-5 py-6 bg-gradient-to-b from-white via-orange-50/50 to-white text-cream overflow-hidden">
      <div className="blob bg-orange-200 w-96 h-96 -top-32 -right-24" />
      <div className="relative max-w-6xl mx-auto">
        <div className="flex items-center justify-between mb-6">
          <Link to="/" className="text-amber-soft text-sm hover:underline">← Back</Link>
          <div className="flex items-center gap-2 text-xs font-semibold">
            {['Photo', 'Talk', 'Film'].map((s, i) => (
              <span key={s} className={`px-3 py-1 rounded-full ${i === 0 ? 'bg-orange-500 text-white' : 'bg-orange-100 text-orange-700'}`}>{i + 1} · {s}</span>
            ))}
          </div>
        </div>

        <h1 className="font-serif text-4xl font-bold mb-1">New memory <span className="text-orange-500">新回憶</span></h1>
        <p className="text-stone-500 mb-8">Upload an old family photo and tell Lantern a little about it.</p>

        <form onSubmit={onSubmit} className="grid lg:grid-cols-5 gap-8">
          {/* photo */}
          <div className="lg:col-span-3">
            <label
              onDragOver={(e) => { e.preventDefault(); setDrag(true); }}
              onDragLeave={() => setDrag(false)}
              onDrop={(e) => { e.preventDefault(); setDrag(false); take(e.dataTransfer.files?.[0]); }}
              className="block cursor-pointer">
              {preview ? (
                <div className="relative flex justify-center py-6">
                  <div className="absolute inset-0 rounded-3xl bg-gradient-to-br from-orange-100 to-amber-50" />
                  <div className="relative pop-in max-w-md"><div className="relative bg-white p-3 pb-12 shadow-2xl rotate-[-2deg]">
                    <img src={preview} alt="preview" className="max-h-[52vh] w-auto object-contain" />
                    <div className="absolute bottom-3 left-4 right-4 font-serif text-stone-500 truncate">{[year, place].filter(Boolean).join(' · ') || 'your memory'}</div>
                  </div></div>
                  <div className="absolute bottom-3 right-3 bg-white/90 text-orange-700 text-xs font-semibold px-3 py-1.5 rounded-full shadow">↻ Change photo</div>
                </div>
              ) : (
                <div className={`aspect-[4/3] rounded-3xl border-[3px] border-dashed flex items-center justify-center transition-all duration-300 ${drag ? 'border-orange-500 bg-orange-100 scale-[1.01]' : 'border-orange-300 bg-white hover:bg-orange-50/60'}`}>
                  <div className="text-center p-6">
                    <div className="w-20 h-20 rounded-3xl bg-gradient-to-br from-orange-400 to-orange-600 text-white flex items-center justify-center text-4xl mx-auto shadow-lg shadow-orange-200 lantern-sway">📷</div>
                    <div className="font-semibold text-lg mt-5">{drag ? 'Drop it here!' : 'Tap to choose a photo'}</div>
                    <div className="text-stone-500 text-sm mt-1">or drag & drop · JPG, PNG, HEIC</div>
                  </div>
                </div>
              )}
              <input type="file" accept="image/*,.heic,.heif" onChange={(e) => take(e.target.files?.[0])} className="hidden" />
            </label>
          </div>

          {/* details */}
          <div className="lg:col-span-2 space-y-4 stagger">
            <div className="card p-5 space-y-4">
              <div>
                <label className="block text-sm font-semibold mb-1.5">🗓️ Year <span className="text-stone-400 font-normal">年份</span></label>
                <input value={year} onChange={(e) => setYear(e.target.value)} placeholder="e.g. 1965" className={field} />
              </div>
              <div>
                <label className="block text-sm font-semibold mb-1.5">📍 Place <span className="text-stone-400 font-normal">地點</span></label>
                <input value={place} onChange={(e) => setPlace(e.target.value)} placeholder="e.g. Kaohsiung harbour" className={field} />
              </div>
              <div>
                <label className="block text-sm font-semibold mb-1.5">👨‍👩‍👧 Who is in the photo? <span className="text-stone-400 font-normal">照片裡的人</span></label>
                <input value={people} onChange={(e) => setPeople(e.target.value)} placeholder="e.g. Mum, Uncle Wei" className={field} />
              </div>
              <div>
                <label className="block text-sm font-semibold mb-1.5">🗣️ They will speak in <span className="text-stone-400 font-normal">語言</span></label>
                <div className="grid grid-cols-3 gap-2">
                  {[['mandarin', '國語', 'Mandarin'], ['taiwanese', '台語', 'Taiwanese'], ['hakka', '客語', 'Hakka']].map(([id, zh, en]) => (
                    <button type="button" key={id} onClick={() => setDialect(id)}
                      className={`rounded-xl border-2 py-2 transition-all ${dialect === id ? 'border-orange-500 bg-orange-50 text-orange-700 font-semibold' : 'border-orange-100 hover:border-orange-300'}`}>
                      <div>{zh}</div><div className="text-[11px] text-stone-500">{en}</div>
                    </button>
                  ))}
                </div>
                {dialect !== 'mandarin' && <div className="text-xs text-stone-500 mt-2">Tip: speech recognition is best in Mandarin — for {dialect === 'taiwanese' ? 'Taiwanese' : 'Hakka'}, a family member can use “Type instead”.</div>}
              </div>
            </div>

            {err && <div className="bg-rose-50 border-2 border-rose-300 text-rose-700 px-4 py-3 rounded-xl text-sm">{err}</div>}

            <button type="submit" disabled={loading} className="btn-primary w-full disabled:opacity-60">
              {loading ? <><span className="w-5 h-5 border-2 border-white border-t-transparent rounded-full animate-spin" /> Restoring the photo…</> : 'Start talking with Lantern →'}
            </button>

            <div className="rounded-2xl bg-orange-50/80 border border-orange-100 p-4">
              <div className="flex items-center gap-2 font-semibold text-sm mb-2"><Lantern size={20} /> Tips for a good session</div>
              <ul className="space-y-1.5">
                {TIPS.map(([i, t]) => <li key={t} className="text-sm text-stone-600 flex gap-2"><span>{i}</span>{t}</li>)}
              </ul>
            </div>
          </div>
        </form>
      </div>
    </div>
  );
}
