// Landing page — hero, how it works, recent memories, features and live model status.
import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import Lantern from '../components/Lantern';
import FloatingLanterns from '../components/FloatingLanterns';
import { getStatus, listTiles } from '../lib/api';

function Chip({ ok, children, to }) {
  const cls = `px-3 py-1.5 rounded-full border text-xs transition-all hover:-translate-y-0.5 ${ok ? 'border-emerald-300 text-emerald-700 bg-emerald-50' : 'border-orange-300 text-orange-700 bg-orange-50'}`;
  return to ? <Link to={to} className={cls}>{children}</Link> : <span className={cls}>{children}</span>;
}

const STEPS = [
  ['📷', 'Share a photo', '分享老照片', 'Family uploads an old picture'],
  ['💬', 'Talk with Lantern', '與燈籠聊天', 'AI looks at it and asks gentle questions'],
  ['✍️', 'AI weaves a story', 'AI 編織故事', 'From the elder\'s own words'],
  ['🎬', 'A memory film', '回憶影片', 'Moving photo, voice, narrator & music'],
];

const FEATURES = [
  ['🔒', 'Private by design', 'Runs on this laptop. Family photos never go to the cloud (with Ollama).'],
  ['👁️', 'AI that sees the photo', 'Vision models notice clothes, places and faces to ask real questions.'],
  ['🎙️', 'Speak, don\'t type', 'Whisper understands spoken Mandarin. Big buttons, big text (A+).'],
  ['🎵', 'Nostalgic music', 'Four tracks composed on-device, matched to the story\'s mood.'],
  ['🖨', 'Printable memory card', 'Photo + story + their own words on one A4 page for the album.'],
  ['📺', 'Family TV mode', 'Plays every memory film in a row — perfect for gatherings & care homes.'],
];

