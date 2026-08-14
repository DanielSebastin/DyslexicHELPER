import { useRef, useState } from 'react';

interface PdfUploaderProps {
  onPdfUploaded: (fileName: string, sentences: string[]) => void;
}

const API_BASE = (import.meta as any).env?.VITE_API_BASE || "http://localhost:8000";

export default function PdfUploader({ onPdfUploaded }: PdfUploaderProps) {
  const fileInputRef = useRef<HTMLInputElement | null>(null);
  const [loading, setLoading] = useState(false);

  const handleFileChange = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setLoading(true);

    try {
      // Upload to backend → Textract extracts text
      const fd = new FormData();
      fd.append("file", file);
      const res = await fetch(`${API_BASE}/api/v1/training/materials/upload`, {
        method: "POST",
        headers: { Authorization: "Bearer dev-token" },
        body: fd,
      });
      if (!res.ok) throw new Error(await res.text());
      const data = await res.json();

      // Fetch chunks and turn into "sentences" for the reading view
      const matRes = await fetch(`${API_BASE}/api/v1/training/materials/${data.material_id}`, {
        headers: { Authorization: "Bearer dev-token" },
      });
      const matData = await matRes.json();
      const sentences = (matData.chunks || []).map((c: { preview: string }) => c.preview);

      onPdfUploaded(file.name, sentences.length > 0 ? sentences : ["PDF extracted but no readable text found."]);
    } catch (err: any) {
      alert("PDF upload failed: " + (err?.message || err));
    } finally {
      setLoading(false);
      if (fileInputRef.current) fileInputRef.current.value = '';
    }
  };

  return (
    <div className="pdf-upload-panel">
      <div className="pdf-upload-box" onClick={() => !loading && fileInputRef.current?.click()}>
        {loading ? (
          <>
            <div className="pdf-upload-icon" style={{ animation: 'spin 1s linear infinite' }}>⏳</div>
            <p className="pdf-upload-text">Extracting text…</p>
          </>
        ) : (
          <>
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
          </>
        )}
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
