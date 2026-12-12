// Microphone recorder (MediaRecorder) + Lantern's voice.

export class AudioRecorder {
  constructor() {
    this.stream = null;
    this.recorder = null;
    this.chunks = [];
  }

  async start() {
    if (this.recorder) return this.stream;
    this.stream = await navigator.mediaDevices.getUserMedia({
      audio: { echoCancellation: true, noiseSuppression: true },
    });
    let mimeType = 'audio/webm;codecs=opus';
    if (!MediaRecorder.isTypeSupported(mimeType)) mimeType = 'audio/webm';
    if (!MediaRecorder.isTypeSupported(mimeType)) mimeType = '';
    this.recorder = new MediaRecorder(this.stream, mimeType ? { mimeType } : undefined);
    this.chunks = [];
    this.recorder.ondataavailable = (e) => e.data.size > 0 && this.chunks.push(e.data);
    this.recorder.start(250);
    return this.stream;
  }

  stop() {
    return new Promise((resolve) => {
      if (!this.recorder) return resolve(null);
      const type = this.recorder.mimeType || 'audio/webm';
      this.recorder.onstop = () => {
        const blob = new Blob(this.chunks, { type });
        this._cleanup();
        resolve(blob);
      };
      this.recorder.stop();
    });
  }

  cancel() {
    if (this.recorder && this.recorder.state !== 'inactive') this.recorder.stop();
    this._cleanup();
  }

  _cleanup() {
    this.stream?.getTracks().forEach((t) => t.stop());
    this.stream = null;
    this.recorder = null;
    this.chunks = [];
  }
}

let currentAudio = null;

export function stopVoice() {
  currentAudio?.pause();
  currentAudio = null;
  window.speechSynthesis?.cancel();
}

// Speak with the neural voice from the backend (audioUrl) or fall back to the browser voice.
export function speak(text, audioUrl) {
  stopVoice();
  return new Promise((resolve) => {
    if (audioUrl) {
      const a = new Audio(audioUrl);
      currentAudio = a;
      a.onended = resolve;
      a.onerror = () => browserSpeak(text).then(resolve);
      a.play().catch(() => browserSpeak(text).then(resolve));
      return;
    }
    browserSpeak(text).then(resolve);
  });
}

function browserSpeak(text) {
  return new Promise((resolve) => {
    if (!('speechSynthesis' in window) || !text) return resolve();
    const u = new SpeechSynthesisUtterance(text);
    u.lang = 'zh-TW';
    u.rate = 0.88;
    const zh = window.speechSynthesis.getVoices().find((v) => v.lang?.startsWith('zh'));
    if (zh) u.voice = zh;
    u.onend = resolve;
    u.onerror = resolve;
    window.speechSynthesis.speak(u);
    setTimeout(resolve, Math.max(4000, text.length * 350));
  });
}
