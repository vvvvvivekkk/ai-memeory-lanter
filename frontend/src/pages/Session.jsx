// The interactive memory session: Lantern looks at the photo, asks, listens, asks again.
import { useEffect, useRef, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { askQuestion, getMusic, getTile, sendAnswer } from '../lib/api';
import { AudioRecorder, speak, stopVoice } from '../lib/recorder';
import Waveform from '../components/Waveform';
import ModelChip from '../components/ModelChip';
import Typewriter from '../components/Typewriter';
import Lantern from '../components/Lantern';

export default function Session() {
  const { memoryId } = useParams();
  const navigate = useNavigate();
  const [memory, setMemory] = useState(null);
  const [messages, setMessages] = useState([]); // {role:'ai'|'elder'|'note', text, en, chip}
  const [phase, setPhase] = useState('thinking'); // thinking | ready | recording | listening
  const [answered, setAnswered] = useState(0);
  const [maxQ, setMaxQ] = useState(3);
  const [stream, setStream] = useState(null);
  const [elapsed, setElapsed] = useState(0);
  const [typed, setTyped] = useState('');
  const [showType, setShowType] = useState(false);
  const [err, setErr] = useState('');
  const [observation, setObservation] = useState('');
  const [canSee, setCanSee] = useState(true);
  const recorder = useRef(new AudioRecorder());
  const timer = useRef(null);
  const bottom = useRef(null);
  const started = useRef(false);
  const music = useRef(null);
  const [musicOn, setMusicOn] = useState(() => { try { return localStorage.getItem('lantern-music') === '1'; } catch { return false; } });
  const [big, setBig] = useState(() => { try { return localStorage.getItem('lantern-big') === '1'; } catch { return false; } });
  const [musicUrl, setMusicUrl] = useState(null);

  // Soft background music while talking (reminiscence therapy uses music as a memory trigger).
  // It pauses automatically while the mic records, so it never ends up in the answer.
  useEffect(() => {
    if (!musicUrl) return;
    if (!music.current) {
      music.current = new Audio(musicUrl);
      music.current.loop = true;
    }
    const a = music.current;
    if (musicOn && phase !== 'recording') {
      a.volume = phase === 'thinking' ? 0.16 : 0.09;
      a.play().catch(() => {});
    } else {
      a.pause();
    }
  }, [musicOn, phase, musicUrl]);
  useEffect(() => () => music.current?.pause(), []);
  const toggleMusic = () => setMusicOn((v) => { try { localStorage.setItem('lantern-music', v ? '0' : '1'); } catch { /* ignore */ } return !v; });
  const toggleBig = () => setBig((v) => { try { localStorage.setItem('lantern-big', v ? '0' : '1'); } catch { /* ignore */ } return !v; });

  const add = (m) => setMessages((ms) => [...ms, { id: Math.random(), ...m }]);

  const nextQuestion = async () => {
    setPhase('thinking');
    setErr('');
    try {
      const q = await askQuestion(memoryId);
      setMaxQ(q.max_questions);
      setObservation(q.photo_observation || '');
      setCanSee(q.can_see_photo !== false);
      add({
        role: 'ai', text: q.question, en: q.question_en,
        chip: { provider: q.provider, model: q.model, ms: q.ms, extra: q.used_image ? 'looked at photo' : null },
      });
      setPhase('ready');
      await speak(q.question, q.audio_url);
    } catch (e) {
      setErr(e.message);
      setPhase('ready');
    }
  };

  useEffect(() => {
    if (started.current) return;
    started.current = true;
    getTile(memoryId).then(setMemory).catch((e) => setErr(e.message));
    getMusic().then((r) => {
      const pick = r.tracks.find((t) => t.id === r.choice && t.url) || r.tracks.find((t) => t.id === 'harbour_memories' && t.url) || r.tracks.find((t) => t.url);
      if (pick) setMusicUrl(pick.url);
    }).catch(() => {});
    nextQuestion();
    return () => { stopVoice(); recorder.current.cancel(); clearInterval(timer.current); };
  }, [memoryId]);

  useEffect(() => { bottom.current?.scrollIntoView({ behavior: 'smooth' }); }, [messages, phase]);

  // Space bar = start / stop recording (handy for the family member helping)
  useEffect(() => {
    const onKey = (e) => {
      if (e.code !== 'Space' || ['INPUT', 'TEXTAREA', 'BUTTON'].includes(document.activeElement?.tagName)) return;
      e.preventDefault();
      if (phase === 'ready') startRec();
      else if (phase === 'recording') stopRec();
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  });

  const startRec = async () => {
    stopVoice();
    setErr('');
    try {
      const s = await recorder.current.start();
      setStream(s);
      setElapsed(0);
      setPhase('recording');
      timer.current = setInterval(() => setElapsed((e) => e + 1), 1000);
    } catch {
      setErr(window.isSecureContext
        ? 'Microphone blocked — click the 🔒 icon in the address bar and allow the microphone.'
        : 'The microphone only works at http://localhost:8000 on this laptop.');
    }
  };

  const submit = async (payload) => {
    setPhase('listening');
    try {
      const r = await sendAnswer(memoryId, payload);
      add({
        role: 'elder', text: r.transcript,
        chip: { provider: r.provider, model: r.model, ms: r.ms, extra: r.device ? r.device : null },
      });
      setAnswered(r.answered);
      if (r.done) {
        add({ role: 'note', text: 'Thank you for sharing. Let me weave this into a memory… 🏮' });
        setPhase('ready');
        setTimeout(() => navigate(`/weave/${memoryId}`), 1800);
      } else {
        await nextQuestion();
      }
    } catch (e) {
      setErr(e.message);
      setShowType(true);   // let the helper type the answer instead
      setPhase('ready');
    }
  };

  const stopRec = async () => {
    clearInterval(timer.current);
    const blob = await recorder.current.stop();
    setStream(null);
    if (!blob || elapsed < 1) {
      setErr('That was very short — tap the mic and speak for a few seconds.');
      setPhase('ready');
      return;
    }
    submit({ audioBlob: blob });
  };

  const submitTyped = (e) => {
    e.preventDefault();
    if (!typed.trim()) return;
    const t = typed.trim();
    setTyped('');
    setShowType(false);
    submit({ text: t });
  };

  return (
    <div className="min-h-screen bg-indigo-deep text-cream flex flex-col lg:flex-row">
      {/* ---------- photo side ---------- */}
      <div className="relative lg:w-1/2 h-[38vh] lg:h-screen flex items-center justify-center overflow-hidden">
        {memory?.photo_url && (
          <>
            <img src={memory.photo_url} alt="" className="absolute inset-0 w-full h-full object-cover blur-2xl opacity-40 scale-110" />
            <img src={memory.photo_url} alt="memory" className="relative max-w-[90%] max-h-[85%] rounded-xl shadow-2xl border-2 border-amber-lantern/60 photo-breathe" />
          </>
        )}
        <div className="absolute top-3 left-3 right-3 flex justify-between">
          <Link to="/" className="text-amber-soft text-sm bg-indigo-deep/70 px-3 py-1.5 rounded-full">← Home</Link>
          <div className="text-xs bg-indigo-deep/70 px-3 py-1.5 rounded-full text-amber-soft">
            {[memory?.year, memory?.place].filter(Boolean).join(' · ')}
          </div>
        </div>
        {observation ? (
          <div className="absolute bottom-3 left-3 right-3 text-xs bg-white/90 border border-orange-200 rounded-xl px-3 py-2 text-orange-800">
            👁️ <span className="font-semibold">Lantern sees:</span> {observation}
          </div>
        ) : !canSee && (
          <div className="absolute bottom-3 left-3 right-3 text-xs bg-white/90 border border-orange-200 rounded-xl px-3 py-2 text-stone-600">
            📝 This AI model can't look at photos, so Lantern asks the elder to describe it
            {[memory?.year, memory?.place, memory?.people].some(Boolean) && <> and uses your details: <b>{[memory?.year, memory?.place, memory?.people].filter(Boolean).join(' · ')}</b></>}.
          </div>
        )}
      </div>

      {/* ---------- conversation side ---------- */}
      <div className="lg:w-1/2 flex flex-col h-[62vh] lg:h-screen bg-gradient-to-b from-indigo-lantern to-indigo-deep">
        <div className="px-5 pt-4 pb-3 border-b border-amber-lantern/20 flex items-center gap-3">
          <Lantern size={34} />
          <div className="flex-1">
            <div className="font-serif text-xl">Talking with Lantern</div>
            <div className="text-xs text-amber-soft/70">Question {Math.min(answered + 1, maxQ)} of {maxQ}</div>
          </div>
          {musicUrl && (
            <button onClick={toggleMusic} title="Soft background music"
              className={`text-xs px-2.5 py-1 rounded-full border ${musicOn ? 'border-amber-lantern bg-amber-lantern/20 text-amber-soft' : 'border-amber-lantern/30 text-amber-soft/60'}`}>
              {musicOn ? '🎵 on' : '🎵 off'}
            </button>
          )}
          <button onClick={toggleBig} title="Bigger text for elders"
            className={`text-xs px-2.5 py-1 rounded-full border ${big ? 'border-amber-lantern bg-amber-lantern/20 text-amber-soft' : 'border-amber-lantern/30 text-amber-soft/60'}`}>
            A+
          </button>
          <div className="flex gap-1">
            {Array.from({ length: maxQ }).map((_, i) => (
              <span key={i} className={`w-2.5 h-2.5 rounded-full ${i < answered ? 'bg-amber-lantern' : 'bg-amber-lantern/20'}`} />
            ))}
          </div>
        </div>

        <div className="flex-1 overflow-y-auto px-5 py-4 space-y-4">
          {messages.map((m, idx) => (
            <div key={m.id} className={`flex ${m.role === 'elder' ? 'justify-end' : m.role === 'note' ? 'justify-center' : 'justify-start'} bubble-in`}>
              {m.role === 'note' ? (
                <div className="text-amber-soft text-sm italic">{m.text}</div>
              ) : (
                <div className={`max-w-[85%] rounded-2xl px-4 py-3 ${m.role === 'ai'
                  ? 'bg-indigo-deep border border-amber-lantern/50 rounded-tl-sm'
                  : 'bg-amber-lantern text-indigo-deep rounded-tr-sm'}`}>
                  <div className={`${big ? 'text-3xl leading-snug' : 'text-lg leading-relaxed'}`}>
                    {m.role === 'ai' && idx === messages.length - 1 ? <Typewriter text={m.text} speed={45} /> : m.text}
                  </div>
                  {m.en && <div className="text-xs mt-1 opacity-70 italic">{m.en}</div>}
                  {m.role === 'ai' && (
                    <button onClick={() => speak(m.text)} className="text-xs mt-2 text-amber-soft/80 hover:text-amber-soft">🔊 say again</button>
                  )}
                  <div className="mt-2"><ModelChip {...m.chip} /></div>
                </div>
              )}
            </div>
          ))}

          {phase === 'thinking' && (
            <div className="flex items-center gap-2 text-amber-soft/80 text-sm">
              <span className="dot-pulse"><i /><i /><i /></span> Lantern is looking at the photo and thinking…
            </div>
          )}
          {phase === 'listening' && (
            <div className="flex justify-end items-center gap-2 text-amber-soft/80 text-sm">
              <span className="dot-pulse"><i /><i /><i /></span> Whisper is listening to the recording…
            </div>
          )}
          <div ref={bottom} />
        </div>

        {/* ---------- controls ---------- */}
        <div className="px-5 pb-5 pt-3 border-t border-amber-lantern/20">
          {err && <div className="mb-3 text-sm bg-rose-lantern/20 border border-rose-lantern rounded-xl px-3 py-2">{err}</div>}

          {phase === 'recording' ? (
            <div className="flex flex-col items-center gap-2">
              <Waveform stream={stream} height={56} />
              <div className="font-serif text-2xl">{Math.floor(elapsed / 60)}:{String(elapsed % 60).padStart(2, '0')}</div>
              <button onClick={stopRec} className="w-20 h-20 rounded-full bg-white border-4 border-rose-200 flex items-center justify-center shadow-2xl active:scale-95" aria-label="Stop recording">
                <span className="w-8 h-8 bg-rose-lantern rounded-md" />
              </button>
              <div className="text-xs text-amber-soft/70">Tap to finish this answer</div>
            </div>
          ) : (
            <div className="flex items-center gap-4">
              <button
                onClick={startRec}
                disabled={phase !== 'ready'}
                className="w-20 h-20 shrink-0 rounded-full bg-gradient-to-br from-orange-400 to-orange-600 lantern-pulse flex items-center justify-center shadow-2xl active:scale-95 disabled:opacity-40 disabled:animate-none"
                aria-label="Record answer"
              >
                <svg className="w-10 h-10 text-white" fill="currentColor" viewBox="0 0 24 24">
                  <path d="M12 14c1.66 0 3-1.34 3-3V5c0-1.66-1.34-3-3-3S9 3.34 9 5v6c0 1.66 1.34 3 3 3z" />
                  <path d="M17 11c0 2.76-2.24 5-5 5s-5-2.24-5-5H5c0 3.53 2.61 6.43 6 6.92V21h2v-3.08c3.39-.49 6-3.39 6-6.92h-2z" />
                </svg>
              </button>
              <div className="flex-1 space-y-2">
                <div className="text-sm text-amber-soft">
                  {phase === 'ready' ? <>Tap the mic and answer <span className="text-stone-400">(or press Space)</span></> : 'Please wait…'}
                </div>
                <div className="flex flex-wrap gap-2">
                  <button onClick={() => setShowType((v) => !v)} disabled={phase !== 'ready'} className="text-xs btn-secondary !py-1.5 !px-3 disabled:opacity-40">⌨️ Type instead</button>
                  <button onClick={nextQuestion} disabled={phase !== 'ready'} className="text-xs btn-secondary !py-1.5 !px-3 disabled:opacity-40">↻ Different question</button>
                  {answered > 0 && (
                    <button onClick={() => navigate(`/weave/${memoryId}`)} disabled={phase !== 'ready'} className="text-xs btn-primary !py-1.5 !px-3 disabled:opacity-40">✨ Finish & weave memory</button>
                  )}
                </div>
              </div>
            </div>
          )}

          {showType && phase === 'ready' && (
            <form onSubmit={submitTyped} className="mt-3 flex gap-2">
              <input
                autoFocus value={typed} onChange={(e) => setTyped(e.target.value)}
                placeholder="Type the elder's answer…"
                className="flex-1 bg-indigo-deep border-2 border-amber-lantern/40 rounded-xl px-3 py-2 focus:border-amber-lantern outline-none"
              />
              <button className="btn-primary !py-2 !px-4 text-sm">Send</button>
            </form>
          )}
        </div>
      </div>
    </div>
  );
}
