"use client";

import { FileText, Loader2 } from "lucide-react";
import type { Transcript } from "@/lib/api";

interface Props {
  transcript: Transcript | null;
  loading?: boolean;
}

export function TranscriptPanel({ transcript, loading }: Props) {
  return (
    <div className="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-6 shadow-sm h-full flex flex-col">
      <div className="flex items-center gap-2 mb-4">
        <FileText size={18} className="text-brand-500" />
        <h2 className="font-semibold text-slate-800 dark:text-slate-100">Transcript</h2>
        {transcript?.detected_language && (
          <span className="ml-auto rounded-full bg-brand-50 dark:bg-brand-700/20 px-2.5 py-0.5 text-xs font-medium text-brand-600 dark:text-brand-400">
            {transcript.detected_language.toUpperCase()}
          </span>
        )}
      </div>

      <div className="flex-1 overflow-y-auto text-sm leading-relaxed text-slate-700 dark:text-slate-300 min-h-[160px]">
        {loading ? (
          <div className="flex items-center gap-2 text-slate-400">
            <Loader2 size={16} className="animate-spin" />
            Transcribing audio...
          </div>
        ) : transcript?.text ? (
          <p className="whitespace-pre-wrap">{transcript.text}</p>
        ) : (
          <p className="text-slate-400 dark:text-slate-600">
            Record or upload audio to see the transcript here.
          </p>
        )}
      </div>
    </div>
  );
}
