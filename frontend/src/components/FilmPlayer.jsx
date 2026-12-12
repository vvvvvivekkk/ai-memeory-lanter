// Cinema-style player for memory films:
//  - the film "opens like a curtain" when it first appears
//  - a soft glow of the photo breathes behind it while it plays (ambient mode)
//  - chapter markers (Title · Their voice · Story · End) you can click to jump
//  - Theater mode: dims the page and makes the film big
import { useEffect, useRef, useState } from 'react';

const NAMES = {
  title: ['🏮', 'Title', '片頭'],
  voice: ['🎙️', 'Their voice', '親口說'],
  narration: ['📖', 'The story', '故事'],
  story: ['📖', 'The story', '故事'],
  end: ['🌅', 'Forever', '片尾'],
};

export default function FilmPlayer({ src, poster, chapters = [], autoPlay = true, onEnded, className = '' }) {
  const video = useRef(null);
  const [playing, setPlaying] = useState(false);
  const [time, setTime] = useState(0);
  const [dur, setDur] = useState(0);
  const [theater, setTheater] = useState(false);

  useEffect(() => {
    if (!theater) return;
    const onKey = (e) => e.key === 'Escape' && setTheater(false);
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [theater]);

  const current = chapters.reduce((acc, c, i) => (time >= c.start - 0.05 ? i : acc), 0);
  const seek = (t) => { if (video.current) { video.current.currentTime = t; video.current.play(); } };

  const player = (
    <div className={`relative ${theater ? 'w-full max-w-6xl' : ''}`}>
      {poster && <img src={poster} alt="" aria-hidden className={`ambient rounded-3xl ${playing ? 'playing' : ''}`} style={{ objectFit: 'cover', width: '112%', height: '112%' }} />}
      <div className="relative z-10 film-reveal rounded-[18px] overflow-hidden bg-black shadow-2xl ring-1 ring-orange-200/40">
        <video
          key={src}
          ref={video}
          src={src}
          poster={poster}
          controls
          autoPlay={autoPlay}
          playsInline
          className="w-full aspect-video bg-black"
          onPlay={() => setPlaying(true)}
          onPause={() => setPlaying(false)}
          onEnded={() => { setPlaying(false); onEnded?.(); }}
          onTimeUpdate={(e) => setTime(e.currentTarget.currentTime)}
          onLoadedMetadata={(e) => setDur(e.currentTarget.duration)}
        />
      </div>

      {chapters.length > 0 && dur > 0 && (
        <div className="relative z-10 mt-3">
          {/* progress rail with chapter segments */}
          <div className="flex gap-1 h-1.5">
            {chapters.map((c, i) => {
              const end = chapters[i + 1]?.start ?? dur;
              const w = Math.max(((end - c.start) / dur) * 100, 4);
              const fill = time >= end ? 100 : time <= c.start ? 0 : ((time - c.start) / (end - c.start)) * 100;
              return (
                <div key={i} style={{ width: `${w}%` }} className="rounded-full bg-orange-100 overflow-hidden">
                  <div className="h-full bg-gradient-to-r from-orange-400 to-orange-600 transition-[width] duration-200" style={{ width: `${fill}%` }} />
                </div>
              );
            })}
          </div>
          <div className="flex flex-wrap gap-1.5 mt-2.5">
            {chapters.map((c, i) => {
              const [icon, en, zh] = NAMES[c.name] || ['🎞️', c.name, ''];
              const on = i === current && (playing || time > 0);
              return (
                <button key={i} onClick={() => seek(c.start)}
                  className={`text-xs px-3 py-1.5 rounded-full border transition-all ${on ? 'bg-orange-500 text-white border-orange-500 shadow-md scale-105' : 'bg-white border-orange-200 text-orange-800 hover:border-orange-400'}`}>
                  {icon} {zh} <span className="opacity-70">{en}</span>
                </button>
              );
            })}
            <span className="flex-1" />
            {playing && <span className="eq self-center mr-1" aria-label="playing"><i /><i /><i /><i /></span>}
            <button onClick={() => setTheater((t) => !t)}
              className="text-xs px-3 py-1.5 rounded-full border border-orange-200 bg-white text-orange-800 hover:border-orange-400">
              {theater ? '✕ Exit theater' : '⛶ Theater'}
            </button>
          </div>
        </div>
      )}
    </div>
  );

  // Same element tree in both modes, so the video keeps playing when theater mode toggles.
  return (
    <div className={theater ? 'fixed inset-0 z-[60] bg-[#120a05]/95 backdrop-blur-md flex items-center justify-center p-6 fade-in' : className}
      onClick={() => theater && setTheater(false)}>
      <div className={theater ? 'w-full flex justify-center pop-in [&_button]:!bg-white/10 [&_button]:!text-orange-100 [&_button]:!border-white/20' : ''}
        onClick={(e) => theater && e.stopPropagation()}>
        {player}
      </div>
    </div>
  );
}
