"use client";

import { useState } from "react";

type CommitMemory = {
  id: string;
  repo: string;
  commit_hash: string;
  author: string;
  branch: string;
  summary: string;
  reason: string;
  diff: string;
  changed_files: string[];
  timestamp: string;
  score?: number;
};

type SearchResponse = {
  answer: string;
  memories: CommitMemory[];
};

const API_BASE = process.env.NEXT_PUBLIC_API_BASE || "http://localhost:8000";

export default function HomePage() {
  const [query, setQuery] = useState("");
  const [repoFilter, setRepoFilter] = useState("");
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<SearchResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  const handleSearch = async () => {
    if (!query.trim()) return;
    setLoading(true);
    setError(null);

    try {
      const res = await fetch(`${API_BASE}/search`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          query,
          repo: repoFilter || null,
          top_k: 5,
        }),
      });

      if (!res.ok) {
        throw new Error(`API error: ${res.status}`);
      }

      const data = (await res.json()) as SearchResponse;
      setResult(data);
    } catch (e: any) {
      console.error(e);
      setError(e.message || "Unknown error");
    } finally {
      setLoading(false);
    }
  };

  return (
    <main className="min-h-screen bg-slate-950 text-slate-100 flex flex-col items-center">
      <div className="w-full max-w-5xl px-4 py-8">
        <header className="mb-8">
          <h1 className="text-3xl font-bold mb-2">Code Memory</h1>
          <p className="text-slate-400">
            Ask your repo <span className="font-semibold">why</span> changes were made.
          </p>
        </header>

        <section className="mb-6 rounded-2xl border border-slate-800 bg-slate-900/60 p-4">
          <div className="flex flex-col gap-3">
            <input
              type="text"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder='e.g. "Why did we switch from Redis to DynamoDB?"'
              className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-sm outline-none focus:border-sky-500"
            />
            <div className="flex gap-3 items-center">
              <input
                type="text"
                value={repoFilter}
                onChange={(e) => setRepoFilter(e.target.value)}
                placeholder="Optional: repo name filter"
                className="flex-1 rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-sm outline-none focus:border-sky-500"
              />
              <button
                onClick={handleSearch}
                disabled={loading}
                className="rounded-xl px-4 py-2 text-sm font-medium border border-sky-500 bg-sky-600/90 hover:bg-sky-500 disabled:opacity-60"
              >
                {loading ? "Searching..." : "Ask"}
              </button>
            </div>
          </div>
        </section>

        {error && (
          <div className="mb-4 rounded-xl border border-red-500/60 bg-red-950/40 px-3 py-2 text-sm text-red-200">
            {error}
          </div>
        )}

        {result && (
          <div className="grid md:grid-cols-[2fr,3fr] gap-4">
            {/* Answer panel */}
            <section className="rounded-2xl border border-slate-800 bg-slate-900/60 p-4">
              <h2 className="text-lg font-semibold mb-2">Answer</h2>
              <p className="text-sm leading-relaxed whitespace-pre-wrap text-slate-100">
                {result.answer}
              </p>
            </section>

            {/* Memories list */}
            <section className="rounded-2xl border border-slate-800 bg-slate-900/60 p-4">
              <h2 className="text-lg font-semibold mb-2">Relevant Memories</h2>
              <div className="space-y-3 max-h-[32rem] overflow-auto pr-1">
                {result.memories.length === 0 && (
                  <p className="text-sm text-slate-500">No memories found.</p>
                )}
                {result.memories.map((m) => (
                  <article
                    key={m.id}
                    className="rounded-xl border border-slate-800 bg-slate-950/70 p-3 text-sm"
                  >
                    <div className="flex justify-between items-center mb-1">
                      <div className="flex gap-2 items-center">
                        <span className="font-mono text-xs bg-slate-800 px-2 py-0.5 rounded-full">
                          {m.commit_hash.slice(0, 7)}
                        </span>
                        <span className="text-xs text-slate-400">
                          {m.author}
                        </span>
                      </div>
                      <span className="text-xs text-slate-500">
                        {new Date(m.timestamp).toLocaleString()}
                      </span>
                    </div>
                    <p className="font-medium mb-1">{m.summary}</p>
                    <p className="text-slate-300 whitespace-pre-line mb-1">
                      {m.reason}
                    </p>
                    <p className="text-xs text-slate-500">
                      Files: {m.changed_files.join(", ")}
                    </p>
                    {m.score !== undefined && (
                      <p className="text-xs text-slate-500 mt-1">
                        Similarity: {m.score.toFixed(3)}
                      </p>
                    )}
                  </article>
                ))}
              </div>
            </section>
          </div>
        )}
      </div>
    </main>
  );
}
