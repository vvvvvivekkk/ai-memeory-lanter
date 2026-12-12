// Small badge showing which AI model did a step and how long it took.
const ICONS = { whisper: '🎙️', gemini: '✨', ollama: '🦙', typed: '⌨️', ffmpeg: '🎬', tts: '🔊', music: '🎵' };

export default function ModelChip({ provider, model, ms, extra }) {
  if (!provider) return null;
  const icon = ICONS[provider] || '🏮';
  const offline = ['question bank', 'sample story', "elder's own words", 'sample', 'none'].includes(provider);
  return (
    <span
      className={`inline-flex items-center gap-1.5 text-[11px] px-2.5 py-1 rounded-full border ${
        offline ? 'border-amber-lantern/40 text-amber-soft/70' : 'border-emerald-400/50 text-emerald-700 bg-emerald-50'
      }`}
    >
      <span>{icon}</span>
      <span className="font-semibold">{provider}</span>
      {model && <span className="opacity-80">{model}</span>}
      {extra && <span className="opacity-70">· {extra}</span>}
      {ms > 0 && <span className="opacity-60">· {(ms / 1000).toFixed(1)}s</span>}
    </span>
  );
}
