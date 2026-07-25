"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { Download, Sparkles } from "lucide-react";
import { Navbar } from "@/components/Navbar";
import { Recorder } from "@/components/Recorder";
import { TranscriptPanel } from "@/components/TranscriptPanel";
import { TranslationPanel } from "@/components/TranslationPanel";
import { useAuth } from "@/lib/auth-context";
import { api, Transcript } from "@/lib/api";

const EXPORT_FORMATS = ["txt", "pdf", "docx", "srt", "vtt"];

export default function DashboardPage() {
  const { token, isReady } = useAuth();
  const router = useRouter();
  const [transcript, setTranscript] = useState<Transcript | null>(null);
  const [transcribing, setTranscribing] = useState(false);
  const [translating, setTranslating] = useState(false);
  const [summary, setSummary] = useState<string | null>(null);

  useEffect(() => {
    if (isReady && !token) router.replace("/login");
  }, [isReady, token, router]);

  async function handleAudio(file: File) {
    if (!token) return;
    setTranscribing(true);
    setSummary(null);
    try {
      const result = await api.uploadTranscript(token, file, file.name);
      setTranscript(result);
    } catch (err) {
      alert(err instanceof Error ? err.message : "Transcription failed");
    } finally {
      setTranscribing(false);
    }
  }

  async function handleTranslate(targetLanguages: string[]) {
    if (!token || !transcript) return;
    setTranslating(true);
    try {
      const updated = await api.translate(token, transcript.id, targetLanguages);
      setTranscript(updated);
    } catch (err) {
      alert(err instanceof Error ? err.message : "Translation failed");
    } finally {
      setTranslating(false);
    }
  }

  async function handleSummarize() {
    if (!token || !transcript) return;
    try {
      const result = await api.enrich(token, transcript.id, ["summary"]);
      setSummary(String(result.summary ?? ""));
    } catch (err) {
      alert(err instanceof Error ? err.message : "Summarization failed");
    }
  }

  if (!isReady || !token) return null;

  return (
    <div className="min-h-screen bg-slate-50 dark:bg-slate-950">
      <Navbar />
      <main className="mx-auto max-w-6xl px-4 py-8 space-y-6">
        <div>
          <h1 className="text-2xl font-semibold text-slate-800 dark:text-slate-100">Dashboard</h1>
          <p className="text-sm text-slate-500 dark:text-slate-400">
            Record live speech or upload an audio file to transcribe and translate it.
          </p>
        </div>

        <Recorder onRecordingComplete={handleAudio} onFileSelected={handleAudio} disabled={transcribing} />

        <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
          <TranscriptPanel transcript={transcript} loading={transcribing} />
          <TranslationPanel transcript={transcript} onTranslate={handleTranslate} translating={translating} />
        </div>

        {transcript?.text && (
          <div className="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-6 shadow-sm">
            <div className="flex flex-wrap items-center gap-3">
              <span className="text-sm font-medium text-slate-600 dark:text-slate-300">Export as:</span>
              {EXPORT_FORMATS.map((fmt) => (
                <a
                  key={fmt}
                  href={transcript ? `${api.exportUrl(transcript.id, fmt)}` : "#"}
                  className="focus-ring flex items-center gap-1.5 rounded-full border border-slate-200 dark:border-slate-700 px-3 py-1.5 text-xs font-medium text-slate-600 dark:text-slate-300 hover:bg-slate-50 dark:hover:bg-slate-800"
                >
                  <Download size={13} />
                  {fmt.toUpperCase()}
                </a>
              ))}

              <button
                onClick={handleSummarize}
                className="focus-ring ml-auto flex items-center gap-1.5 rounded-full bg-brand-50 dark:bg-brand-700/20 px-3 py-1.5 text-xs font-medium text-brand-600 dark:text-brand-400 hover:bg-brand-100"
              >
                <Sparkles size={13} />
                Summarize
              </button>
            </div>

            {summary && (
              <p className="mt-4 rounded-lg bg-slate-50 dark:bg-slate-800/60 p-3 text-sm text-slate-700 dark:text-slate-300">
                {summary}
              </p>
            )}
          </div>
        )}
      </main>
    </div>
  );
}
