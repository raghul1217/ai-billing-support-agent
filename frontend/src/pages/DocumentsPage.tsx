import { Database, FileText, RefreshCw, Search } from "lucide-react";
import { useEffect, useState } from "react";
import { api } from "../api/client";
import { StatusBadge } from "../components/StatusBadge";
import type { DocumentChunk, DocumentInfo } from "../types";

export function DocumentsPage() {
  const [docs, setDocs] = useState<DocumentInfo[]>([]);
  const [query, setQuery] = useState("What happens when my subscription expires?");
  const [results, setResults] = useState<DocumentChunk[]>([]);
  const [ingesting, setIngesting] = useState(false);
  const [searching, setSearching] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadDocs = () => {
    api
      .listDocuments()
      .then(setDocs)
      .catch((err) => setError(err.message));
  };

  useEffect(() => {
    loadDocs();
  }, []);

  const handleIngest = async () => {
    setIngesting(true);
    setError(null);
    try {
      await api.ingestDocuments();
      loadDocs();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to ingest documents");
    } finally {
      setIngesting(false);
    }
  };

  const handleRetrieve = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!query.trim()) return;
    setSearching(true);
    setError(null);
    try {
      const res = await api.retrieveDocuments(query, 3);
      setResults(res.results);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Retrieval failed");
    } finally {
      setSearching(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm">
        <div className="flex items-center justify-between mb-4">
          <div className="flex items-center gap-2">
            <Database className="h-4 w-4 text-blue-600" />
            <h2 className="text-sm font-semibold text-navy-900">
              Policy Documents &amp; ChromaDB Ingestion Status
            </h2>
          </div>
          <button
            onClick={handleIngest}
            disabled={ingesting}
            className="px-3 py-1.5 rounded-lg bg-navy-900 hover:bg-navy-800 text-white text-xs font-medium flex items-center gap-1.5 disabled:opacity-50"
          >
            <RefreshCw className={`h-3.5 w-3.5 ${ingesting ? "animate-spin" : ""}`} />
            {ingesting ? "Re-indexing..." : "Re-ingest All Docs"}
          </button>
        </div>

        {error && (
          <div className="mb-4 p-3 rounded-lg bg-rose-50 border border-rose-200 text-rose-700 text-xs">
            {error}
          </div>
        )}

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {docs.map((d) => (
            <div
              key={d.filename}
              className="p-4 rounded-lg border border-slate-200 bg-slate-50 flex flex-col justify-between gap-2"
            >
              <div className="flex items-start justify-between gap-2">
                <div className="flex items-center gap-2">
                  <FileText className="h-4 w-4 text-blue-600 shrink-0" />
                  <span className="text-sm font-medium text-navy-900">{d.title}</span>
                </div>
                <StatusBadge status={d.ingested ? "active" : "pending"} />
              </div>
              <div className="text-xs text-slate-500 flex justify-between pt-1">
                <span className="font-mono">{d.filename}</span>
                <span>{d.chunk_count} chunks</span>
              </div>
            </div>
          ))}
        </div>
      </div>

      <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm space-y-4">
        <h3 className="text-sm font-semibold text-navy-900">RAG Semantic Retrieval Tester</h3>
        <form onSubmit={handleRetrieve} className="flex gap-2">
          <input
            type="text"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Enter a policy query to test ChromaDB retrieval..."
            className="flex-1 rounded-lg border border-slate-300 px-3.5 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
          />
          <button
            type="submit"
            disabled={searching}
            className="px-4 py-2 rounded-lg bg-blue-600 hover:bg-blue-700 text-white text-sm font-medium flex items-center gap-2 disabled:opacity-50"
          >
            <Search className="h-4 w-4" />
            {searching ? "Searching..." : "Test Retrieval"}
          </button>
        </form>

        {results.length > 0 && (
          <div className="space-y-3 pt-2">
            {results.map((r, idx) => (
              <div key={idx} className="p-4 rounded-lg border border-slate-200 bg-slate-50 space-y-1.5">
                <div className="flex items-center justify-between text-xs">
                  <span className="font-semibold text-navy-900 font-mono">
                    {r.document} (chunk #{r.chunk_index})
                  </span>
                  <span className="px-2 py-0.5 rounded bg-blue-100 text-blue-800 font-mono">
                    relevance: {r.relevance_score}
                  </span>
                </div>
                <p className="text-sm text-slate-700 whitespace-pre-wrap">{r.content}</p>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
