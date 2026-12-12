// AI writes the story live, then the film is rendered and revealed like a cinema curtain.
import { useEffect, useRef, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { getMusic, getTile, makeFilm, weaveStory } from '../lib/api';
import Lantern from '../components/Lantern';
import ModelChip from '../components/ModelChip';
import Typewriter from '../components/Typewriter';
import MusicPicker from '../components/MusicPicker';
import FilmPlayer from '../components/FilmPlayer';

const MOOD = { joyful: '☀️', nostalgic: '🌅', peaceful: '🍃', bittersweet: '🌧️', proud: '🏅' };
const LOOKS = [
  ['warm', '🌇', 'Warm', '溫暖', 'soft golden film'],
  ['sepia', '📜', 'Old photo', '懷舊', 'brown sepia + grain'],
  ['clean', '✨', 'Clean', '清晰', 'true colours'],
];
const FILM_STEPS = ['Planning the shots', 'Moving the camera across the photo', 'Adding soft transitions', 'Mixing voice, narrator & music', 'Applying the film look'];

export default function Weave() {
  const { memoryId } = useParams();
  const [memory, setMemory] = useState(null);
  const [story, setStory] = useState(null);
  const [typed, setTyped] = useState(false);
  const [film, setFilm] = useState(null);
  const [step, setStep] = useState('story'); // story | film | done
  const [elapsed, setElapsed] = useState(0);
  const [err, setErr] = useState('');
  const [tracks, setTracks] = useState([]);
  const [remix, setRemix] = useState(false);
  const [look, setLook] = useState(null);
  const [music, setMusic] = useState(null);
  const ran = useRef(false);

  const rerender = async (patch) => {
    const next = { music: patch.music ?? music ?? film?.music_choice, look: patch.look ?? look ?? film?.look };
    setMusic(next.music); setLook(next.look);
    setRemix(true); setErr('');
    const t = setInterval(() => setElapsed((e) => e + 1), 1000);
    setElapsed(0);
    try {
      const r = await fetch(`/api/memory/${memoryId}/film`, {
        method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(next),
      });
      if (!r.ok) throw new Error((await r.json()).detail || 'Film failed');
      setFilm(await r.json());
    } catch (e) { setErr(e.message); }
    clearInterval(t);
    setRemix(false);
  };

  useEffect(() => {
    if (ran.current) return;
    ran.current = true;
    getTile(memoryId).then(setMemory);
    getMusic().then((r) => setTracks(r.tracks)).catch(() => {});
    const t = setInterval(() => setElapsed((e) => e + 1), 1000);
    (async () => {
      try {
        const st = await weaveStory(memoryId);
        setStory(st);
        setStep('film');
        const f = await makeFilm(memoryId);
        setFilm(f);
        setLook(f.look);
        setMusic(f.music_choice);
        setStep('done');
      } catch (e) {
        setErr(e.message);
      } finally {
        clearInterval(t);
      }
    })();
    return () => clearInterval(t);
  }, [memoryId]);

  const turns = (memory?.turns || []).filter((t) => t.transcript);
  const filmStep = FILM_STEPS[Math.min(Math.floor(elapsed / 6), FILM_STEPS.length - 1)];

  return (
    <div className="relative min-h-screen bg-gradient-to-b from-white via-orange-50/60 to-white text-cream px-5 py-6 overflow-hidden">
      <div className="blob bg-orange-200 w-96 h-96 -top-24 -right-24" />
      <div className="blob bg-amber-100 w-80 h-80 top-1/2 -left-32" style={{ animationDelay: '-5s' }} />
      <div className="relative max-w-6xl mx-auto">
        <div className="flex items-center justify-between mb-6">
          <Link to="/" className="text-amber-soft text-sm hover:underline">← Home</Link>
          <Link to="/wall" className="text-amber-soft text-sm hover:underline">Lantern Wall →</Link>
        </div>

        <div className="flex items-center gap-4 mb-8">
          <div className={`rounded-full ${step !== 'done' ? 'lantern-pulse' : ''}`}><Lantern size={64} /></div>
          <div>
            <h1 className="font-serif text-4xl font-bold">{step === 'done' ? 'The lantern is lit ✨' : 'Weaving the memory…'}</h1>
            <div className="text-amber-soft/80 text-sm">
              {step === 'story' && `The AI is reading the conversation · ${elapsed}s`}
              {step === 'film' && `${filmStep}… · ${elapsed}s`}
              {step === 'done' && 'Your memory film is ready to watch, share and print.'}
            </div>
          </div>
        </div>

        {/* pipeline */}
        <div className="grid sm:grid-cols-3 gap-3 mb-8 stagger">
          {[
            ['listen', '🎙️', 'Listened', `${turns.length} answer${turns.length === 1 ? '' : 's'} transcribed`, true],
            ['story', '✍️', 'Story written', story ? `${story.provider}${story.model ? ' · ' + story.model : ''}` : 'reading the conversation…', !!story],
            ['film', '🎬', 'Film made', film ? `${Math.round(film.duration_seconds)}s · ${film.shots} moving shots · ${film.transitions?.length || 0} transitions` : step === 'film' ? filmStep : 'waiting', !!film],
          ].map(([key, icon, title, sub, ok]) => (
            <div key={key} className={`relative overflow-hidden rounded-2xl p-4 border-2 transition-all duration-500 ${ok ? 'border-orange-400 bg-white shadow-lg shadow-orange-100' : step === key ? 'border-orange-300 bg-white' : 'border-orange-100 bg-white/70'}`}>
              {step === key && !ok && <div className="absolute inset-x-0 bottom-0 h-1 progress-bar" />}
              <div className="flex items-center gap-3">
                <div className={`w-10 h-10 rounded-xl flex items-center justify-center text-xl ${ok ? 'bg-orange-500 text-white pop-in' : 'bg-orange-50'}`}>{ok ? '✓' : icon}</div>
                <div className="min-w-0">
                  <div className="font-semibold">{title}</div>
                  <div className="text-xs text-amber-soft/80 truncate">{sub}</div>
                </div>
              </div>
            </div>
          ))}
        </div>

        {err && <div className="mb-6 bg-rose-50 border-2 border-rose-300 text-rose-700 rounded-xl px-4 py-3">{err}</div>}

        <div className="grid lg:grid-cols-5 gap-6 items-start">
          {/* story */}
          <div className="lg:col-span-2 card p-6 min-h-[300px]">
            {!story ? (
              <div className="space-y-3">
                <div className="h-7 w-2/3 rounded-lg shimmer" />
                <div className="h-4 w-full rounded shimmer" />
                <div className="h-4 w-5/6 rounded shimmer" />
                <div className="h-4 w-4/6 rounded shimmer" />
                <div className="text-sm text-amber-soft/70 pt-2 flex items-center gap-2"><span className="dot-pulse"><i /><i /><i /></span> writing…</div>
              </div>
            ) : (
              <div className="fade-in">
                <div className="flex items-start justify-between gap-3">
                  <div>
                    {story.title_native && <div className="font-serif text-3xl font-bold">{story.title_native}</div>}
                    <div className="font-serif text-xl text-orange-600 italic">{story.title}</div>
                  </div>
                  {story.mood && (
                    <div className="text-center pop-in">
                      <div className="text-4xl">{MOOD[story.mood] || '🏮'}</div>
                      <div className="text-[10px] uppercase tracking-wider text-amber-soft/70">{story.mood}</div>
                    </div>
                  )}
                </div>
                <p className="mt-4 text-lg leading-loose">
                  <Typewriter text={story.story_native} speed={40} onDone={() => setTyped(true)} />
                </p>
                {typed && story.story && <p className="mt-4 text-stone-500 italic leading-relaxed bubble-in">{story.story}</p>}
                <div className="mt-4"><ModelChip provider={story.provider} model={story.model} ms={story.ms} /></div>
              </div>
            )}
          </div>

          {/* film */}
          <div className="lg:col-span-3">
            {film ? (
              <div className="relative">
                {remix && (
                  <div className="absolute inset-0 z-20 rounded-[18px] bg-white/80 backdrop-blur-sm flex flex-col items-center justify-center text-orange-700 fade-in">
                    <div className="w-12 h-12 border-4 border-orange-500 border-t-transparent rounded-full animate-spin mb-3" />
                    <div className="font-semibold">Re-making the film…</div>
                    <div className="text-xs mt-1">{filmStep} · {elapsed}s</div>
                  </div>
                )}
                <FilmPlayer src={film.tile_url} poster={memory?.photo_url} chapters={film.chapter_times || []} />
                <div className="flex flex-wrap gap-2 mt-3">
                  <ModelChip provider="ffmpeg" model="film" ms={film.ms} extra={film.narration ? 'with narrator' : 'no narrator'} />
                  <ModelChip provider="music" model={film.music || 'off'} />
                </div>
              </div>
            ) : (
              <div className="rounded-[18px] aspect-video bg-gradient-to-br from-stone-900 to-orange-950 relative overflow-hidden flex items-center justify-center">
                {memory?.photo_url && <img src={memory.photo_url} alt="" className="absolute inset-0 w-full h-full object-cover opacity-30 blur-sm photo-breathe" />}
                <div className="relative text-center text-orange-50">
                  <div className="w-14 h-14 border-4 border-orange-400 border-t-transparent rounded-full animate-spin mx-auto mb-4" />
                  <div className="font-serif text-xl">{step === 'film' ? 'Filming your memory…' : 'The film starts after the story'}</div>
                  {step === 'film' && <div className="text-sm text-orange-200 mt-1">{filmStep}</div>}
                </div>
              </div>
            )}
          </div>
        </div>

        {film && (
          <div className="grid lg:grid-cols-5 gap-6 mt-6 stagger">
            <div className="lg:col-span-2 card p-5">
              <div className="font-serif text-lg font-semibold mb-1">🎞️ Film look</div>
              <div className="text-xs text-amber-soft/70 mb-3">How old should it feel?</div>
              <div className="grid grid-cols-3 gap-2">
                {LOOKS.map(([id, icon, en, zh, sub]) => (
                  <button key={id} disabled={remix} onClick={() => rerender({ look: id })}
                    className={`rounded-xl border-2 p-3 text-center transition-all ${(look || film.look) === id ? 'border-orange-500 bg-orange-50 shadow-md' : 'border-orange-100 hover:border-orange-300'} disabled:opacity-60`}>
                    <div className="text-2xl">{icon}</div>
                    <div className="text-sm font-semibold mt-1">{zh}</div>
                    <div className="text-[11px] text-amber-soft/70">{en}</div>
                    <div className="text-[10px] text-stone-400 mt-0.5 hidden sm:block">{sub}</div>
                  </button>
                ))}
              </div>
            </div>
            <div className="lg:col-span-3 card p-5">
              <div className="flex items-center justify-between mb-3">
                <div>
                  <div className="font-serif text-lg font-semibold">🎵 Music</div>
                  <div className="text-xs text-amber-soft/70">tap one — the film is re-made in a few seconds</div>
                </div>
              </div>
              <MusicPicker compact tracks={tracks} busy={remix}
                value={(music || film.music_choice || 'auto')}
                autoLabel={`Match mood${story?.mood ? ` (${story.mood})` : ''}`}
                onChange={(v) => rerender({ music: v })} />
            </div>
          </div>
        )}

        {step === 'done' && (
          <div className="flex flex-wrap gap-3 justify-center mt-10 stagger">
            <Link to="/new" className="btn-primary">✨ Another memory</Link>
            <Link to={`/wall?open=${memoryId}`} className="btn-secondary">🏮 See it on the wall</Link>
            <a href={film?.tile_url} download={`${story?.title_native || 'memory'}.mp4`} className="btn-secondary">⬇ Download film</a>
            <Link to={`/card/${memoryId}`} className="btn-secondary">🖨 Memory card</Link>
          </div>
        )}
      </div>
    </div>
  );
}
