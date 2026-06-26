import { useState, useRef, useEffect } from 'react';

interface QuestionCardProps {
  difficulty: 'easy' | 'medium' | 'hard';
  text: string;
  onComplete?: () => void;
  activeId: string | null;
  cardId: string;
  onRecordStart: (id: string | null) => void;
}

const BAR_COUNT = 32;

export default function QuestionCard({ difficulty, text, onComplete, activeId, cardId, onRecordStart }: QuestionCardProps) {
  const [isRecording, setIsRecording] = useState(false);
  const [bars, setBars] = useState<number[]>(new Array(BAR_COUNT).fill(2));
  const [matchedCharCount, setMatchedCharCount] = useState(0);
  const [isCompleted, setIsCompleted] = useState(false);

  const streamRef = useRef<MediaStream | null>(null);
  const analyserRef = useRef<AnalyserNode | null>(null);
  const animFrameRef = useRef<number>(0);
  const recognitionRef = useRef<any>(null);
  const fileInputRef = useRef<HTMLInputElement | null>(null);
  const audioCtxRef = useRef<AudioContext | null>(null);
  const completedRef = useRef(false);

  const normalizedText = text.toLowerCase().replace(/[^a-z0-9\s]/g, '');

  function matchTranscript(transcript: string) {
    if (completedRef.current) return;

    const spoken = transcript.toLowerCase().replace(/[^a-z0-9\s]/g, '');
    let si = 0;
    let ti = 0;

    while (si < spoken.length && ti < normalizedText.length) {
      if (spoken[si] === normalizedText[ti]) {
        si++;
        ti++;
      } else if (normalizedText[ti] === ' ') {
        ti++;
      } else if (spoken[si] === ' ') {
        si++;
      } else {
        si++;
      }
    }

    let origCount = 0;
    let normCount = 0;
    for (let i = 0; i < text.length && normCount < ti; i++) {
      const ch = text[i]!.toLowerCase();
      if (/[a-z0-9\s]/.test(ch)) {
        normCount++;
      }
      origCount = i + 1;
    }

    setMatchedCharCount(origCount);

    if (origCount >= text.length * 0.85) {
      completedRef.current = true;
      setIsCompleted(true);
      setMatchedCharCount(text.length);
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
    if (!SR) {
      console.warn('SpeechRecognition not supported in this browser');
      return;
    }

    const recognition = new SR();
    recognition.continuous = true;
    recognition.interimResults = true;
    recognition.lang = 'en-US';

    recognition.onresult = (event: any) => {
      let transcript = '';
      for (let i = 0; i < event.results.length; i++) {
        transcript += event.results[i][0].transcript;
      }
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

      setIsRecording(true);
      startVisualizer();
      startSpeechRecognition();
    } catch (err) {
      console.error('Microphone access denied:', err);
    }
  }

  function stopRecording() {
    stopSpeechRecognition();

    if (streamRef.current) {
      streamRef.current.getTracks().forEach(t => t.stop());
      streamRef.current = null;
    }

    cancelAnimationFrame(animFrameRef.current);
    analyserRef.current = null;

    if (audioCtxRef.current) {
      audioCtxRef.current.close();
      audioCtxRef.current = null;
    }

    setIsRecording(false);
    setBars(new Array(BAR_COUNT).fill(2));
  }

  function handleMicClick() {
    if (isCompleted) return;
    if (isRecording) {
      stopRecording();
      onRecordStart(null);
    } else {
      // Only allow if no other card is recording
      if (activeId !== null && activeId !== cardId) return;
      onRecordStart(cardId);
      startRecording();
    }
  }

  function handleFileUpload(e: React.ChangeEvent<HTMLInputElement>) {
    if (isCompleted) return;
    const file = e.target.files?.[0];
    if (!file) return;

    const SR = (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition;
    if (!SR) return;

    const audio = new Audio(URL.createObjectURL(file));
    const recognition = new SR();
    recognition.continuous = true;
    recognition.interimResults = true;
    recognition.lang = 'en-US';

    recognition.onresult = (event: any) => {
      let transcript = '';
      for (let i = 0; i < event.results.length; i++) {
        transcript += event.results[i][0].transcript;
      }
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
      if (streamRef.current) {
        streamRef.current.getTracks().forEach(t => t.stop());
      }
      stopSpeechRecognition();
      if (audioCtxRef.current) { audioCtxRef.current.close(); }
    };
  }, []);

  return (
    <div className={`question-card question-card--${difficulty} ${isRecording ? 'question-card--recording' : ''} ${isCompleted ? 'question-card--completed' : ''}`}>
      <div className="question-card__content">
        <div className="question-card__badge-row">
          <span className="question-card__badge">{difficulty}</span>
          {isCompleted && <span className="question-card__check">✓</span>}
        </div>
        <p className="question-card__text">
          {text.split('').map((char, i) => (
            <span key={i} className={i < matchedCharCount ? 'char--spoken' : 'char--pending'}>{char}</span>
          ))}
        </p>
      </div>

      <div className="question-card__actions">
        <button className="question-card__upload" onClick={() => fileInputRef.current?.click()} disabled={isCompleted || (activeId !== null && activeId !== cardId)} aria-label="Upload audio file" title="Upload audio">
          <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
            <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="17 8 12 3 7 8"/><line x1="12" x2="12" y1="3" y2="15"/>
          </svg>
        </button>
        <input ref={fileInputRef} type="file" accept="audio/*" className="question-card__file-input" onChange={handleFileUpload} />

        <button className={`question-card__mic ${isRecording ? 'question-card__mic--active' : ''}`} onClick={handleMicClick} disabled={isCompleted || (activeId !== null && activeId !== cardId)} aria-label={isRecording ? 'Stop recording' : 'Record your voice'}>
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
