// "Weaving your memory" loading page — runs /story then /render, then goes to the wall.
import { useEffect, useState } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { generateStory, renderTile } from '../lib/api';
import Lantern from '../components/Lantern';

const STEPS = [
  { key: 'story', label: 'Weaving the story...' },
  { key: 'render', label: 'Lighting the lantern...' },
];

export default function Weaving() {
  const { memoryId } = useParams();
  const navigate = useNavigate();
  const [stepIdx, setStepIdx] = useState(0);
  const [err, setErr] = useState('');

  useEffect(() => {
    let cancelled = false;

    (async () => {
      try {
        // Step 1 — story
        setStepIdx(0);
        await generateStory({ memoryId });
        if (cancelled) return;

        // Step 2 — render video
        setStepIdx(1);
        await renderTile({ memoryId });
        if (cancelled) return;

        // Done — go to the wall
        navigate(`/wall?new=${memoryId}`);
      } catch (e) {
        if (!cancelled) setErr(e.message || 'Something went wrong');
      }
    })();

    return () => { cancelled = true; };
  }, [memoryId, navigate]);

  return (
    <div className="min-h-screen bg-gradient-to-b from-indigo-deep to-indigo-lantern flex flex-col items-center justify-center p-6">
      <div className="lantern-pulse mb-8">
        <Lantern size={140} />
      </div>

      <h1 className="font-serif text-3xl text-cream mb-8">Weaving your memory</h1>

      <div className="w-full max-w-md space-y-3">
        {STEPS.map((s, i) => (
          <div
            key={s.key}
            className={`
              flex items-center gap-3 p-3 rounded-xl border
              ${i < stepIdx ? 'border-amber-lantern/50 text-amber-soft/60' : ''}
              ${i === stepIdx ? 'border-amber-lantern bg-amber-lantern/10 text-cream' : ''}
              ${i > stepIdx ? 'border-amber-lantern/20 text-amber-soft/40' : ''}
            `}
          >
            {i < stepIdx && <span className="text-green-400">✓</span>}
            {i === stepIdx && (
              <div className="w-5 h-5 border-2 border-amber-lantern border-t-transparent rounded-full animate-spin" />
            )}
            {i > stepIdx && <span className="text-amber-soft/40">○</span>}
            <span>{s.label}</span>
          </div>
        ))}
      </div>

      {err && (
        <div className="mt-8 bg-rose-lantern/20 border-2 border-rose-lantern text-cream px-4 py-3 rounded-xl max-w-md text-sm">
          {err}
          <button onClick={() => navigate('/wall')} className="block mt-3 text-amber-soft underline">
            Back to the wall anyway →
          </button>
        </div>
      )}
    </div>
  );
}