export default function Home() {
  const [st, setSt] = useState(null);
  const [offline, setOffline] = useState(false);
  const [tiles, setTiles] = useState([]);

  useEffect(() => {
    getStatus().then(setSt).catch(() => setOffline(true));
    listTiles().then((d) => setTiles(d.tiles)).catch(() => {});
  }, []);

  const llm = st?.llm;
  const ready = tiles.filter((t) => t.tile_url);
  const minutes = Math.round(ready.reduce((a, t) => a + (t.duration_seconds || 0), 0) / 60 * 10) / 10;
  const voices = tiles.reduce((a, t) => a + (t.turns || []).filter((x) => x.transcript).length, 0);

  return (
    <div className="relative min-h-screen overflow-hidden bg-[#FFFDFB] text-cream">
      <FloatingLanterns />
      <div className="blob bg-orange-200 w-[30rem] h-[30rem] -top-40 -right-32" />
      <div className="blob bg-amber-100 w-[26rem] h-[26rem] top-[40%] -left-40" style={{ animationDelay: '-6s' }} />

      {/* nav */}
      <nav className="relative z-10 max-w-6xl mx-auto px-6 pt-6 flex items-center gap-3">
        <Lantern size={34} />
        <div className="font-serif text-lg font-bold">AI Memory Lantern <span className="text-orange-500">回憶燈籠</span></div>
        <span className="flex-1" />
        <Link to="/wall" className="text-sm text-stone-600 hover:text-orange-600 hidden sm:block">Lantern Wall</Link>
        <Link to="/models" className="text-sm text-stone-600 hover:text-orange-600 hidden sm:block ml-5">AI Models</Link>
        <Link to="/new" className="btn-primary !py-2 !px-4 !text-sm ml-5">Start</Link>
      </nav>

      {/* hero */}
      <section className="relative z-10 max-w-6xl mx-auto px-6 pt-14 pb-10 grid lg:grid-cols-2 gap-10 items-center">
        <div className="stagger">
          <div className="inline-flex items-center gap-2 text-xs font-semibold text-orange-700 bg-orange-100 rounded-full px-3 py-1.5">
            🏮 Elder care · Reminiscence · Multimedia AI
          </div>
          <h1 className="font-serif text-5xl sm:text-6xl font-bold leading-[1.1] mt-5">
            Every old photo <br />holds a <span className="relative inline-block text-orange-500">story
              <svg className="absolute -bottom-2 left-0 w-full" viewBox="0 0 200 12" preserveAspectRatio="none"><path d="M2 9 Q 100 -2 198 8" stroke="#FDBA74" strokeWidth="5" fill="none" strokeLinecap="round" /></svg>
            </span>.
          </h1>
          <p className="text-lg text-stone-600 mt-5 max-w-lg">
            A gentle AI companion that helps grandparents talk about their memories —
            and turns their own voice into a film the family keeps forever.
          </p>
          <div className="flex flex-wrap gap-3 mt-8">
            <Link to="/new" className="btn-primary">✨ Start a memory</Link>
            <Link to="/wall" className="btn-secondary">🏮 Lantern Wall {tiles.length > 0 && `(${tiles.length})`}</Link>
          </div>
          <div className="mt-6 flex flex-wrap gap-2">
            {offline && <Chip ok={false}>Backend offline — run run.bat</Chip>}
            {st && (
              <>
                <Chip ok={st.whisper.mode === 'real'} to="/models">🎙️ Whisper {st.whisper.model}</Chip>
                <Chip ok={llm.provider !== 'none'} to="/models">
                  {llm.provider === 'none' ? '⚠️ No story AI — tap to connect' : `${llm.provider === 'gemini' ? '✨' : '🦙'} ${llm.model}${llm.vision ? ' · 👁️ vision' : ''}`}
                </Chip>
                <Chip ok={st.tts} to="/models">🔊 {st.tts ? 'Neural voice' : 'Browser voice'}</Chip>
                <Chip ok={st.ffmpeg}>🎬 {st.ffmpeg ? 'FFmpeg ready' : 'FFmpeg missing'}</Chip>
              </>
            )}
          </div>
        </div>

        {/* hero visual: stacked polaroids + glowing lantern */}
        <div className="relative h-[420px] hidden lg:block">
          <div className="absolute inset-0 flex items-center justify-center">
            <div className="w-80 h-80 rounded-full bg-gradient-to-br from-orange-200 to-amber-100 blur-2xl opacity-80" />
          </div>
          {[...ready.slice(0, 3), null, null, null].slice(0, 3).map((t, i) => (
            <div key={i} className="absolute pop-in" style={{ width: 230, left: `${16 + i * 17}%`, top: `${12 + (i % 2) * 16}%`, animationDelay: `${0.2 + i * 0.15}s`, zIndex: i }}>
            <div className="bg-white p-3 pb-10 shadow-2xl rounded-sm transition-transform duration-500 hover:!rotate-0 hover:scale-105" style={{ transform: `rotate(${[-8, 5, -3][i]}deg)` }}>
              {t ? <img src={t.thumbnail_url || t.photo_url} alt="" className="w-full aspect-square object-cover" />
                : <div className="w-full aspect-square bg-gradient-to-br from-orange-100 to-amber-50 flex items-center justify-center text-5xl">{['👵', '⛵', '🏮'][i]}</div>}
              <div className="absolute bottom-2 left-3 right-3 text-sm font-serif text-stone-600 truncate">{t ? (t.title_native || t.title) : ['奶奶的青春', '港邊的風', '廟口的夜晚'][i]}</div>
            </div>
            </div>
          ))}
          <div className="absolute right-6 -top-2 lantern-sway"><Lantern size={96} /></div>
        </div>
      </section>

      {/* stats */}
      {tiles.length > 0 && (
        <section className="relative z-10 max-w-6xl mx-auto px-6">
          <div className="card grid grid-cols-3 divide-x divide-orange-100 py-5 stagger">
            {[[tiles.length, 'memories saved', '份回憶'], [voices, 'answers in their own voice', '段親口講述'], [minutes, 'minutes of film', '分鐘影片']].map(([n, en, zh]) => (
              <div key={en} className="text-center">
                <div className="font-serif text-4xl font-bold text-orange-500">{n}</div>
                <div className="text-xs text-stone-500 mt-1">{zh} · {en}</div>
              </div>
            ))}
          </div>
        </section>
      )}

      {/* how it works */}
      <section className="relative z-10 max-w-6xl mx-auto px-6 py-14">
        <h2 className="font-serif text-3xl font-bold text-center">How it works <span className="text-orange-500">怎麼用</span></h2>
        <div className="relative grid sm:grid-cols-2 lg:grid-cols-4 gap-4 mt-8 stagger">
          {STEPS.map(([icon, t, zh, s], i) => (
            <div key={t} className="card card-hover p-5 relative">
              <div className="absolute -top-3 -left-3 w-8 h-8 rounded-full bg-orange-500 text-white font-bold flex items-center justify-center shadow-lg">{i + 1}</div>
              <div className="w-14 h-14 rounded-2xl bg-orange-50 flex items-center justify-center text-3xl">{icon}</div>
              <div className="font-semibold mt-4">{t}</div>
              <div className="text-sm text-orange-600">{zh}</div>
              <div className="text-sm text-stone-500 mt-1">{s}</div>
            </div>
          ))}
        </div>
      </section>

      {/* recent memories */}
      {ready.length > 0 && (
        <section className="relative z-10 max-w-6xl mx-auto px-6 pb-6">
          <div className="flex items-end justify-between mb-4">
            <h2 className="font-serif text-3xl font-bold">Recent memories</h2>
            <Link to="/wall" className="text-orange-600 text-sm font-semibold hover:underline">See all →</Link>
          </div>
          <div className="grid grid-cols-2 lg:grid-cols-4 gap-4 stagger">
            {ready.slice(0, 4).map((t) => (
              <Link key={t.memory_id} to={`/wall?open=${t.memory_id}`} className="group card card-hover overflow-hidden">
                <div className="aspect-[4/3] overflow-hidden"><img src={t.thumbnail_url || t.photo_url} alt="" className="w-full h-full object-cover transition-transform duration-700 group-hover:scale-110" /></div>
                <div className="p-3">
                  <div className="font-serif font-semibold truncate">{t.title_native || t.title}</div>
                  <div className="text-xs text-stone-500">{[t.year, t.place].filter(Boolean).join(' · ')}</div>
                </div>
              </Link>
            ))}
          </div>
        </section>
      )}

      {/* features */}
      <section className="relative z-10 max-w-6xl mx-auto px-6 py-14">
        <h2 className="font-serif text-3xl font-bold text-center">Made for real families</h2>
        <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-4 mt-8 stagger">
          {FEATURES.map(([icon, t, s]) => (
            <div key={t} className="flex gap-4 p-5 rounded-2xl bg-white/70 border border-orange-100 card-hover">
              <div className="w-12 h-12 shrink-0 rounded-xl bg-gradient-to-br from-orange-400 to-orange-600 text-white flex items-center justify-center text-2xl shadow-md">{icon}</div>
              <div>
                <div className="font-semibold">{t}</div>
                <div className="text-sm text-stone-500 mt-0.5">{s}</div>
              </div>
            </div>
          ))}
        </div>
      </section>

      <footer className="relative z-10 text-center text-xs text-stone-400 pb-8">
        Group 5 · CCU Multimedia Technology 115-1 · runs 100% on this computer
      </footer>
    </div>
  );
}
