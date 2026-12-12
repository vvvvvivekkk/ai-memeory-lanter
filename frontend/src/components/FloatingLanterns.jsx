// Soft glowing lanterns drifting up the background (pure CSS animation).
const LANTERNS = Array.from({ length: 14 }, (_, i) => ({
  left: (i * 37) % 100,
  size: 14 + ((i * 13) % 22),
  delay: (i * 1.7) % 14,
  duration: 16 + ((i * 7) % 14),
  opacity: 0.25 + ((i * 11) % 40) / 100,
}));

export default function FloatingLanterns() {
  return (
    <div className="pointer-events-none fixed inset-0 overflow-hidden -z-0" aria-hidden>
      {LANTERNS.map((l, i) => (
        <span
          key={i}
          className="floating-lantern"
          style={{
            left: `${l.left}%`,
            width: l.size,
            height: l.size * 1.25,
            animationDelay: `-${l.delay}s`,
            animationDuration: `${l.duration}s`,
            opacity: l.opacity,
          }}
        />
      ))}
    </div>
  );
}
