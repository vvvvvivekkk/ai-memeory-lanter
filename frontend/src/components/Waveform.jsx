// Live microphone waveform — glowing amber bars that move with the elder's voice.
import { useEffect, useRef } from 'react';

export default function Waveform({ stream, height = 64 }) {
  const canvasRef = useRef(null);

  useEffect(() => {
    if (!stream) return;
    const AC = window.AudioContext || window.webkitAudioContext;
    const ctx = new AC();
    const src = ctx.createMediaStreamSource(stream);
    const analyser = ctx.createAnalyser();
    analyser.fftSize = 128;
    src.connect(analyser);
    const data = new Uint8Array(analyser.frequencyBinCount);
    const canvas = canvasRef.current;
    const g = canvas.getContext('2d');
    let raf;

    const draw = () => {
      const w = (canvas.width = canvas.clientWidth * devicePixelRatio);
      const h = (canvas.height = height * devicePixelRatio);
      analyser.getByteFrequencyData(data);
      g.clearRect(0, 0, w, h);
      const bars = 40;
      const bw = w / bars;
      for (let i = 0; i < bars; i++) {
        const v = data[Math.floor((i / bars) * data.length * 0.8)] / 255;
        const bh = Math.max(h * 0.08, v * h * 0.95);
        const grad = g.createLinearGradient(0, h, 0, 0);
        grad.addColorStop(0, '#E11D48');
        grad.addColorStop(0.6, '#F59E0B');
        grad.addColorStop(1, '#FDE68A');
        g.fillStyle = grad;
        g.shadowColor = '#F59E0B';
        g.shadowBlur = 12;
        const x = i * bw + bw * 0.2;
        g.beginPath();
        g.roundRect(x, (h - bh) / 2, bw * 0.6, bh, bw * 0.3);
        g.fill();
      }
      raf = requestAnimationFrame(draw);
    };
    draw();
    return () => { cancelAnimationFrame(raf); ctx.close(); };
  }, [stream, height]);

  return <canvas ref={canvasRef} style={{ width: '100%', height }} />;
}
