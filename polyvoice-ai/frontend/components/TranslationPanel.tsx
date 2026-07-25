"use client";

import { useState } from "react";
import { Languages, Loader2 } from "lucide-react";
import type { Transcript } from "@/lib/api";
import { SUPPORTED_LANGUAGES } from "@/lib/api";

interface Props {
  transcript: Transcript | null;
  onTranslate: (targetLanguages: string[]) => Promise<void>;
  translating?: boolean;
}

export function TranslationPanel({ transcript, onTranslate, translating }: Props) {
  const [selected, setSelected] = useState<string[]>([]);

  function toggle(code: string) {
    setSelected((prev) => (prev.includes(code) ? prev.filter((c) => c !== code) : [...prev, code]));
  }

  return (
    <div className="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-6 shadow-sm h-full flex flex-col">
      <div className="flex items-center gap-2 mb-4">
        <Languages size={18} className="text-brand-500" />
        <h2 className="font-semibold text-slate-800 dark:text-slate-100">Translation</h2>
      </div>

      <div className="flex flex-wrap gap-2 mb-4">
        {SUPPORTED_LANGUAGES.map((lang) => (
          <button
            key={lang.code}
            onClick={() => toggle(lang.code)}
            className={`focus-ring rounded-full px-3 py-1.5 text-xs font-medium transition-colors ${
              selected.includes(lang.code)
                ? "bg-brand-500 text-white"
                : "bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-300 hover:bg-slate-200 dark:hover:bg-slate-700"
            }`}
          >
            {lang.label}
          </button>
        ))}
      </div>

      <button
        disabled={!transcript?.text || selected.length === 0 || translating}
        onClick={() => onTranslate(selected)}
        className="focus-ring mb-4 flex items-center justify-center gap-2 rounded-lg bg-brand-500 px-4 py-2 text-sm font-medium text-white hover:bg-brand-600 disabled:opacity-40"
      >
        {translating && <Loader2 size={14} className="animate-spin" />}
        Translate
      </button>

      <div className="flex-1 space-y-4 overflow-y-auto">
        {transcript?.translations?.length ? (
          transcript.translations.map((t) => (
            <div key={t.id} className="rounded-lg bg-slate-50 dark:bg-slate-800/60 p-3">
              <span className="text-xs font-semibold uppercase text-brand-500">
                {SUPPORTED_LANGUAGES.find((l) => l.code === t.target_language)?.label ?? t.target_language}
              </span>
              <p className="mt-1 text-sm text-slate-700 dark:text-slate-300 whitespace-pre-wrap">{t.text}</p>
            </div>
          ))
        ) : (
          <p className="text-sm text-slate-400 dark:text-slate-600">
            Select target languages above and click Translate.
          </p>
        )}
      </div>
    </div>
  );
}
