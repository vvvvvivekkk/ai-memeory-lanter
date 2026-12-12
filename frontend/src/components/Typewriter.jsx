// Reveals text character by character, like the AI is writing it live.
import { useEffect, useState } from 'react';

export default function Typewriter({ text = '', speed = 35, onDone, className = '' }) {
  const [n, setN] = useState(0);

  useEffect(() => {
    setN(0);
    if (!text) return;
    const id = setInterval(() => {
      setN((v) => {
        if (v >= text.length) {
          clearInterval(id);
          onDone?.();
          return v;
        }
        return v + 1;
      });
    }, speed);
    return () => clearInterval(id);
  }, [text, speed]);

  return (
    <span className={className}>
      {text.slice(0, n)}
      {n < text.length && <span className="inline-block w-2 h-5 bg-amber-lantern ml-0.5 align-middle animate-pulse" />}
    </span>
  );
}
