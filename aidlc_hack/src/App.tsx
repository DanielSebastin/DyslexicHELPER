import { useState, useCallback } from 'react';
import Particles from './components/Particles';
import QuestionCard from './components/QuestionCard';
import LevelMap from './components/LevelMap';
import PdfUploader from './components/PdfUploader';
import PdfReadingView from './components/PdfReadingView';
import './App.css';

const domains = [
  { id: 'school', title: 'School', image: 'https://images.unsplash.com/photo-1503676260728-1c00da094a0b?w=400&h=250&auto=format&fit=crop' },
  { id: 'art', title: 'Art', image: 'https://images.unsplash.com/photo-1513364776144-60967b0f800f?w=400&h=250&auto=format&fit=crop' },
  { id: 'music', title: 'Music', image: 'https://images.unsplash.com/photo-1511379938547-c1f69419868d?w=400&h=250&auto=format&fit=crop' },
  { id: 'stories', title: 'Stories', image: 'https://images.unsplash.com/photo-1532012197267-da84d127e765?w=400&h=250&auto=format&fit=crop' },
  { id: 'animals', title: 'Animals', image: 'https://images.unsplash.com/photo-1437622368342-7a3d73a34c8f?w=400&h=250&auto=format&fit=crop' },
  { id: 'sports', title: 'Sports', image: 'https://images.unsplash.com/photo-1517649763962-0c623066013b?w=400&h=250&auto=format&fit=crop' },
  { id: 'movies', title: 'Movies', image: 'https://images.unsplash.com/photo-1489599849927-2ee91cede3ba?w=400&h=250&auto=format&fit=crop' },
  { id: 'travel', title: 'Travel', image: 'https://images.unsplash.com/photo-1488646953014-85cb44e25828?w=400&h=250&auto=format&fit=crop' },
  { id: 'food', title: 'Food', image: 'https://images.unsplash.com/photo-1504674900247-0877df9cc836?w=400&h=250&auto=format&fit=crop' },
  { id: 'games', title: 'Games', image: 'https://images.unsplash.com/photo-1511512578047-dfb367046420?w=400&h=250&auto=format&fit=crop' },
  { id: 'space', title: 'Space', image: 'https://images.unsplash.com/photo-1462332420958-a05d1e002413?w=400&h=250&auto=format&fit=crop' },
  { id: 'friends', title: 'Friends', image: 'https://images.unsplash.com/photo-1529156069898-49953e39b3ac?w=400&h=250&auto=format&fit=crop' },
];

const grades = ['I', 'II', 'III', 'IV', 'V', 'VI', 'VII', 'VIII', 'IX', 'X', 'XI', 'XII'];

const domainQuestions: Record<string, { easy: string; medium: string; hard: string }> = {
  art: { easy: 'What are the three primary colors?', medium: 'Name three famous Renaissance painters and one of their works.', hard: 'Explain the difference between Impressionism and Post-Impressionism with examples.' },
  music: { easy: 'How many notes are in a musical scale?', medium: 'What is the difference between a melody and a harmony?', hard: 'Describe the structure of a sonata-allegro form and name a composer known for it.' },
  stories: { easy: 'What is the main character in a story called?', medium: 'What is the difference between a metaphor and a simile?', hard: 'Analyze the narrative structure of a hero\'s journey using a story you know.' },
  animals: { easy: 'Is a whale a fish or a mammal?', medium: 'What is the process called when a caterpillar becomes a butterfly?', hard: 'Explain how natural selection drives evolution with an example from the animal kingdom.' },
  sports: { easy: 'How many players are on a football team?', medium: 'What is the offside rule in football?', hard: 'Explain how periodization works in athletic training programs.' },
  movies: { easy: 'What do you call the person who directs a movie?', medium: 'What is the difference between a screenplay and a script?', hard: 'Compare the cinematography techniques of Alfred Hitchcock and Stanley Kubrick.' },
  travel: { easy: 'What is the capital city of France?', medium: 'Name five countries in Asia and their capitals.', hard: 'Discuss how tourism impacts local economies and environments in developing nations.' },
  food: { easy: 'What vitamin do oranges have a lot of?', medium: 'What is the Maillard reaction and where does it occur in cooking?', hard: 'Explain the science behind fermentation and its role in different cuisines worldwide.' },
  games: { easy: 'How many squares are on a chess board?', medium: 'Explain the concept of game theory with a simple example.', hard: 'Describe the A-star pathfinding algorithm and where it is used in game development.' },
  space: { easy: 'Which planet is closest to the Sun?', medium: 'What is a black hole and how does it form?', hard: 'Explain the concept of spacetime curvature in general relativity.' },
  friends: { easy: 'What makes someone a good friend?', medium: 'How can you resolve a conflict with a friend?', hard: 'Discuss how social dynamics and group psychology influence friendships in adolescence.' },
};

