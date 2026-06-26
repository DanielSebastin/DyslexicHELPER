import { useState } from 'react';
import PdfSentenceCard from './PdfSentenceCard';

interface PdfReadingViewProps {
  sentences: string[];
  fileName: string;
  onBack: () => void;
}

export default function PdfReadingView({ sentences, fileName, onBack }: PdfReadingViewProps) {
  const [currentIdx, setCurrentIdx] = useState(0);
  const [activeCardId, setActiveCardId] = useState<string | null>(null);

  const handleSentenceComplete = () => {
    if (currentIdx < sentences.length - 1) {
      setCurrentIdx(prev => prev + 1);
    }
  };

  return (
    <div className="pdf-reading-view">
      <button className="back-btn back-btn--topleft" onClick={onBack}>←</button>

      <div className="pdf-reading-header">
        <h2 className="pdf-reading-title">{fileName}</h2>
        <p className="pdf-reading-subtitle">{currentIdx + 1} / {sentences.length}</p>
      </div>

      <div className="pdf-reading-progress">
        <div className="pdf-reading-progress__fill" style={{ width: `${((currentIdx + 1) / sentences.length) * 100}%` }} />
      </div>

      <div className="pdf-reading-card-area">
        <PdfSentenceCard
          key={`pdf-${currentIdx}`}
          text={sentences[currentIdx]!}
          onComplete={handleSentenceComplete}
          activeId={activeCardId}
          cardId={`pdf-${currentIdx}`}
          onRecordStart={setActiveCardId}
        />
      </div>
    </div>
  );
}
