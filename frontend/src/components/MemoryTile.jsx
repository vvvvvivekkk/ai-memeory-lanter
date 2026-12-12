// One memory on the Lantern Wall. Hover (or touch) and the film starts playing silently as a preview.
import { useRef, useState } from 'react';

const MOOD = { joyful: '☀️', nostalgic: '🌅', peaceful: '🍃', bittersweet: '🌧️', proud: '🏅' };

export default function MemoryTile({ tile, onPlay }) {
  const [imgError, setImgError] = useState(false);
  const [hover, setHover] = useState(false);
  const vid = useRef(null);
  const thumb = tile.thumbnail_url || tile.photo_url;
  const film = tile.tile_url;

  const enter = () => {
    setHover(true);
    if (vid.current) { vid.current.currentTime = 4.5; vid.current.play().catch(() => {}); }
  };
  const leave = () => { setHover(false); vid.current?.pause(); };

  return (
    <button onClick={() => onPlay(tile)} onMouseEnter={enter} onMouseLeave={leave}
      className="group block w-full text-left card card-hover overflow-hidden">
      <div className="relative aspect-[4/3] overflow-hidden bg-orange-50">
        {thumb && !imgError ? (
          <img src={thumb} alt={tile.title || 'Memory'} onError={() => setImgError(true)}
            className="w-full h-full object-cover transition-transform duration-700 group-hover:scale-110" />
        ) : (
          <div className="w-full h-full bg-gradient-to-br from-orange-200 to-amber-100 flex items-center justify-center text-6xl">🏮</div>
        )}
        {film && (
          <video ref={vid} src={film} muted playsInline loop preload="none"
            className={`absolute inset-0 w-full h-full object-cover transition-opacity duration-500 ${hover ? 'opacity-100' : 'opacity-0'}`} />
        )}
        <div className="absolute inset-0 bg-gradient-to-t from-black/50 via-transparent to-transparent" />
        {film && (
          <div className={`absolute inset-0 flex items-center justify-center transition-all duration-300 ${hover ? 'opacity-0 scale-75' : 'opacity-100'}`}>
            <div className="w-12 h-12 bg-white/90 rounded-full flex items-center justify-center shadow-xl">
              <svg className="w-6 h-6 text-orange-500 ml-0.5" fill="currentColor" viewBox="0 0 24 24"><path d="M8 5v14l11-7z" /></svg>
            </div>
          </div>
        )}
        {tile.mood && <div className="absolute top-2 left-2 bg-white/90 rounded-full px-2 py-0.5 text-xs shadow">{MOOD[tile.mood] || '🏮'} {tile.mood}</div>}
        {tile.status !== 'ready' && (
          <div className="absolute top-2 right-2 bg-orange-500 text-white text-[11px] px-2 py-0.5 rounded-full shadow">
            {tile.status === 'talking' ? 'unfinished' : tile.status}
          </div>
        )}
        {film && tile.duration_seconds > 0 && (
          <div className="absolute bottom-2 right-2 bg-black/60 text-white text-[11px] px-2 py-0.5 rounded">
            {Math.floor(tile.duration_seconds / 60)}:{String(Math.round(tile.duration_seconds % 60)).padStart(2, '0')}
          </div>
        )}
      </div>
      <div className="p-3.5">
        <div className="font-serif font-semibold text-lg leading-tight line-clamp-1">{tile.title_native || tile.title || 'Untitled memory'}</div>
        <div className="text-xs text-stone-500 mt-1 line-clamp-1">
          {[tile.year, tile.place, tile.people].filter(Boolean).join(' · ') || new Date(tile.created_at).toLocaleDateString()}
        </div>
      </div>
    </button>
  );
}