const schoolQuestions: Record<string, { easy: string; medium: string; hard: string }> = {
  I: { easy: 'What comes after the number 5?', medium: 'Spell the word apple.', hard: 'If you have 3 apples and get 4 more, how many do you have?' },
  II: { easy: 'What is 2 plus 3?', medium: 'Which month comes after January?', hard: 'Write a sentence using the word because.' },
  III: { easy: 'What is the largest ocean on Earth?', medium: 'What is 15 times 3?', hard: 'Name the three states of matter and give an example of each.' },
  IV: { easy: 'How many continents are there?', medium: 'What is the perimeter of a rectangle with length 5 and width 3?', hard: 'Explain why we have seasons on Earth.' },
  V: { easy: 'What gas do plants breathe in?', medium: 'What is a fraction? Give an example.', hard: 'Describe the water cycle in your own words.' },
  VI: { easy: 'What is the capital of India?', medium: 'What is the difference between a noun and a verb?', hard: 'Explain how photosynthesis works.' },
  VII: { easy: 'What is the formula for speed?', medium: 'What are integers? Give examples of negative integers.', hard: 'Explain the difference between physical and chemical changes with examples.' },
  VIII: { easy: 'What is the square root of 64?', medium: 'What is the Pythagorean theorem?', hard: 'Explain Newton\'s three laws of motion with real-world examples.' },
  IX: { easy: 'What is the atomic number of Carbon?', medium: 'State and explain the law of conservation of energy.', hard: 'Derive the quadratic formula from the general quadratic equation.' },
  X: { easy: 'What is the chemical formula of water?', medium: 'Explain the concept of heredity and Mendel\'s laws.', hard: 'Prove that the sum of angles in a triangle is 180 degrees.' },
  XI: { easy: 'What is the SI unit of force?', medium: 'Explain the concept of limits in calculus.', hard: 'Derive the equation for projectile motion and explain each variable.' },
  XII: { easy: 'What is Ohm\'s Law?', medium: 'Explain the concept of electromagnetic induction.', hard: 'Discuss the implications of Heisenberg\'s Uncertainty Principle in quantum mechanics.' },
};

type View = 'domains' | 'grades' | 'questions' | 'levelmap' | 'pdf-reading';

