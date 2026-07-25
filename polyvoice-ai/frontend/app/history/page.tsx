"use client";

import { useEffect, useMemo, useState } from "react";
import { useRouter } from "next/navigation";
import { Search, FileText } from "lucide-react";
import { Navbar } from "@/components/Navbar";
import { useAuth } from "@/lib/auth-context";
import { api, Transcript } from "@/lib/api";

export default function HistoryPage() {
  const { token, isReady } = useAuth();
  const router = useRouter();
  const [transcripts, setTranscripts] = useState<Transcript[]>([]);
  const [query, setQuery] = useState("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (isReady && !token) router.replace("/login");
  }, [isReady, token, router]);

  useEffect(() => {
    if (!token) return;
    api
      .listTranscripts(token)
      .then(setTranscripts)
      .finally(() => setLoading(false));
  }, [token]);

  const filtered = useMemo(
    () =>
      transcripts.filter(
        (t) =>
          t.title.toLowerCase().includes(query.toLowerCase()) ||
          (t.text ?? "").toLowerCase().includes(query.toLowerCase())
      ),
    [transcripts, query]
  );

  if (!isReady || !token) return null;

  return (
    <div className="min-h-screen bg-slate-50 dark:bg-slate-950">
      <Navbar />
      <main className="mx-auto max-w-4xl px-4 py-8 space-y-6">
        <h1 className="text-2xl font-semibold text-slate-800 dark:text-slate-100">History</h1>

        <div className="relative">
          <Search size={16} className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400" />
          <input
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Search transcripts..."
            className="focus-ring w-full rounded-lg border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 py-2.5 pl-10 pr-3 text-sm"
          />
        </div>

        {loading ? (
          <p className="text-sm text-slate-400">Loading...</p>
        ) : filtered.length === 0 ? (
          <p className="text-sm text-slate-400">No transcripts found.</p>
        ) : (
          <ul className="space-y-3">
            {filtered.map((t) => (
              <li
                key={t.id}
                className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4 shadow-sm"
              >
                <div className="flex items-center gap-2">
                  <FileText size={16} className="text-brand-500" />
                  <span className="font-medium text-slate-800 dark:text-slate-100">{t.title}</span>
                  <span className="ml-auto text-xs text-slate-400">
                    {new Date(t.created_at).toLocaleString()}
                  </span>
                </div>
                <p className="mt-2 line-clamp-2 text-sm text-slate-500 dark:text-slate-400">{t.text}</p>
              </li>
            ))}
          </ul>
        )}
      </main>
    </div>
  );
}
