// API client for the LexiVox orchestrator backend.

const API_BASE =
  (import.meta as any).env?.VITE_API_BASE || "http://localhost:8000";

const AUTH = { Authorization: "Bearer dev-token" };

export interface JourneyState {
  phase: string;
  level_id: string;
  lesson_index: number;
  exercise_index: number;
  session_id: string | null;
  sentences: { difficulty: string; text: string }[] | null;
  sentences_scored: string[];
  aggregated_scores: Record<string, number> | null;
  focus_parameters: string[] | null;
  level_summary: {
    level: string;
    improvements: { parameter: string; before: number; after: number; delta: number }[];
    declines: { parameter: string; before: number; after: number; delta: number }[];
    message: string;
  } | null;
  lessons: string[] | null;
  level_selected: boolean;
  exercises: {
    type?: string;
    difficulty?: string;
    target_parameter?: string;
    content?: { instruction?: string; target_word?: string; expected_response?: string };
    rationale?: string;
  }[] | null;
  current_exercise_id: string | null;
  pending_input: string | null;
  last_action: string;
  last_agent: string;
  flags: string[];
}

async function req(method: string, path: string, body?: any, form?: boolean) {
  const opts: RequestInit = { method, headers: { ...AUTH } };
  if (body && !form) {
    (opts.headers as any)["Content-Type"] = "application/json";
    opts.body = JSON.stringify(body);
  } else if (body && form) {
    opts.body = body as FormData;
  }
  const res = await fetch(API_BASE + path, opts);
  const text = await res.text();
  let json: any;
  try { json = JSON.parse(text); } catch { json = text; }
  if (!res.ok) {
    const msg = typeof json === "object" ? JSON.stringify(json) : json;
    throw new Error(msg);
  }
  return json;
}

export const api = {
  start: (p: { domain: string; grade: string; age: number; language: string; level_id?: string }) =>
    req("POST", "/api/v1/journey/start", p) as Promise<JourneyState>,

  getState: () => req("GET", "/api/v1/journey/state") as Promise<JourneyState>,

  submitAudio: (blob: Blob) => {
    // Derive file extension from the blob's mime type so the backend picks
    // the correct Transcribe MediaFormat.
    const type = blob.type || "audio/webm";
    let ext = "webm";
    if (type.includes("ogg")) ext = "ogg";
    else if (type.includes("wav")) ext = "wav";
    else if (type.includes("mp4") || type.includes("m4a")) ext = "mp4";
    else if (type.includes("mpeg") || type.includes("mp3")) ext = "mp3";
    const fd = new FormData();
    fd.append("file", new File([blob], `rec.${ext}`, { type }));
    return req("POST", "/api/v1/journey/submit-audio", fd, true) as Promise<{
      transcript: string;
      scores: Record<string, number>;
      flags: string[];
      state: JourneyState;
    }>;
  },

  selectLevel: (level: number) =>
    req("POST", `/api/v1/journey/select-level/${level}`, {}) as Promise<JourneyState>,

  metaDecide: () =>
    req("POST", "/api/v1/journey/meta-decide", {}) as Promise<{ recommended_action: string; state: JourneyState }>,
};

// --- Audio recording helper ---

export class AudioRecorder {
  private recorder: MediaRecorder | null = null;
  private stream: MediaStream | null = null;
  private chunks: Blob[] = [];

  async start(): Promise<void> {
    this.stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    this.chunks = [];
    this.recorder = new MediaRecorder(this.stream, { mimeType: "audio/webm" });
    this.recorder.ondataavailable = (e) => this.chunks.push(e.data);
    this.recorder.start();
  }

  stop(): Promise<Blob> {
    return new Promise((resolve) => {
      if (!this.recorder) return resolve(new Blob());
      this.recorder.onstop = () => {
        const blob = new Blob(this.chunks, { type: "audio/webm" });
        this.stream?.getTracks().forEach((t) => t.stop());
        resolve(blob);
      };
      this.recorder.stop();
    });
  }
}
