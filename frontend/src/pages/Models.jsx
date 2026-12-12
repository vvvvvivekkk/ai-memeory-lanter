// See, choose, download and test every AI model the project uses.
import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { getModels, loadWhisper, pullModel, saveSettings, testModel, ttsUrl } from '../lib/api';
import { speak } from '../lib/recorder';
import MusicPicker from '../components/MusicPicker';

function Card({ icon, title, subtitle, status, children }) {
  return (
    <div className="rounded-2xl border border-amber-lantern/40 bg-indigo-deep/70 p-5 lantern-glow">
      <div className="flex items-start gap-3 mb-4">
        <div className="text-3xl">{icon}</div>
        <div className="flex-1">
          <div className="font-serif text-xl">{title}</div>
          <div className="text-xs text-amber-soft/70">{subtitle}</div>
        </div>
        {status}
      </div>
      {children}
    </div>
  );
}

function Dot({ ok, label }) {
  return (
    <span className={`text-xs px-2.5 py-1 rounded-full border whitespace-nowrap ${ok ? 'border-emerald-400/60 text-emerald-700' : 'border-amber-lantern/50 text-amber-soft'}`}>
      {ok ? '● ' : '○ '}{label}
    </span>
  );
}

export default function Models() {
  const [m, setM] = useState(null);
  const [key, setKey] = useState('');
  const [msg, setMsg] = useState('');
  const [test, setTest] = useState(null);
  const [testing, setTesting] = useState(false);
  const [pull, setPull] = useState(null); // {model, pct, status}
  const [custom, setCustom] = useState('');
  const [wLoad, setWLoad] = useState(null);

  const refresh = () => getModels().then(setM).catch(() => setMsg('Backend offline — start run.bat'));
  useEffect(() => { refresh(); }, []);

  const save = async (patch, note) => {
    const r = await saveSettings(patch);
    setM(r);
    setMsg(note || 'Saved ✓');
    setTimeout(() => setMsg(''), 2500);
  };

  const runTest = async () => {
    setTesting(true);
    setTest(null);
    try { setTest(await testModel()); } catch (e) { setTest({ ok: false, error: e.message }); }
    setTesting(false);
  };

  const download = async (model) => {
    setPull({ model, pct: 0, status: 'starting…' });
    try {
      await pullModel(model, (p) => {
        const pct = p.total ? Math.round((p.completed / p.total) * 100) : null;
        setPull((x) => ({ ...x, status: p.status, pct: pct ?? x?.pct ?? 0 }));
      });
      setPull({ model, pct: 100, status: 'downloaded ✓' });
      await save({ llm_provider: 'ollama', ollama_model: model }, `Now using ${model} ✓`);
    } catch (e) {
      setPull({ model, pct: 0, status: e.message, error: true });
    }
  };

  if (!m) return <div className="min-h-screen bg-indigo-deep text-amber-soft flex items-center justify-center">{msg || 'Loading models…'}</div>;

  const a = m.active_llm;
  const s = m.settings;

  return (
    <div className="min-h-screen bg-gradient-to-b from-indigo-deep to-indigo-lantern text-cream px-5 py-6">
      <div className="max-w-5xl mx-auto">
        <div className="flex items-center justify-between mb-6">
          <Link to="/" className="text-amber-soft text-sm">← Home</Link>
          {msg && <div className="text-sm text-emerald-600 bubble-in">{msg}</div>}
        </div>
        <h1 className="font-serif text-4xl mb-1">AI Models</h1>
        <p className="text-amber-soft/80 mb-6">Everything runs on this laptop except Gemini (optional, free key).</p>

        {/* active pipeline */}
        <div className="rounded-2xl border-2 border-amber-lantern bg-amber-lantern/10 p-5 mb-6">
          <div className="text-xs font-bold tracking-widest text-amber-lantern mb-3">ACTIVE PIPELINE</div>
          <div className="flex flex-wrap items-center gap-2 text-sm">
            <span className="px-3 py-2 rounded-xl bg-indigo-deep border border-amber-lantern/40">📷 OpenCV · photo restore</span>→
            <span className="px-3 py-2 rounded-xl bg-indigo-deep border border-amber-lantern/40">🎙️ Whisper {m.whisper.selected}{m.whisper.mode !== 'real' && ' (sample)'}</span>→
            <span className={`px-3 py-2 rounded-xl bg-indigo-deep border ${a.provider === 'none' ? 'border-rose-lantern' : 'border-emerald-400/60'}`}>
              {a.provider === 'gemini' ? '✨' : a.provider === 'ollama' ? '🦙' : '⚠️'} {a.provider === 'none' ? 'No story AI' : `${a.provider} · ${a.model}`}{a.vision && ' · 👁️ vision'}
            </span>→
            <span className="px-3 py-2 rounded-xl bg-indigo-deep border border-amber-lantern/40">🔊 {m.tts.available ? 'Neural voice' : 'Browser voice'}</span>→
            <span className="px-3 py-2 rounded-xl bg-indigo-deep border border-amber-lantern/40">🎬 FFmpeg film</span>
          </div>
          {a.provider === 'none' && (
            <div className="mt-3 text-sm text-amber-soft">
              ⚠️ No story AI connected yet — Lantern will use a built-in question list and the elder's own words.
              Add a free Gemini key or download an Ollama model below.
            </div>
          )}
          <div className="mt-4 flex flex-wrap gap-2 items-center">
            <button onClick={runTest} disabled={testing} className="btn-primary !py-2 !px-4 text-sm disabled:opacity-50">
              {testing ? 'Asking the AI…' : '⚡ Test the story AI'}
            </button>
            {test && (
              <span className={`text-sm ${test.ok ? 'text-emerald-600' : 'text-rose-600'} bubble-in`}>
                {test.ok ? `“${test.reply}” — ${test.provider} ${test.model} in ${(test.ms / 1000).toFixed(1)}s` : `✗ ${test.error || 'no AI connected'}`}
              </span>
            )}
          </div>
        </div>

        {/* provider choice */}
        <div className="flex flex-wrap gap-2 mb-6">
          {[['auto', 'Auto (best available)'], ['gemini', '✨ Gemini'], ['ollama', '🦙 Ollama (offline)'], ['none', 'No LLM']].map(([v, l]) => (
            <button key={v} onClick={() => save({ llm_provider: v })}
              className={`px-4 py-2 rounded-xl border text-sm ${s.llm_provider === v ? 'bg-amber-lantern text-indigo-deep border-amber-lantern font-bold' : 'border-amber-lantern/40 text-amber-soft'}`}>
              {l}
            </button>
          ))}
        </div>

        <div className="grid lg:grid-cols-2 gap-5">
          {/* Gemini */}
          <Card icon="✨" title="Google Gemini" subtitle="Cloud · sees the photo · best Chinese & Taiwanese · free key"
            status={<Dot ok={m.gemini.configured} label={m.gemini.configured ? 'key saved' : 'no key'} />}>
            <div className="flex gap-2">
              <input value={key} onChange={(e) => setKey(e.target.value)} type="password"
                placeholder={s.gemini_api_key ? `saved: ${s.gemini_api_key}` : 'Paste API key (AIza…)'}
                className="flex-1 bg-indigo-lantern border border-amber-lantern/40 rounded-xl px-3 py-2 text-sm outline-none focus:border-amber-lantern" />
              <button onClick={() => { save({ gemini_api_key: key, llm_provider: 'gemini' }, 'Gemini key saved ✓'); setKey(''); }}
                disabled={!key} className="btn-primary !py-2 !px-4 text-sm disabled:opacity-40">Save</button>
            </div>
            <a href="https://aistudio.google.com/apikey" target="_blank" rel="noreferrer" className="text-xs text-amber-soft underline mt-2 inline-block">
              Get a free key at aistudio.google.com/apikey →
            </a>
            <div className="mt-3 flex items-center gap-2 text-sm">
              <span className="text-amber-soft/70">Model</span>
              <select value={s.gemini_model} onChange={(e) => save({ gemini_model: e.target.value })}
                className="bg-indigo-lantern border border-amber-lantern/40 rounded-lg px-2 py-1">
                {m.gemini.models.map((g) => <option key={g}>{g}</option>)}
              </select>
            </div>
          </Card>

          {/* Ollama */}
          <Card icon="🦙" title="Ollama — local AI" subtitle="Runs on this laptop's GPU · works with no internet"
            status={<Dot ok={m.ollama.running} label={m.ollama.running ? 'running' : 'not running'} />}>
            {!m.ollama.running ? (
              <div className="text-sm text-amber-soft/90 space-y-1">
                <div>Ollama isn't running. Double-click <b>install_ollama.bat</b> in the project folder (one time, ~3 GB), then restart <b>run.bat</b>. Or install from <a className="underline" href="https://ollama.com/download" target="_blank" rel="noreferrer">ollama.com/download</a>.</div>
                <button onClick={refresh} className="btn-secondary !py-1.5 !px-3 text-xs mt-2">↻ Refresh</button>
              </div>
            ) : (
              <>
                <div className="text-xs text-amber-soft/70 mb-2">Installed on this laptop</div>
                {m.ollama.models.length === 0 && <div className="text-sm text-amber-soft/80 mb-2">No models yet — download one below.</div>}
                <div className="space-y-1.5 mb-4">
                  {m.ollama.models.map((om) => (
                    <div key={om.name} className="flex items-center gap-2 text-sm">
                      <span className="flex-1">{om.name} <span className="text-amber-soft/60 text-xs">{om.params} · {om.size_gb} GB {om.vision && '· 👁️ vision'}</span></span>
                      {s.ollama_model === om.name && s.llm_provider !== 'gemini'
                        ? <span className="text-xs text-emerald-600">in use</span>
                        : <button onClick={() => save({ llm_provider: 'ollama', ollama_model: om.name }, `Now using ${om.name} ✓`)} className="text-xs btn-secondary !py-1 !px-2.5">Use</button>}
                    </div>
                  ))}
                </div>
                <div className="text-xs text-amber-soft/70 mb-2">Download</div>
                <div className="space-y-1.5">
                  {m.ollama.suggested.map((sm) => (
                    <div key={sm.name} className="flex items-center gap-2 text-sm">
                      <span className="flex-1">{sm.name} <span className="text-amber-soft/60 text-xs">{sm.size} — {sm.note}</span></span>
                      <button onClick={() => download(sm.name)} disabled={!!pull && pull.pct < 100 && !pull.error}
                        className="text-xs btn-secondary !py-1 !px-2.5 disabled:opacity-40">⬇</button>
                    </div>
                  ))}
                  <div className="flex gap-2 mt-2">
                    <input value={custom} onChange={(e) => setCustom(e.target.value)} placeholder="any model, e.g. llama3.2:3b"
                      className="flex-1 bg-indigo-lantern border border-amber-lantern/40 rounded-lg px-2 py-1 text-sm outline-none" />
                    <button onClick={() => custom && download(custom)} className="text-xs btn-secondary !py-1 !px-3">⬇</button>
                  </div>
                </div>
                {pull && (
                  <div className="mt-3">
                    <div className="text-xs mb-1">{pull.model}: <span className={pull.error ? 'text-rose-600' : 'text-amber-soft'}>{pull.status}</span></div>
                    <div className="h-2 rounded-full bg-amber-lantern/20 overflow-hidden">
                      <div className="h-full bg-amber-lantern transition-all" style={{ width: `${pull.pct}%` }} />
                    </div>
                  </div>
                )}
              </>
            )}
          </Card>

          {/* Whisper */}
          <Card icon="🎙️" title="Whisper — speech to text" subtitle="OpenAI Whisper (faster-whisper) · runs locally"
            status={<Dot ok={m.whisper.mode === 'real'} label={m.whisper.loaded ? `loaded on ${m.whisper.device}` : m.whisper.mode === 'real' ? 'ready' : 'sample mode'} />}>
            <div className="space-y-1.5">
              {m.whisper.sizes.map((w) => (
                <label key={w.name} className="flex items-center gap-2 text-sm cursor-pointer">
                  <input type="radio" name="whisper" checked={m.whisper.selected === w.name}
                    onChange={() => save({ whisper_model: w.name }, `Whisper ${w.name} selected — it loads on first use`)} className="accent-amber-500" />
                  <span className="flex-1">{w.name} <span className="text-amber-soft/60 text-xs">{w.size} — {w.note}</span></span>
                </label>
              ))}
            </div>
            <button onClick={async () => { setWLoad({ busy: true }); const r = await loadWhisper(); setWLoad(r); refresh(); }}
              className="btn-secondary !py-1.5 !px-3 text-xs mt-3">{wLoad?.busy ? 'Loading… (first time downloads it)' : '⬇ Load / download now'}</button>
            {wLoad && !wLoad.busy && (
              <div className={`text-xs mt-2 ${wLoad.ok ? 'text-emerald-600' : 'text-rose-600'}`}>
                {wLoad.ok ? `✓ ${wLoad.model} ready on ${wLoad.device} (${(wLoad.ms / 1000).toFixed(1)}s)` : wLoad.error}
              </div>
            )}
          </Card>

          {/* Voice + session */}
          <Card icon="🔊" title="Lantern's voice & film" subtitle="Microsoft neural voices (edge-tts) · free, needs internet"
            status={<Dot ok={m.tts.available} label={m.tts.available ? 'neural voice' : 'browser voice'} />}>
            <div className="flex gap-2 items-center text-sm">
              <select value={s.tts_voice} onChange={(e) => save({ tts_voice: e.target.value })}
                className="flex-1 bg-indigo-lantern border border-amber-lantern/40 rounded-lg px-2 py-1.5">
                {Object.entries(m.tts.voices).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
              </select>
              <button onClick={async () => {
                const t = '您好，我是燈籠。我們一起來看看這張老照片吧。';
                try { const r = await ttsUrl(t); speak(t, r.audio_url); } catch { speak(t); }
              }} className="btn-secondary !py-1.5 !px-3 text-xs">▶ Preview</button>
            </div>
            <label className="flex items-center gap-2 text-sm mt-4 cursor-pointer">
              <input type="checkbox" checked={!!s.narration} onChange={(e) => save({ narration: e.target.checked })} className="accent-amber-500" />
              AI narrator reads the story at the end of the film
            </label>
            <div className="flex items-center gap-2 text-sm mt-3">
              Questions per session
              <select value={s.max_questions} onChange={(e) => save({ max_questions: Number(e.target.value) })}
                className="bg-indigo-lantern border border-amber-lantern/40 rounded-lg px-2 py-1">
                {[1, 2, 3, 4, 5].map((n) => <option key={n}>{n}</option>)}
              </select>
            </div>
          </Card>

          {/* Film look */}
          <Card icon="🎞️" title="Film style" subtitle="Moving camera · soft transitions · ending card — choose the look"
            status={<Dot ok label={m.film?.look || 'warm'} />}>
            <div className="grid grid-cols-3 gap-2">
              {[['warm', '🌇', '溫暖 Warm', 'soft golden film'], ['sepia', '📜', '懷舊 Old photo', 'brown + grain'], ['clean', '✨', '清晰 Clean', 'true colours']].map(([id, icon, name, sub]) => (
                <button key={id} onClick={() => save({ film_look: id }, 'Film style saved ✓')}
                  className={`rounded-xl border-2 p-3 text-center transition-all ${m.film?.look === id ? 'border-orange-500 bg-orange-50 shadow-md' : 'border-orange-100 hover:border-orange-300'}`}>
                  <div className="text-2xl">{icon}</div>
                  <div className="text-sm font-semibold mt-1">{name}</div>
                  <div className="text-[11px] text-stone-500">{sub}</div>
                </button>
              ))}
            </div>
          </Card>

          {/* Music */}
          <Card icon="🎵" title="Nostalgic music" subtitle="Composed on this laptop · free, no copyright · or add the family's own songs"
            status={<Dot ok={m.music?.tracks?.some((t) => t.ready)} label={`${m.music?.tracks?.length || 0} tracks`} />}>
            <div className="text-xs text-amber-soft/70 mb-3">Default music for every memory film (you can still change it on each film):</div>
            <MusicPicker tracks={m.music?.tracks || []} value={m.music?.choice || 'auto'}
              onChange={(v) => save({ music: v }, 'Music saved ✓')} />
            <div className="flex items-center gap-3 text-sm mt-4">
              Music volume
              <input type="range" min="0.04" max="0.4" step="0.02" defaultValue={m.music?.volume ?? 0.16}
                onMouseUp={(e) => save({ music_volume: Number(e.target.value) })}
                onTouchEnd={(e) => save({ music_volume: Number(e.target.value) })}
                className="flex-1 accent-amber-500" />
              <span className="text-xs text-amber-soft/70 w-20">{Math.round((m.music?.volume ?? 0.16) * 100)}% under voices</span>
            </div>
            <div className="text-xs text-amber-soft/60 mt-3">
              💡 Real-life tip: music the grandparent loved when young brings memories back strongest. Put any .mp3
              (e.g. an old Teresa Teng or Taiwanese song you own) into <code>backend/storage/music/</code> and it appears here.
            </div>
          </Card>
        </div>
      </div>
    </div>
  );
}
