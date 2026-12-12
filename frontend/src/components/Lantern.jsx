// Reusable drawn lantern SVG — the project's mascot.
export default function Lantern({ size = 80, glow = true }) {
  return (
    <svg
      width={size}
      height={size * 1.2}
      viewBox="0 0 100 120"
      xmlns="http://www.w3.org/2000/svg"
      className={glow ? 'drop-shadow-[0_0_20px_rgba(245,158,11,0.6)]' : ''}
    >
      {/* Handle */}
      <rect x="40" y="2" width="20" height="5" fill="#F59E0B" />
      {/* Outer body (rose) */}
      <ellipse cx="50" cy="55" rx="40" ry="48" fill="#E11D48" stroke="#F59E0B" strokeWidth="2" />
      {/* Inner amber body */}
      <ellipse cx="50" cy="55" rx="28" ry="34" fill="#F59E0B" />
      {/* Glow core */}
      <ellipse cx="50" cy="55" rx="15" ry="18" fill="#FDE68A" />
      {/* Horizontal bands */}
      <rect x="10" y="38" width="80" height="3" fill="#0F0D2E" />
      <rect x="10" y="72" width="80" height="3" fill="#0F0D2E" />
      {/* Tassel */}
      <rect x="48" y="104" width="4" height="12" fill="#E11D48" />
    </svg>
  );
}
