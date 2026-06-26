import { useState } from 'react';
import InteractiveSelector from './ui/interactive-selector';
import QuestionCard from './QuestionCard';
import {
  Accordion,
  AccordionContent,
  AccordionItem,
  AccordionTrigger,
} from './ui/accordion';
import { Button } from './ui/button';
import { getLessonImage } from '@/lib/lessonImage';

interface LevelMapProps {
  userLevel: number;
  onBack: () => void;
}

// Hardcoded lessons per level
const levelLessons: Record<number, { id: string; title: string; description: string; sentences: string[] }[]> = {
  1: [
    { id: '1a', title: 'First Words', description: 'Start with simple everyday words and short sentences to build confidence.', sentences: ['The cat sat on the mat.', 'I can see a big red ball.', 'She has a blue hat.'] },
    { id: '1b', title: 'At the Park', description: 'Practice reading about outdoor activities and nature around you.', sentences: ['The dog ran to the park.', 'We like to play in the sun.', 'He gave me a green apple.'] },
    { id: '1c', title: 'Home Sweet Home', description: 'Read about familiar things you see at home every day.', sentences: ['My mom made a cake today.', 'The bird flew over the tree.', 'I want to read this book.'] },
  ],
  2: [
    { id: '2a', title: 'After School', description: 'Sentences about what happens when the school bell rings.', sentences: ['The children played outside after school.', 'She found a shiny coin near the bench.', 'They walked slowly through the garden.'] },
    { id: '2b', title: 'Weather & Sky', description: 'Explore reading about rain, rainbows, and the night sky.', sentences: ['The rain stopped and a rainbow appeared.', 'He opened the door and saw his friend.', 'We counted all the stars in the sky.'] },
    { id: '2c', title: 'Daily Life', description: 'Practice sentences about routines and daily activities.', sentences: ['The teacher asked a difficult question today.', 'My brother rides his bicycle every evening.', 'She carefully placed the flowers in the vase.'] },
  ],
  3: [
    { id: '3a', title: 'Mystery & Discovery', description: 'Read about mysterious events and exciting discoveries.', sentences: ['The mysterious package arrived without a return address.', 'Scientists discovered a new species in the deep ocean.', 'The ancient castle stood majestically on the hilltop.'] },
    { id: '3b', title: 'Arts & Culture', description: 'Explore sentences about music, art, and human creativity.', sentences: ['The orchestra performed a beautiful symphony last night.', 'Explorers navigated through the dense tropical forest.', 'The invention revolutionized how people communicate globally.'] },
    { id: '3c', title: 'Community', description: 'Reading about teamwork, helping others, and working together.', sentences: ['Volunteers gathered supplies for the community shelter.', 'The photographer captured the sunset in brilliant detail.', 'Students collaborated on a challenging science experiment.'] },
  ],
  4: [
    { id: '4a', title: 'Science & Universe', description: 'Challenge yourself with complex scientific and philosophical ideas.', sentences: ['The unprecedented discovery challenged fundamental assumptions about the universe.', 'Architectural marvels from ancient civilizations continue to inspire modern engineers.', 'The documentary explored the intricate relationship between technology and society.'] },
    { id: '4b', title: 'Global Perspectives', description: 'Read about world cultures, philosophy, and international topics.', sentences: ['Environmental conservation requires collective effort from communities worldwide.', 'The philosopher argued that consciousness emerges from complex neural interactions.', 'International diplomacy depends on understanding diverse cultural perspectives.'] },
    { id: '4c', title: 'Future & Innovation', description: 'Advanced sentences about technology, history, and the natural world.', sentences: ['Quantum computing promises to solve problems previously thought intractable.', 'The Renaissance period marked a transformative era in art and scientific thinking.', 'Biodiversity loss threatens the stability of ecosystems upon which humanity depends.'] },
  ],
};

// Default lessons for levels not explicitly defined
const defaultLessons = [
  { id: 'da', title: 'Practice Session 1', description: 'Focus on clear pronunciation and steady pace.', sentences: ['Practice reading this sentence carefully and clearly.', 'Focus on pronouncing each word correctly.', 'Take your time and read at a comfortable pace.'] },
  { id: 'db', title: 'Practice Session 2', description: 'Work on expression and understanding punctuation.', sentences: ['Good readers pay attention to punctuation marks.', 'Try to read with expression and proper intonation.', 'Understanding the meaning helps with fluent reading.'] },
  { id: 'dc', title: 'Practice Session 3', description: 'Build confidence through consistent daily reading.', sentences: ['Reading regularly improves vocabulary and comprehension skills.', 'Challenge yourself with slightly harder material each day.', 'Confidence in reading comes from consistent daily practice.'] },
];

type SubView = 'levels' | 'lessons' | 'exercises';

