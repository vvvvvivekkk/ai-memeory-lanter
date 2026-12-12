// Full-screen photo + big mic button. Records audio, then posts to /api/transcribe.
import { useEffect, useRef, useState } from 'react';
import { useNavigate, useParams, Link } from 'react-router-dom';
import { getTile, transcribeAudio } from '../lib/api';
import { AudioRecorder, speak } from '../lib/recorder';

export default function Recording() {
  const { memoryId } = useParams();
  const navigate = useNavigate();
  const [tile, setTile] = useState(null);
  const [recording, setRecording] = useState(false);
  const [elapsed, setElapsed] = useState(0);
  const [uploading, setUploading] = useState(false);
  const [err, setErr] = useState('');
  const recorderRef = useRef(new AudioRecorder());
  const timerRef = useRef(null);

  // Load memory details
  useEffect(() => {
    getTile(memoryId).then(setTile).catch((e) => setErr(e.message));
  }, [memoryId]);

  // Gently prompt the elder (in their dialect where the browser has a voice) once the photo shows
  useEffect(() => {
    if (!tile) return;
    const prompts = {
      mandarin: ['請跟我說說這張照片的故事。', 'zh-TW'],
      taiwanese: ['阿母，請你講這張相片的故事。', 'zh-TW'],
      hakka: ['請講這張相片个故事。', 'zh-TW'],
    };
    const [text, lang] = prompts[tile.dialect] || prompts.mandarin;
    const t = setTimeout(() => speak(text, lang), 800);
    return () => { clearTimeout(t); window.speechSynthesis?.cancel(); };
  }, [tile]);

  // Stop the mic if the user leaves the page mid-recording
  useEffect(() => () => { clearInterval(timerRef.current); recorderRef.current.cancel(); }, []);

  const startRec = async () => {
    try {
      setErr('');
      await recorderRef.current.start();
      setRecording(true);
      setElapsed(0);
      timerRef.current = setInterval(() => setElapsed((e) => e + 1), 1000);
    } catch (e) {
      const insecure = !window.isSecureContext;
      setErr(insecure
        ? 'The microphone only works on http://localhost (or HTTPS). Open the app on this laptop at http://localhost.'
        : 'Microphone permission denied. Please allow mic access and try again.');
    }
  };

  const stopRec = async () => {
    clearInterval(timerRef.current);
    const blob = await recorderRef.current.stop();
    setRecording(false);
    if (!blob || blob.size < 1000 || elapsed < 2) {
      setErr('That was very short — tap the mic and speak for at least a few seconds.');
      return;
    }
    setUploading(true);
    try {
      await transcribeAudio({ memoryId, audioBlob: blob });
      navigate(`/weaving/${memoryId}`);
    } catch (e) {
      setErr(e.message || 'Upload failed');
      setUploading(false);
    }
  };

  // Format seconds -> "1:23"
  const mm = String(Math.floor(elapsed / 60));
  const ss = String(elapsed % 60).padStart(2, '0');

  if (err && !tile) {
    return <div className="min-h-screen flex items-center justify-center p-6 text-rose-lantern">{err}</div>;
  }

  return (
    <div className="min-h-screen bg-indigo-deep flex flex-col">
      {/* Back + step */}
      <div className="flex items-center justify-between p-4 absolute top-0 left-0 right-0 z-10">
        <Link to="/new" className="text-amber-soft text-sm bg-indigo-deep/60 px-3 py-2 rounded-full">← Back</Link>
        <div className="text-amber-lantern text-xs font-bold tracking-widest bg-indigo-deep/60 px-3 py-2 rounded-full">STEP 2 OF 3</div>
      </div>

      {/* Full-bleed photo */}
      <div className="flex-1 flex items-center justify-center overflow-hidden">
        {tile?.photo_url ? (
          <img src={tile.photo_url} alt="memory" className="max-w-full max-h-full object-contain" />
        ) : (
          <div className="text-amber-soft">Loading photo...</div>
        )}
      </div>

      {/* Record controls */}
      <div className="p-6 flex flex-col items-center gap-4 bg-gradient-to-t from-indigo-deep to-transparent">
        {!recording && !uploading && (
          <>
            <p className="text-amber-soft text-center text-sm max-w-xs">
              Tap the mic and let grandma tell the story of this photo.
            </p>
            <button
              onClick={startRec}
              className="w-24 h-24 rounded-full bg-rose-lantern lantern-pulse flex items-center justify-center shadow-2xl active:scale-95"
            >
              <svg className="w-12 h-12 text-cream" fill="currentColor" viewBox="0 0 24 24">
                <path d="M12 14c1.66 0 3-1.34 3-3V5c0-1.66-1.34-3-3-3S9 3.34 9 5v6c0 1.66 1.34 3 3 3z" />
                <path d="M17 11c0 2.76-2.24 5-5 5s-5-2.24-5-5H5c0 3.53 2.61 6.43 6 6.92V21h2v-3.08c3.39-.49 6-3.39 6-6.92h-2z" />
              </svg>
            </button>
          </>
        )}

        {recording && (
          <>
            <div className="text-cream text-4xl font-serif">{mm}:{ss}</div>
            <p className="text-amber-soft text-sm">Recording... tap to stop</p>
            <button
              onClick={stopRec}
              className="w-24 h-24 rounded-full bg-cream flex items-center justify-center shadow-2xl active:scale-95"
            >
              <div className="w-10 h-10 bg-rose-lantern rounded-md"></div>
            </button>
          </>
        )}

        {uploading && (
          <div className="flex flex-col items-center gap-3">
            <div className="w-10 h-10 border-4 border-amber-lantern border-t-transparent rounded-full animate-spin" />
            <div className="text-amber-soft">Uploading the recording...</div>
          </div>
        )}

        {err && <div className="text-rose-lantern text-sm text-center">{err}</div>}
      </div>
    </div>
  );
}
