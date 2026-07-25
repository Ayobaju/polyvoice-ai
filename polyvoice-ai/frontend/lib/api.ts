/**
 * Thin typed fetch client for the PolyVoice AI backend.
 * NEXT_PUBLIC_API_URL must point at the deployed FastAPI backend
 * (see root README for why this can't be a Vercel serverless function).
 */
const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export interface Translation {
  id: string;
  target_language: string;
  text: string;
  created_at: string;
}

export interface Transcript {
  id: string;
  title: string;
  source_type: string;
  detected_language: string | null;
  text: string | null;
  status: string;
  created_at: string;
  translations: Translation[];
}

function authHeaders(token: string | null): HeadersInit {
  return token ? { Authorization: `Bearer ${token}` } : {};
}

async function handle<T>(res: Response): Promise<T> {
  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    throw new Error(body.detail || `Request failed with ${res.status}`);
  }
  return res.json();
}

export const api = {
  async register(email: string, password: string, full_name?: string) {
    const res = await fetch(`${API_URL}/api/auth/register`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ email, password, full_name }),
    });
    return handle<{ id: string; email: string }>(res);
  },

  async login(email: string, password: string) {
    const form = new URLSearchParams();
    form.set("username", email);
    form.set("password", password);
    const res = await fetch(`${API_URL}/api/auth/login`, {
      method: "POST",
      headers: { "Content-Type": "application/x-www-form-urlencoded" },
      body: form,
    });
    return handle<{ access_token: string; token_type: string }>(res);
  },

  async uploadTranscript(token: string, file: File, title: string, languageHint?: string) {
    const form = new FormData();
    form.set("file", file);
    form.set("title", title);
    if (languageHint) form.set("language_hint", languageHint);
    const res = await fetch(`${API_URL}/api/transcribe`, {
      method: "POST",
      headers: authHeaders(token),
      body: form,
    });
    return handle<Transcript>(res);
  },

  async listTranscripts(token: string) {
    const res = await fetch(`${API_URL}/api/transcribe`, { headers: authHeaders(token) });
    return handle<Transcript[]>(res);
  },

  async getTranscript(token: string, id: string) {
    const res = await fetch(`${API_URL}/api/transcribe/${id}`, { headers: authHeaders(token) });
    return handle<Transcript>(res);
  },

  async translate(token: string, transcriptId: string, targetLanguages: string[]) {
    const res = await fetch(`${API_URL}/api/translate`, {
      method: "POST",
      headers: { "Content-Type": "application/json", ...authHeaders(token) },
      body: JSON.stringify({ transcript_id: transcriptId, target_languages: targetLanguages }),
    });
    return handle<Transcript>(res);
  },

  exportUrl(transcriptId: string, format: string) {
    return `${API_URL}/api/export/${transcriptId}/${format}`;
  },

  async enrich(token: string, transcriptId: string, features: string[]) {
    const res = await fetch(`${API_URL}/api/ai/enrich`, {
      method: "POST",
      headers: { "Content-Type": "application/json", ...authHeaders(token) },
      body: JSON.stringify({ transcript_id: transcriptId, features }),
    });
    return handle<Record<string, unknown>>(res);
  },
};

export const SUPPORTED_LANGUAGES = [
  { code: "en", label: "English" },
  { code: "yo", label: "Yoruba" },
  { code: "ig", label: "Igbo" },
  { code: "ha", label: "Hausa" },
  { code: "fr", label: "French" },
  { code: "de", label: "German" },
];