export default function LevelMap({ userLevel, onBack }: LevelMapProps) {
  const [subView, setSubView] = useState<SubView>('levels');
  const [selectedLevel, setSelectedLevel] = useState<number>(0);
  const [selectedLesson, setSelectedLesson] = useState<{ id: string; title: string; sentences: string[] } | null>(null);
  const [currentSentenceIdx, setCurrentSentenceIdx] = useState(0);
  const [activeCardId, setActiveCardId] = useState<string | null>(null);

  const handleLevelSelect = (level: number) => {
    setSelectedLevel(level);
    setSubView('lessons');
  };

  const handleLessonSelect = (lesson: { id: string; title: string; sentences: string[] }) => {
    setSelectedLesson(lesson);
    setCurrentSentenceIdx(0);
    setSubView('exercises');
  };

  const handleExerciseComplete = () => {
    if (selectedLesson && currentSentenceIdx < selectedLesson.sentences.length - 1) {
      setCurrentSentenceIdx(prev => prev + 1);
    }
  };

  const handleSubBack = () => {
    if (subView === 'exercises') {
      setSubView('lessons');
      setSelectedLesson(null);
      setActiveCardId(null);
    } else if (subView === 'lessons') {
      setSubView('levels');
      setSelectedLevel(0);
    } else {
      onBack();
    }
  };

  const lessons = levelLessons[selectedLevel] ?? defaultLessons;

  return (
    <div className="levelmap-fullscreen">
      {/* Levels view */}
      {subView === 'levels' && (
        <>
          <button className="back-btn back-btn--topleft" onClick={onBack}>←</button>
          <div className="levelmap-body">
            <InteractiveSelector userLevel={userLevel} onLevelSelect={handleLevelSelect} />
          </div>
        </>
      )}

      {/* Lessons view — Accordion */}
      {subView === 'lessons' && (
        <div className="lessons-view">
          <button className="back-btn back-btn--topleft" onClick={handleSubBack}>←</button>
          <div className="lessons-header">
            <div>
              <h2 className="lessons-title">Level {selectedLevel}</h2>
              <p className="lessons-subtitle">Choose a lesson to begin</p>
            </div>
          </div>
          <div className="lessons-accordion-glass">
            <Accordion type="single" defaultValue={lessons[0]?.id} collapsible className="w-full">
              {lessons.map((lesson) => (
                <AccordionItem className="relative" value={lesson.id} key={lesson.id}>
                  <AccordionTrigger className="pl-6 hover:no-underline [&>svg]:hidden">
                    <h3 className="text-lg md:text-xl font-semibold text-white">{lesson.title}</h3>
                  </AccordionTrigger>
                  <AccordionContent className="space-y-6 text-muted-foreground w-full h-full md:h-full grid md:grid-cols-2">
                    <div className="px-6 space-y-4">
                      <p className="text-sm text-white/60">{lesson.description}</p>
                      <p className="text-xs text-white/40">{lesson.sentences.length} sentences</p>
                      <Button onClick={() => handleLessonSelect(lesson)}>
                        Start Lesson
                      </Button>
                    </div>
                    <img
                      className="h-full md:border-l border-t md:border-t-0 md:absolute md:w-1/2 object-cover right-0 top-0 border-border"
                      src={getLessonImage(lesson.title)}
                      alt={lesson.title}
                      aria-hidden="true"
                    />
                  </AccordionContent>
                </AccordionItem>
              ))}
            </Accordion>
          </div>
        </div>
      )}

      {/* Exercises view — sentences one by one */}
      {subView === 'exercises' && selectedLesson && (
        <div className="exercises-view">
          <button className="back-btn back-btn--topleft" onClick={handleSubBack}>←</button>
          <div className="exercises-header">
            <div>
              <h2 className="exercises-title">{selectedLesson.title}</h2>
              <p className="exercises-subtitle">{currentSentenceIdx + 1} / {selectedLesson.sentences.length}</p>
            </div>
          </div>

          {/* Progress bar */}
          <div className="exercises-progress">
            <div className="exercises-progress__fill" style={{ width: `${((currentSentenceIdx + 1) / selectedLesson.sentences.length) * 100}%` }} />
          </div>

          <div className="exercises-card-area">
            <QuestionCard
              key={`${selectedLesson.id}-${currentSentenceIdx}`}
              difficulty={currentSentenceIdx === 0 ? 'easy' : currentSentenceIdx === 1 ? 'medium' : 'hard'}
              text={selectedLesson.sentences[currentSentenceIdx]!}
              onComplete={handleExerciseComplete}
              activeId={activeCardId}
              cardId={`exercise-${currentSentenceIdx}`}
              onRecordStart={setActiveCardId}
            />
          </div>
        </div>
      )}
    </div>
  );
}
