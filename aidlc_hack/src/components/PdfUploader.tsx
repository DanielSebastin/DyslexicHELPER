import { useRef } from 'react';

interface PdfUploaderProps {
  onPdfUploaded: (fileName: string, sentences: string[]) => void;
}

// Hardcoded sentences that would come from PDF extraction
const samplePdfSentences = [
  'The quick brown fox jumps over the lazy dog near the riverbank.',
  'Every morning the children gather in the schoolyard before the bell rings.',
  'Scientists have discovered that reading aloud improves memory retention significantly.',
  'The colorful butterflies danced gracefully above the field of wildflowers.',
  'Learning a new language opens doors to understanding different cultures and perspectives.',
];

export default function PdfUploader({ onPdfUploaded }: PdfUploaderProps) {
  const fileInputRef = useRef<HTMLInputElement | null>(null);

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    // In production, parse the PDF here
    onPdfUploaded(file.name, samplePdfSentences);
    if (fileInputRef.current) fileInputRef.current.value = '';
  };

  return (
    <div className="pdf-upload-panel">
      <div className="pdf-upload-box" onClick={() => fileInputRef.current?.click()}>
        <div className="pdf-upload-icon">
          <svg xmlns="http://www.w3.org/2000/svg" width="48" height="48" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round">
            <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" />
            <polyline points="14 2 14 8 20 8" />
            <line x1="12" x2="12" y1="18" y2="12" />
            <line x1="9" x2="15" y1="15" y2="15" />
          </svg>
        </div>
        <p className="pdf-upload-text">Upload a PDF</p>
        <p className="pdf-upload-hint">Drop or click to select a file</p>
      </div>
      <input
        ref={fileInputRef}
        type="file"
        accept=".pdf"
        className="hidden"
        onChange={handleFileChange}
      />
    </div>
  );
}
