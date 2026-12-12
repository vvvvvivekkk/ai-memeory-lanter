// Family TV mode: plays every memory film one after another, full screen,
// with a soft cross-fade and a title card between films. Made for family
// gatherings, birthdays, and care-home common rooms.
import { useEffect, useRef, useState } from 'react';
import Lantern from './Lantern';

export default function FamilyTV({ tiles, onClose }) {
  const films = tiles.filter((t) => t.tile_url);
  const [i, setI] = useState(0);
  const [intro, setIntro] = useState(true);
  const video = useRef(null);
  const t = films[i];

  useEffect(() => {
    const onKey = (e) => {
      if (e.key === 'Escape') onClose();
      if (e.key === 'ArrowRight') next();
      if (e.key === 'ArrowLeft') setI((x) => Math.max(0, x - 1));
    };
    window.addEventListener('keydown', onKey);
    document.documentElement.requestFullscreen?.().catch(() => {});
    return () => {
      window.removeEventListener('keydown', onKey);
      if (document.fullscreenElement) document.exitFullscreen?.().catch(() => {});
    };
  }, []);

  // short title card before each film
  useEffect(() => {
    setIntro(true);
    const id = setTimeout(() => { setIntro(false); video.current?.play().catch(() => {}); }, 2600);
    return () => clearTimeout(id);
  }, [i]);

  const next = () => setI((x) => (x + 1) % films.length);

  if (!films.length) return null;
  return (
    <div className="fixed inset-0 z-[70] bg-black text-white">
      {/* the film */}
      <video key={t.memory_id} ref={video} src={t.tile_url} playsInline
        onEnded={next}
        className={`absolute inset-0 w-full h-full object-contain transition-all duration-1000 ${intro ? 'opacity-0 scale-105' : 'opacity-100 scale-100'}`} />
      {/* intro card */}
      <div className={`absolute inset-0 flex flex-col items-center justify-center transition-opacity duration-1000 ${intro ? 'opacity-100' : 'opacity-0 pointer-events-none'}`}>
        <img src={t.photo_url} alt="" className="absolute inset-0 w-full h-full object-cover blur-2xl opacity-40 scale-110" />
        <div className="relative text-center pop-in" key={`i${i}`}>
          <div className="flex justify-center mb-6 lantern-sway"><Lantern size={80} /></div>
          <div className="text-orange-300 tracking-[0.3em] text-sm">MEMORY {i + 1} / {films.length}</div>
          <div className="font-serif text-6xl font-bold mt-3">{t.title_native || t.title}</div>
          <div className="text-2xl text-orange-200 italic mt-2">{t.title}</div>
          <div className="text-lg text-white/70 mt-4">{[t.year, t.place, t.people].filter(Boolean).join(' · ')}</div>
        </div>
      </div>
      {/* controls */}
      <div className="absolute top-4 right-4 flex gap-2 opacity-40 hover:opacity-100 transition-opacity">
        <button onClick={next} className="bg-white/15 hover:bg-white/25 rounded-full px-4 py-2 text-sm">Next ▶</button>
        <button onClick={onClose} className="bg-white/15 hover:bg-white/25 rounded-full px-4 py-2 text-sm">✕ Close</button>
      </div>
      <div className="absolute bottom-4 left-1/2 -translate-x-1/2 flex gap-1.5">
        {films.map((_, k) => <span key={k} className={`h-1.5 rounded-full transition-all ${k === i ? 'w-8 bg-orange-400' : 'w-1.5 bg-white/40'}`} />)}
      </div>
    </div>
  );
}
