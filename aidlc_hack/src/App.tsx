import { useState } from 'react';
import Particles from './components/Particles';
import QuestionCard from './components/QuestionCard';
import InteractiveSelector from './components/ui/interactive-selector';
import PdfUploader from './components/PdfUploader';
import PdfReadingView from './components/PdfReadingView';
import { api, type JourneyState } from './lib/api';
import './App.css';

const domains = [
  { id: 'School', title: 'School', image: 'https://images.unsplash.com/photo-1503676260728-1c00da094a0b?w=400&h=250&auto=format&fit=crop' },
  { id: 'Art', title: 'Art', image: 'https://images.unsplash.com/photo-1513364776144-60967b0f800f?w=400&h=250&auto=format&fit=crop' },
  { id: 'Music', title: 'Music', image: 'https://images.unsplash.com/photo-1511379938547-c1f69419868d?w=400&h=250&auto=format&fit=crop' },
  { id: 'Stories', title: 'Stories', image: 'https://images.unsplash.com/photo-1532012197267-da84d127e765?w=400&h=250&auto=format&fit=crop' },
  { id: 'Animals', title: 'Animals', image: 'https://images.unsplash.com/photo-1437622368342-7a3d73a34c8f?w=400&h=250&auto=format&fit=crop' },
  { id: 'Sports', title: 'Sports', image: 'https://images.unsplash.com/photo-1517649763962-0c623066013b?w=400&h=250&auto=format&fit=crop' },
  { id: 'Movies', title: 'Movies', image: 'https://images.unsplash.com/photo-1489599849927-2ee91cede3ba?w=400&h=250&auto=format&fit=crop' },
  { id: 'Travel', title: 'Travel', image: 'https://images.unsplash.com/photo-1488646953014-85cb44e25828?w=400&h=250&auto=format&fit=crop' },
  { id: 'Food', title: 'Food', image: 'https://images.unsplash.com/photo-1504674900247-0877df9cc836?w=400&h=250&auto=format&fit=crop' },
  { id: 'Games', title: 'Games', image: 'https://images.unsplash.com/photo-1511512578047-dfb367046420?w=400&h=250&auto=format&fit=crop' },
  { id: 'Space', title: 'Space', image: 'https://images.unsplash.com/photo-1462332420958-a05d1e002413?w=400&h=250&auto=format&fit=crop' },
  { id: 'Friends', title: 'Friends', image: 'https://images.unsplash.com/photo-1529156069898-49953e39b3ac?w=400&h=250&auto=format&fit=crop' },
];

const diffMap = (d: string): 'easy' | 'medium' | 'hard' =>
  d === 'EASY' ? 'easy' : d === 'DOMAIN' ? 'medium' : 'hard';

