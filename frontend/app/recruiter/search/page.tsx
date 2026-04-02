"use client";
import { useState } from "react";
import { Header } from "@/components/layout/Header";
import { api } from "@/lib/api";
import { Search, Loader2, User } from "lucide-react";

interface SearchResult {
  id: string;
  name: string;
  email?: string;
  summary?: string;
  years_experience: number;
  score?: number;
}

export default function TalentSearchPage() {
  const [query, setQuery] = useState("");
  const [results, setResults] = useState<SearchResult[]>([]);
  const [isSearching, setIsSearching] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [searched, setSearched] = useState(false);

  const handleSearch = async () => {
    if (!query.trim()) return;
    setIsSearching(true);
    setError(null);
    try {
      const data = await api.searchCandidates(query, 10);
      setResults((data as { results: SearchResult[] }).results || []);
      setSearched(true);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Search failed");
    } finally {
      setIsSearching(false);
    }
  };

  return (
    <div className="flex flex-col h-full">
      <Header title="Talent Search" subtitle="Semantic search with bi-encoder + cross-encoder reranking" />
      <main className="flex-1 overflow-y-auto p-6">
        <div className="max-w-3xl space-y-6">
          <div className="rounded-xl border bg-white p-6">
            <div className="flex gap-3">
              <input
                className="flex-1 rounded-lg border px-4 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-primary"
                placeholder="Search for candidates e.g. 'Senior React engineer with fintech experience'"
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                onKeyDown={(e) => e.key === "Enter" && handleSearch()}
              />
              <button
                onClick={handleSearch}
                disabled={!query.trim() || isSearching}
                className="inline-flex items-center gap-2 rounded-lg bg-blue-600 px-4 py-2.5 text-sm font-medium text-white hover:bg-blue-700 disabled:opacity-50 transition-colors"
              >
                {isSearching ? <Loader2 className="h-4 w-4 animate-spin" /> : <Search className="h-4 w-4" />}
                Search
              </button>
            </div>
            {error && <p className="text-xs text-red-600 mt-2">{error}</p>}
          </div>

          {searched && results.length === 0 && (
            <div className="text-center py-12 text-muted-foreground text-sm">
              No candidates found. Try a different search query.
            </div>
          )}

          {results.length > 0 && (
            <div className="space-y-3">
              <p className="text-xs text-muted-foreground">{results.length} candidates found (reranked)</p>
              {results.map((c, i) => (
                <div key={c.id} className="rounded-xl border bg-white p-5 flex gap-4">
                  <div className="flex-shrink-0 rounded-full bg-blue-100 h-10 w-10 flex items-center justify-center">
                    <User className="h-5 w-5 text-blue-600" />
                  </div>
                  <div className="flex-1 min-w-0">
                    <div className="flex items-center gap-2 mb-1">
                      <span className="font-medium text-sm">{c.name}</span>
                      <span className="inline-flex items-center rounded-full bg-blue-50 px-2 py-0.5 text-xs font-medium text-blue-700">
                        Rank #{i + 1}
                      </span>
                      {c.score && (
                        <span className="text-xs text-muted-foreground">
                          Score: {typeof c.score === "number" ? c.score.toFixed(2) : c.score}
                        </span>
                      )}
                    </div>
                    <p className="text-xs text-muted-foreground mb-1">{c.email}</p>
                    <p className="text-sm text-foreground line-clamp-2">{c.summary || "No summary available"}</p>
                    <p className="text-xs text-muted-foreground mt-1">{c.years_experience} years experience</p>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </main>
    </div>
  );
}