export default function App() {
  const [view, setView] = useState<View>('domains');
  const [currentQuestions, setCurrentQuestions] = useState<{ easy: string; medium: string; hard: string } | null>(null);
  const [currentDomain, setCurrentDomain] = useState<string>('');
  const [, setCompletedCount] = useState(0);
  const [userLevel, setUserLevel] = useState(1);
  const [activeCardId, setActiveCardId] = useState<string | null>(null);
  const [pdfSentences, setPdfSentences] = useState<string[] | null>(null);
  const [pdfFileName, setPdfFileName] = useState('');
  const [age, setAge] = useState(8);

  const decAge = () => setAge(a => Math.max(3, a - 1));
  const incAge = () => setAge(a => Math.min(18, a + 1));

  const handleDomainClick = (domainId: string) => {
    if (domainId === 'school') {
      setCurrentDomain('school');
      setView('grades');
    } else {
      setCurrentDomain(domainId);
      setCurrentQuestions(domainQuestions[domainId] ?? null);
      setCompletedCount(0);
      setView('questions');
    }
  };

  const handleGradeClick = (grade: string) => {
    setCurrentQuestions(schoolQuestions[grade] ?? null);
    setCompletedCount(0);
    setView('questions');
  };

  const handleSentenceComplete = useCallback(() => {
    setCompletedCount(prev => {
      const next = prev + 1;
      if (next >= 3) {
        // Determine level based on which sentences completed
        // Easy = level 1-2, Medium = level 3-4, Hard = level 5-6
        // Since all 3 are completed, user gets level based on difficulty of hardest completed
        setTimeout(() => {
          // Assign level: completing all 3 = level 4 (Adventurer)
          // This is hardcoded for now
          setUserLevel(4);
          setView('levelmap');
        }, 1000);
      }
      return next;
    });
  }, []);

  const handleBack = () => {
    if (view === 'levelmap') {
      setView('domains');
    } else if (view === 'pdf-reading') {
      setView('domains');
      setPdfSentences(null);
      setPdfFileName('');
    } else if (view === 'questions' && currentDomain === 'school') {
      setView('grades');
    } else {
      setView('domains');
    }
    setCurrentQuestions(null);
    setCompletedCount(0);
  };

  const handlePdfUploaded = (fileName: string, sentences: string[]) => {
    setPdfFileName(fileName);
    setPdfSentences(sentences);
    setView('pdf-reading');
  };

  return (
    <div className="app-root">
      <div className="app-background">
        <Particles
          particleColors={['#ffffff']}
          particleCount={200}
          particleSpread={10}
          speed={0.1}
          particleBaseSize={100}
          moveParticlesOnHover={true}
          alphaParticles={false}
          disableRotation={false}
        />
      </div>

      <div className="app-foreground">
        {view === 'domains' && (
          <div className="home-split">
            {/* Left: Domain grid */}
            <div className="home-split__left">
              <h2 className="home-split__heading">Choose a Domain</h2>
              <div className="domain-grid">
                {domains.map(domain => (
                  <div key={domain.id} className="domain-card group" onClick={() => handleDomainClick(domain.id)}>
                    <img src={domain.image} alt={domain.title} className="domain-card__img" draggable={false} />
                    <div className="domain-card__overlay" />
                    <span className="domain-card__title">{domain.title}</span>
                  </div>
                ))}
              </div>

              {/* Age stepper */}
              <div className="age-stepper">
                <span className="age-stepper__label">Age</span>
                <div className="age-stepper__control">
                  <button className="age-stepper__btn" onClick={decAge} aria-label="Decrease age">−</button>
                  <span className="age-stepper__value">{age}</span>
                  <button className="age-stepper__btn" onClick={incAge} aria-label="Increase age">+</button>
                </div>
              </div>
            </div>

            {/* Divider */}
            <div className="home-split__divider" />

            {/* Right: PDF uploader */}
            <div className="home-split__right">
              <h2 className="home-split__heading">Or Upload a PDF</h2>
              <PdfUploader onPdfUploaded={handlePdfUploaded} />
            </div>
          </div>
        )}

        {view === 'grades' && (
          <div className="grades-wrapper">
            <button className="back-btn" onClick={handleBack}>←</button>
            <div className="grades-grid">
              {grades.map((numeral, i) => (
                <div key={i} className="grade-card" onClick={() => handleGradeClick(numeral)}>
                  <span className="grade-card__numeral">{numeral}</span>
                </div>
              ))}
            </div>
          </div>
        )}

        {view === 'questions' && currentQuestions && (
          <div className="questions-wrapper">
            <button className="back-btn" onClick={handleBack}>←</button>
            <div className="questions-list">
              <QuestionCard difficulty="easy" text={currentQuestions.easy} onComplete={handleSentenceComplete} activeId={activeCardId} cardId="easy" onRecordStart={setActiveCardId} />
              <QuestionCard difficulty="medium" text={currentQuestions.medium} onComplete={handleSentenceComplete} activeId={activeCardId} cardId="medium" onRecordStart={setActiveCardId} />
              <QuestionCard difficulty="hard" text={currentQuestions.hard} onComplete={handleSentenceComplete} activeId={activeCardId} cardId="hard" onRecordStart={setActiveCardId} />
            </div>
            <button className="next-btn" onClick={() => { setUserLevel(4); setView('levelmap'); }} aria-label="View levels">
              →
            </button>
          </div>
        )}

        {view === 'levelmap' && (
          <LevelMap userLevel={userLevel} onBack={handleBack} />
        )}

        {view === 'pdf-reading' && pdfSentences && (
          <PdfReadingView sentences={pdfSentences} fileName={pdfFileName} onBack={handleBack} />
        )}
      </div>
    </div>
  );
}
