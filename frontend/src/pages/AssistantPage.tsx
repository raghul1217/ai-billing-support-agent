import { AlertTriangle, BookOpen, Bot, Send, ShieldAlert, User } from "lucide-react";
import { useEffect, useState } from "react";
import { api } from "../api/client";
import type { ChatResponse, Customer, SourceCitation } from "../types";

interface ChatEntry {
  role: "user" | "assistant";
  content: string;
  sources?: SourceCitation[];
  llm_mode?: string;
  guardrail_triggered?: boolean;
  latency_ms?: number;
}

const SUGGESTED_QUESTIONS = [
  "What is my current subscription plan?",
  "What is my latest invoice amount?",
  "Why is my invoice higher this month?",
  "How many API calls have I consumed?",
  "What is my remaining usage allowance?",
  "Is my latest invoice paid?",
  "What happens when my subscription expires?",
  "What are the billing policies for refunds?",
];

export function AssistantPage() {
  const [customers, setCustomers] = useState<Customer[]>([]);
  const [selectedCustomerId, setSelectedCustomerId] = useState<string>("CUST-1001");
  const [messages, setMessages] = useState<ChatEntry[]>([]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api
      .listCustomers()
      .then((list) => {
        setCustomers(list);
        if (list.length > 0) setSelectedCustomerId(list[0].customer_id);
      })
      .catch((err) => setError(err.message));
  }, []);

  useEffect(() => {
    if (!selectedCustomerId) return;
    setError(null);
    api
      .getChatHistory(selectedCustomerId)
      .then((hist) =>
        setMessages(
          hist.map((m) => ({
            role: m.role,
            content: m.content,
            llm_mode: m.llm_mode || undefined,
          }))
        )
      )
      .catch(() => setMessages([]));
  }, [selectedCustomerId]);

  const handleSend = async (text?: string) => {
    const query = (text ?? input).trim();
    if (!query || loading) return;
    setError(null);
    if (!text) setInput("");

    setMessages((prev) => [...prev, { role: "user", content: query }]);
    setLoading(true);
    try {
      const res: ChatResponse = await api.sendChat(selectedCustomerId, query);
      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          content: res.answer,
          sources: res.sources,
          llm_mode: res.llm_mode,
          guardrail_triggered: res.guardrail_triggered,
          latency_ms: res.latency_ms,
        },
      ]);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to reach AI assistant");
    } finally {
      setLoading(false);
    }
  };

  const activeCustomer = customers.find((c) => c.customer_id === selectedCustomerId);

  return (
    <div className="grid grid-cols-1 lg:grid-cols-4 gap-6 h-[calc(100vh-8.5rem)]">
      {/* Left sidebar: Customer Context & Suggested Prompts */}
      <div className="bg-white rounded-xl border border-slate-200 p-4 shadow-sm flex flex-col gap-4 overflow-y-auto">
        <div>
          <label className="block text-xs font-semibold uppercase text-slate-500 mb-1.5">
            Authenticated Customer Context
          </label>
          <select
            value={selectedCustomerId}
            onChange={(e) => setSelectedCustomerId(e.target.value)}
            className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm bg-white focus:outline-none focus:ring-2 focus:ring-blue-500"
          >
            {customers.map((c) => (
              <option key={c.customer_id} value={c.customer_id}>
                {c.customer_id} — {c.name}
              </option>
            ))}
          </select>
          {activeCustomer && (
            <div className="mt-2 p-2.5 rounded-lg bg-slate-50 border border-slate-100 text-xs space-y-0.5">
              <div className="font-medium text-navy-900">{activeCustomer.name}</div>
              <div className="text-slate-500">{activeCustomer.email}</div>
              <div className="text-slate-500">
                Status: <span className="font-medium">{activeCustomer.account_status}</span>
              </div>
            </div>
          )}
        </div>

        <div>
          <div className="text-xs font-semibold uppercase text-slate-500 mb-2">
            Suggested Billing Questions
          </div>
          <div className="space-y-1.5">
            {SUGGESTED_QUESTIONS.map((q) => (
              <button
                key={q}
                onClick={() => handleSend(q)}
                disabled={loading}
                className="w-full text-left text-xs px-3 py-2 rounded-lg border border-slate-200 hover:bg-blue-50 hover:border-blue-300 text-slate-700 transition-colors disabled:opacity-50"
              >
                {q}
              </button>
            ))}
          </div>
        </div>
      </div>

      {/* Chat Area */}
      <div className="lg:col-span-3 bg-white rounded-xl border border-slate-200 shadow-sm flex flex-col overflow-hidden">
        <div className="px-5 py-3.5 border-b border-slate-200 flex items-center justify-between bg-slate-50">
          <div className="flex items-center gap-2">
            <Bot className="h-4 w-4 text-blue-600" />
            <span className="text-sm font-semibold text-navy-900">AI Billing Support Assistant</span>
          </div>
          <span className="text-xs text-slate-500 font-mono">
            Session isolated to {selectedCustomerId}
          </span>
        </div>

        <div className="flex-1 p-5 overflow-y-auto space-y-4">
          {messages.length === 0 && (
            <div className="text-center py-12 text-slate-400 text-sm">
              Ask a billing question or click a suggested prompt on the left.
            </div>
          )}

          {messages.map((m, idx) => (
            <div
              key={idx}
              className={`flex gap-3 ${m.role === "user" ? "justify-end" : "justify-start"}`}
            >
              {m.role === "assistant" && (
                <div className="h-8 w-8 rounded-full bg-navy-900 text-white flex items-center justify-center shrink-0">
                  <Bot className="h-4 w-4" />
                </div>
              )}
              <div
                className={`max-w-2xl rounded-xl px-4 py-3 text-sm ${
                  m.role === "user"
                    ? "bg-blue-600 text-white"
                    : m.guardrail_triggered
                    ? "bg-amber-50 border border-amber-200 text-amber-900"
                    : "bg-slate-100 text-slate-800"
                }`}
              >
                {m.guardrail_triggered && (
                  <div className="flex items-center gap-1.5 text-xs font-semibold text-amber-800 mb-1">
                    <ShieldAlert className="h-3.5 w-3.5" />
                    Security Guardrail Triggered
                  </div>
                )}
                <div className="whitespace-pre-wrap leading-relaxed">{m.content}</div>

                {m.sources && m.sources.length > 0 && (
                  <div className="mt-3 pt-2.5 border-t border-slate-200/70 space-y-1.5">
                    <div className="flex items-center gap-1 text-[11px] font-semibold text-slate-500 uppercase">
                      <BookOpen className="h-3 w-3" />
                      RAG Policy Citations
                    </div>
                    {m.sources.map((s, sIdx) => (
                      <div
                        key={sIdx}
                        className="text-xs bg-white rounded-lg p-2 border border-slate-200 text-slate-600"
                      >
                        <div className="flex justify-between font-medium text-navy-900">
                          <span>{s.document}</span>
                          <span className="font-mono text-[11px] text-blue-600">
                            score: {s.relevance_score}
                          </span>
                        </div>
                        <p className="text-[11px] text-slate-500 mt-0.5 line-clamp-2">{s.excerpt}</p>
                      </div>
                    ))}
                  </div>
                )}

                {m.role === "assistant" && (m.llm_mode || m.latency_ms !== undefined) && (
                  <div className="mt-2 text-[11px] text-slate-400 flex gap-3">
                    {m.llm_mode && <span>mode: {m.llm_mode}</span>}
                    {m.latency_ms !== undefined && <span>{m.latency_ms} ms</span>}
                  </div>
                )}
              </div>
              {m.role === "user" && (
                <div className="h-8 w-8 rounded-full bg-blue-100 text-blue-700 flex items-center justify-center shrink-0">
                  <User className="h-4 w-4" />
                </div>
              )}
            </div>
          ))}

          {loading && (
            <div className="text-xs text-slate-500 italic">Assistant is retrieving billing context...</div>
          )}

          {error && (
            <div className="p-3 rounded-lg bg-rose-50 border border-rose-200 text-rose-700 text-xs flex items-center gap-2">
              <AlertTriangle className="h-4 w-4 shrink-0" />
              {error}
            </div>
          )}
        </div>

        <form
          onSubmit={(e) => {
            e.preventDefault();
            handleSend();
          }}
          className="p-4 border-t border-slate-200 flex gap-2"
        >
          <input
            type="text"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder="Ask about your plan, invoice, usage, or billing policies..."
            className="flex-1 rounded-lg border border-slate-300 px-3.5 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
          />
          <button
            type="submit"
            disabled={loading || !input.trim()}
            className="px-4 py-2 rounded-lg bg-blue-600 hover:bg-blue-700 text-white text-sm font-medium flex items-center gap-2 disabled:opacity-50"
          >
            <Send className="h-4 w-4" />
            Send
          </button>
        </form>
      </div>
    </div>
  );
}
