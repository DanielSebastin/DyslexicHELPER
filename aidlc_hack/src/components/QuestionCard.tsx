import { useState, useRef, useEffect } from 'react';

interface QuestionCardProps {
  difficulty: 'easy' | 'medium' | 'hard';
  text: string;
  onComplete?: () => void;
  activeId: string | null;
  cardId: string;
  onRecordStart: (id: string | null) => void;
  // --- Backend (server) mode ---
  serverMode?: boolean;
  processing?: boolean;
  onAudioReady?: (blob: Blob) => void;
}

const BAR_COUNT = 32;

export default function QuestionCard({
  difficulty, text, onComplete, activeId, cardId, onRecordStart,
  serverMode = false, processing = false, onAudioReady,
}: QuestionCardProps) {
  const [isRecording, setIsRecording] = useState(false);
  const [bars, setBars] = useState<number[]>(new Array(BAR_COUNT).fill(2));
  const [isCompleted, setIsCompleted] = useState(false);
  const matchedRef = useRef(0);
  const textRef = useRef<HTMLParagraphElement | null>(null);

  const streamRef = useRef<MediaStream | null>(null);
  const analyserRef = useRef<AnalyserNode | null>(null);
  const animFrameRef = useRef<number>(0);
  const recognitionRef = useRef<any>(null);
  const fileInputRef = useRef<HTMLInputElement | null>(null);
  const audioCtxRef = useRef<AudioContext | null>(null);
  const completedRef = useRef(false);
  const mediaRecorderRef = useRef<MediaRecorder | null>(null);
  const chunksRef = useRef<Blob[]>([]);
  const mimeRef = useRef<string>('audio/webm');

  const normalizedText = text.toLowerCase().replace(/[^a-z0-9\s]/g, '');

  function matchTranscript(transcript: string) {
    if (completedRef.current) return;
    const spoken = transcript.toLowerCase().replace(/[^a-z0-9\s]/g, '');
    let si = 0, ti = 0;
    while (si < spoken.length && ti < normalizedText.length) {
      if (spoken[si] === normalizedText[ti]) { si++; ti++; }
      else if (normalizedText[ti] === ' ') ti++;
      else if (spoken[si] === ' ') si++;
      else si++;
    }
    let origCount = 0, normCount = 0;
    for (let i = 0; i < text.length && normCount < ti; i++) {
      const ch = text[i]!.toLowerCase();
      if (/[a-z0-9\s]/.test(ch)) normCount++;
      origCount = i + 1;
    }
    matchedRef.current = origCount;

    // Direct DOM update (no React re-render)
    if (textRef.current) {
      const spans = textRef.current.querySelectorAll('span');
      spans.forEach((span, i) => {
        if (i < origCount) {
          span.className = 'char--spoken';
        } else {
          span.className = 'char--pending';
        }
      });
    }

    // In non-server mode, auto-complete at 85%
    if (!serverMode && origCount >= text.length * 0.85) {
      completedRef.current = true;
      setIsCompleted(true);
      stopRecording();
      onRecordStart(null);
      onComplete?.();
    }
  }

  function startVisualizer() {
    const analyser = analyserRef.current;
    if (!analyser) return;
    const dataArray = new Uint8Array(analyser.frequencyBinCount);
    function draw() {
      if (!analyserRef.current) return;
      animFrameRef.current = requestAnimationFrame(draw);
      analyserRef.current.getByteFrequencyData(dataArray);
      const step = Math.max(1, Math.floor(dataArray.length / BAR_COUNT));
      const newBars: number[] = [];
      for (let i = 0; i < BAR_COUNT; i++) {
        const val = dataArray[i * step] ?? 0;
        newBars.push(2 + (val / 255) * 22);
      }
      setBars(newBars);
    }
    draw();
  }

  function startSpeechRecognition() {
    const SR = (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition;
    if (!SR) return;
    const recognition = new SR();
    recognition.continuous = true;
    recognition.interimResults = true;
    recognition.lang = 'en-US';
    recognition.onresult = (event: any) => {
      let transcript = '';
      for (let i = 0; i < event.results.length; i++) transcript += event.results[i][0].transcript;
      matchTranscript(transcript);
    };
    recognition.onerror = () => {};
    recognition.onend = () => {
      if (recognitionRef.current && streamRef.current && !completedRef.current) {
        try { recognition.start(); } catch { /* */ }
      }
    };
    recognition.start();
    recognitionRef.current = recognition;
  }

  function stopSpeechRecognition() {
    if (recognitionRef.current) {
      try { recognitionRef.current.stop(); } catch { /* */ }
      recognitionRef.current = null;
    }
  }

  async function startRecording() {
    if (isCompleted) return;
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      streamRef.current = stream;

      const audioCtx = new AudioContext();
      audioCtxRef.current = audioCtx;
      const source = audioCtx.createMediaStreamSource(stream);
      const analyser = audioCtx.createAnalyser();
      analyser.fftSize = 128;
      source.connect(analyser);
      analyserRef.current = analyser;

      // Server mode: capture the audio for backend scoring
      if (serverMode) {
        chunksRef.current = [];
        let mime = '';
        if (typeof MediaRecorder !== 'undefined' && MediaRecorder.isTypeSupported) {
          if (MediaRecorder.isTypeSupported('audio/webm;codecs=opus')) mime = 'audio/webm;codecs=opus';
          else if (MediaRecorder.isTypeSupported('audio/webm')) mime = 'audio/webm';
          else if (MediaRecorder.isTypeSupported('audio/ogg')) mime = 'audio/ogg';
        }
        try {
          const mr = mime ? new MediaRecorder(stream, { mimeType: mime }) : new MediaRecorder(stream);
          mimeRef.current = mr.mimeType || mime || 'audio/webm';
          mr.ondataavailable = (e) => { if (e.data && e.data.size > 0) chunksRef.current.push(e.data); };
          mr.start(250); // capture in 250ms chunks for reliability
          mediaRecorderRef.current = mr;
        } catch (err) {
          console.error('MediaRecorder failed:', err);
          alert('Recording is not supported in this browser. Try Chrome/Edge, or use the upload button.');
        }
      }

      setIsRecording(true);
      startVisualizer();
      // Live green highlight (uses direct DOM, no re-renders)
      startSpeechRecognition();
    } catch (err) {
      console.error('Microphone access denied:', err);
    }
  }

  function stopRecording() {
    stopSpeechRecognition();

    // Server mode: finalize the recording and hand the blob to the parent
    if (serverMode && mediaRecorderRef.current) {
      const mr = mediaRecorderRef.current;
      mr.onstop = () => {
        const blob = new Blob(chunksRef.current, { type: mimeRef.current });
        if (streamRef.current) { streamRef.current.getTracks().forEach(t => t.stop()); streamRef.current = null; }
        onAudioReady?.(blob);
      };
      try { mr.stop(); } catch { /* */ }
      mediaRecorderRef.current = null;
    } else if (streamRef.current) {
      streamRef.current.getTracks().forEach(t => t.stop());
      streamRef.current = null;
    }

    cancelAnimationFrame(animFrameRef.current);
    analyserRef.current = null;
    if (audioCtxRef.current) { audioCtxRef.current.close(); audioCtxRef.current = null; }
    setIsRecording(false);
    setBars(new Array(BAR_COUNT).fill(2));
  }

  function handleMicClick() {
    if (isCompleted || processing) return;
    if (isRecording) {
      stopRecording();
      onRecordStart(null);
    } else {
      if (activeId !== null && activeId !== cardId) return;
      onRecordStart(cardId);
      startRecording();
    }
  }

  function handleFileUpload(e: React.ChangeEvent<HTMLInputElement>) {
    if (isCompleted || processing) return;
    const file = e.target.files?.[0];
    if (!file) return;

    if (serverMode) {
      // Send the uploaded file straight to the backend
      onAudioReady?.(file);
      if (fileInputRef.current) fileInputRef.current.value = '';
      return;
    }

    const SR = (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition;
    if (!SR) return;
    const audio = new Audio(URL.createObjectURL(file));
    const recognition = new SR();
    recognition.continuous = true;
    recognition.interimResults = true;
    recognition.lang = 'en-US';
    recognition.onresult = (event: any) => {
      let transcript = '';
      for (let i = 0; i < event.results.length; i++) transcript += event.results[i][0].transcript;
      matchTranscript(transcript);
    };
    audio.onended = () => { try { recognition.stop(); } catch { /* */ } };
    recognition.start();
    audio.play();
    if (fileInputRef.current) fileInputRef.current.value = '';
  }

  useEffect(() => {
    return () => {
      cancelAnimationFrame(animFrameRef.current);
      if (streamRef.current) streamRef.current.getTracks().forEach(t => t.stop());
      stopSpeechRecognition();
      if (audioCtxRef.current) audioCtxRef.current.close();
    };
  }, []);

  const disabled = isCompleted || processing || (activeId !== null && activeId !== cardId);

  return (
    <div className={`question-card question-card--${difficulty} ${isRecording ? 'question-card--recording' : ''} ${isCompleted ? 'question-card--completed' : ''}`}>
      <div className="question-card__content">
        <div className="question-card__badge-row">
          <span className="question-card__badge">{difficulty}</span>
          {isCompleted && <span className="question-card__check">✓</span>}
        </div>
        <p className="question-card__text" ref={textRef}>
          {text.split('').map((char, i) => (
            <span key={i} className={i < matchedRef.current ? 'char--spoken' : 'char--pending'}>{char}</span>
          ))}
        </p>
      </div>

      <div className="question-card__actions">
        <button className="question-card__upload" onClick={() => fileInputRef.current?.click()} disabled={disabled} aria-label="Upload audio file" title="Upload audio">
          <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
            <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="17 8 12 3 7 8"/><line x1="12" x2="12" y1="3" y2="15"/>
          </svg>
        </button>
        <input ref={fileInputRef} type="file" accept="audio/*" className="question-card__file-input" onChange={handleFileUpload} />

        <button className={`question-card__mic ${isRecording ? 'question-card__mic--active' : ''}`} onClick={handleMicClick} disabled={disabled} aria-label={isRecording ? 'Stop recording' : 'Record your voice'}>
          <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
            <path d="M12 2a3 3 0 0 0-3 3v7a3 3 0 0 0 6 0V5a3 3 0 0 0-3-3Z"/><path d="M19 10v2a7 7 0 0 1-14 0v-2"/><line x1="12" x2="12" y1="19" y2="22"/>
          </svg>
        </button>
      </div>

      {isRecording && (
        <div className="question-card__waveform">
          {bars.map((h, i) => (
            <span key={i} className="waveform-bar" style={{ height: `${h}px` }} />
          ))}
        </div>
      )}
    </div>
  );
}