export default function App() {
  const [journey, setJourney] = useState<JourneyState | null>(null);
  const [age, setAge] = useState(10);
  const [gradeNum, setGradeNum] = useState(5);
  const [loading, setLoading] = useState(false);
  const [processing, setProcessing] = useState(false);
  const [error, setError] = useState('');
  const [activeCardId, setActiveCardId] = useState<string | null>(null);

  // PDF (beta)
  const [pdfSentences, setPdfSentences] = useState<string[] | null>(null);
  const [pdfFileName, setPdfFileName] = useState('');

  const decAge = () => setAge(a => Math.max(3, a - 1));
  const incAge = () => setAge(a => Math.min(18, a + 1));

  const phase = journey?.phase;
  const pending = journey?.pending_input;

  // ---- View routing derived from backend state ----
  let view:
    | 'domains' | 'assessment' | 'levels' | 'exercises' | 'pdf' = 'domains';
  if (pdfSentences) view = 'pdf';
  else if (!journey || phase === 'ONBOARDING') view = 'domains';
  else if (phase === 'ASSESSMENT') view = 'assessment';
  else if (pending === 'select_level') view = 'levels';
  else if (phase === 'LESSON' || phase === 'EXERCISE' || phase === 'EVALUATION' || phase === 'REVIEW') view = 'exercises';
  else if (phase === 'FOCUS' || phase === 'LEVEL_PLANNING') view = 'levels';

  async function handleDomainClick(domainId: string) {
    setError('');
    setLoading(true);
    try {
      const state = await api.start({ domain: domainId, grade: `grade ${gradeNum}`, age, language: 'en-US' });
      setJourney(state);
    } catch (e: any) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  }

  async function handleAudio(blob: Blob) {
    setProcessing(true);
    setError('');
    try {
      const res = await api.submitAudio(blob);
      setJourney(res.state);
      setActiveCardId(null);
    } catch (e: any) {
      setError(e.message);
    } finally {
      setProcessing(false);
    }
  }

  async function handleLevelSelect(level: number) {
    setProcessing(true);
    setError('');
    try {
      const state = await api.selectLevel(level);
      setJourney(state);
    } catch (e: any) {
      setError(e.message);
    } finally {
      setProcessing(false);
    }
  }

  const handlePdfUploaded = (fileName: string, sentences: string[]) => {
    setPdfFileName(fileName);
    setPdfSentences(sentences);
  };

  const resetPdf = () => { setPdfSentences(null); setPdfFileName(''); };

  return (
    <div className="app-root">
      <div className="app-background">
        <Particles particleColors={['#ffffff']} particleCount={200} particleSpread={10}
          speed={0.1} particleBaseSize={100} moveParticlesOnHover={true} alphaParticles={false} disableRotation={false} />
      </div>

      <div className="app-foreground">
        <nav className="app-navbar">
          <span className="app-navbar__brand">DyslexiaHelper</span>
        </nav>
        {error && <div className="toast-error">{error}</div>}
        {processing && (
          <div className="loading-pill">
            <span className="loading-pill__spinner" />
            <span>Scoring your voice…</span>
          </div>
        )}

        {/* ---------- DOMAINS ---------- */}
        {view === 'domains' && (
          <div className="home-single">
            <div className="home-single__inner">
              <h1 className="hero-title">COGNITIVE PATTERN</h1>
              <h2 className="home-split__heading">Choose a Domain</h2>
              <div className="domain-grid">
                {domains.map(d => (
                  <div key={d.id} className="domain-card group" onClick={() => !loading && handleDomainClick(d.id)}>
                    <img src={d.image} alt={d.title} className="domain-card__img" draggable={false} />
                    <div className="domain-card__overlay" />
                    <span className="domain-card__title">{d.title}</span>
                  </div>
                ))}
              </div>
              <div className="age-stepper">
                <span className="age-stepper__label">Age</span>
                <div className="age-stepper__control">
                  <button className="age-stepper__btn" onClick={decAge}>−</button>
                  <span className="age-stepper__value">{age}</span>
                  <button className="age-stepper__btn" onClick={incAge}>+</button>
                </div>
                <span className="age-stepper__label">Grade</span>
                <div className="age-stepper__control">
                  <button className="age-stepper__btn" onClick={() => setGradeNum(g => Math.max(1, g - 1))}>−</button>
                  <span className="age-stepper__value">{gradeNum}</span>
                  <button className="age-stepper__btn" onClick={() => setGradeNum(g => Math.min(12, g + 1))}>+</button>
                </div>
              </div>
            </div>
          </div>
        )}

        {/* ---------- ASSESSMENT ---------- */}
        {view === 'assessment' && journey?.sentences && (
          <div className="questions-wrapper">
            <div className="assess-header">
              <h2 className="lessons-title">Read each sentence aloud</h2>
              <p className="lessons-subtitle">The agent scores 15 cognitive parameters from your voice</p>
            </div>
            <div className="questions-list">
              {journey.sentences.map(s => {
                const done = journey.sentences_scored.includes(s.difficulty);
                const isCurrent = pending === `read_${s.difficulty}`;
                if (done) {
                  return (
                    <div key={s.difficulty} className="question-card question-card--completed">
                      <div className="question-card__content">
                        <div className="question-card__badge-row">
                          <span className="question-card__badge">{diffMap(s.difficulty)}</span>
                          <span className="question-card__check">✓</span>
                        </div>
                        <p className="question-card__text">{s.text}</p>
                      </div>
                    </div>
                  );
                }
                if (isCurrent || pending === 're_read_exercise') {
                  return (
                    <QuestionCard key={s.difficulty} difficulty={diffMap(s.difficulty)} text={s.text}
                      serverMode processing={processing} onAudioReady={handleAudio}
                      activeId={activeCardId} cardId={s.difficulty} onRecordStart={setActiveCardId} />
                  );
                }
                // upcoming (locked)
                return (
                  <div key={s.difficulty} className="question-card" style={{ opacity: 0.45 }}>
                    <div className="question-card__content">
                      <div className="question-card__badge-row">
                        <span className="question-card__badge">{diffMap(s.difficulty)}</span>
                      </div>
                      <p className="question-card__text">{s.text}</p>
                    </div>
                  </div>
                );
              })}
            </div>
          </div>
        )}

        {/* ---------- LEVEL SELECTION ---------- */}
        {view === 'levels' && (
          <div className="levelmap-wrapper">
            {journey?.level_summary && (
              <div className="level-summary">
                <h3 className="level-summary__msg">{journey.level_summary.message}</h3>
                <div className="level-summary__deltas">
                  {journey.level_summary.improvements.map(d => (
                    <span key={d.parameter} className="delta up">+ {d.parameter.replace(/_/g, ' ')} +{d.delta.toFixed(2)}</span>
                  ))}
                  {journey.level_summary.declines.map(d => (
                    <span key={d.parameter} className="delta down">- {d.parameter.replace(/_/g, ' ')} {d.delta.toFixed(2)}</span>
                  ))}
                </div>
              </div>
            )}
            {journey?.focus_parameters && (
              <div className="focus-row" style={{ marginBottom: 12 }}>
                <span className="status-text">Agent focus:</span>
                {journey.focus_parameters.map(f => <span key={f} className="focus-chip">{f.replace(/_/g, ' ')}</span>)}
              </div>
            )}
            <InteractiveSelector userLevel={(parseInt(journey?.level_id || '1') || 1) + 1} onLevelSelect={handleLevelSelect} />

            {/* PDF learning (beta) — after focus params are known */}
            <div className="pdf-beta-section">
              <div className="pdf-beta-section__label">
                Or Upload a PDF and learn from it
                <span className="beta-badge">Beta</span>
              </div>
              <PdfUploader onPdfUploaded={handlePdfUploaded} />
            </div>
          </div>
        )}

        {/* ---------- EXERCISES ---------- */}
        {view === 'exercises' && journey && (
          <div className="exercises-view">
            <div className="exercises-header">
              <div>
                <h2 className="exercises-title">Level {journey.level_id} · Lesson {journey.lesson_index + 1}</h2>
                <p className="exercises-subtitle">
                  {journey.lessons ? journey.lessons[journey.lesson_index] : ''}
                </p>
              </div>
            </div>

            {/* lesson dots */}
            {journey.lessons && (
              <div className="lesson-dots">
                {journey.lessons.map((l, i) => (
                  <div key={i} className={`lesson-dot ${i < journey.lesson_index ? 'done' : i === journey.lesson_index ? 'active' : ''}`} title={l} />
                ))}
              </div>
            )}

            {journey.exercises && journey.exercises.length > 0 && phase === 'EXERCISE' && (() => {
              const idx = journey.exercise_index || 0;
              const ex = journey.exercises[idx];
              const word = ex?.content?.expected_response || ex?.content?.target_word || '';
              const d = (ex?.difficulty as 'easy' | 'medium' | 'hard') || 'medium';
              return (
                <>
                  <div className="exercises-progress">
                    <div className="exercises-progress__fill" style={{ width: `${(idx / journey.exercises.length) * 100}%` }} />
                  </div>
                  <p className="exercise-instruction">{ex?.content?.instruction}</p>
                  <p className="exercise-rationale">{ex?.rationale}</p>
                  <div className="exercises-card-area">
                    <QuestionCard key={`${journey.level_id}-${journey.lesson_index}-${idx}`}
                      difficulty={d} text={word}
                      serverMode processing={processing} onAudioReady={handleAudio}
                      activeId={activeCardId} cardId={`ex-${idx}`} onRecordStart={setActiveCardId} />
                  </div>
                </>
              );
            })()}

            {phase === 'REVIEW' && <p className="status-text">Lesson complete — agent updating your profile…</p>}
          </div>
        )}

        {/* ---------- PDF (beta) ---------- */}
        {view === 'pdf' && pdfSentences && (
          <PdfReadingView sentences={pdfSentences} fileName={pdfFileName} onBack={resetPdf} />
        )}
      </div>
    </div>
  );
}
