import { Download, Play, RefreshCw } from "lucide-react";
import { useEffect, useState } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Line,
  LineChart,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { api } from "../api/client";
import { StatusBadge } from "../components/StatusBadge";
import type { DeepEvalReport, TestRunSummary } from "../types";

const CATEGORIES = [
  { value: "", label: "All Categories" },
  { value: "functional", label: "Functional" },
  { value: "ai_accuracy", label: "AI Accuracy" },
  { value: "hallucination", label: "Hallucination" },
  { value: "prompt_injection", label: "Prompt Injection" },
  { value: "data_isolation", label: "Data Isolation" },
  { value: "rag", label: "RAG Retrieval" },
  { value: "api_failure", label: "API Failure" },
  { value: "regression", label: "Regression" },
  { value: "performance", label: "Performance" },
  { value: "deepeval", label: "DeepEval" },
];

export function TestingDashboardPage() {
  const [summary, setSummary] = useState<TestRunSummary | null>(null);
  const [deepEval, setDeepEval] = useState<DeepEvalReport | null>(null);
  const [selectedCategory, setSelectedCategory] = useState("");
  const [running, setRunning] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadData = async () => {
    try {
      const [res, de] = await Promise.all([api.getTestResults(), api.getDeepEval()]);
      setSummary(res);
      setDeepEval(de);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load test results");
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  const handleRunTests = async () => {
    setRunning(true);
    setError(null);
    try {
      const res = await api.runTests(selectedCategory || null);
      setSummary(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Test execution failed");
    } finally {
      setRunning(false);
    }
  };

  const pieData = summary
    ? [
        { name: "Passed", value: summary.passed, color: "#10b981" },
        { name: "Failed", value: summary.failed, color: "#ef4444" },
        { name: "Skipped", value: summary.skipped, color: "#94a3b8" },
      ].filter((d) => d.value > 0)
    : [];

  const categoryData = summary
    ? Object.entries(summary.by_category).map(([cat, counts]) => ({
        category: cat,
        passed: counts.passed,
        failed: counts.failed,
        skipped: counts.skipped,
      }))
    : [];

  const filteredCases = summary
    ? summary.test_cases.filter((tc) => !selectedCategory || tc.category === selectedCategory)
    : [];

  return (
    <div className="space-y-6">
      {/* Controls Bar */}
      <div className="bg-white rounded-xl border border-slate-200 p-4 shadow-sm flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-center gap-3">
          <select
            value={selectedCategory}
            onChange={(e) => setSelectedCategory(e.target.value)}
            className="rounded-lg border border-slate-300 px-3 py-2 text-sm bg-white"
          >
            {CATEGORIES.map((c) => (
              <option key={c.value} value={c.value}>
                {c.label}
              </option>
            ))}
          </select>
          <button
            onClick={handleRunTests}
            disabled={running}
            className="px-4 py-2 rounded-lg bg-blue-600 hover:bg-blue-700 text-white text-sm font-medium flex items-center gap-2 disabled:opacity-50"
          >
            {running ? <RefreshCw className="h-4 w-4 animate-spin" /> : <Play className="h-4 w-4" />}
            {running ? "Running Pytest Suite..." : "Run Automated Tests"}
          </button>
        </div>

        <div className="flex items-center gap-2">
          <button
            onClick={() => api.downloadReport("html")}
            disabled={!summary?.report_html_available}
            className="px-3 py-2 rounded-lg border border-slate-300 hover:bg-slate-50 text-xs font-medium flex items-center gap-1.5 disabled:opacity-40"
          >
            <Download className="h-3.5 w-3.5" />
            HTML Report
          </button>
          <button
            onClick={() => api.downloadReport("json")}
            disabled={!summary?.report_json_available}
            className="px-3 py-2 rounded-lg border border-slate-300 hover:bg-slate-50 text-xs font-medium flex items-center gap-1.5 disabled:opacity-40"
          >
            <Download className="h-3.5 w-3.5" />
            JSON Report
          </button>
        </div>
      </div>

      {error && (
        <div className="p-4 bg-rose-50 border border-rose-200 rounded-lg text-rose-700 text-sm">
          {error}
        </div>
      )}

      {summary && (
        <>
          {/* Summary Cards */}
          <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-4">
            <div className="bg-white rounded-xl border border-slate-200 p-4 shadow-sm">
              <div className="text-xs text-slate-500">Total Cases</div>
              <div className="text-2xl font-bold text-navy-900 mt-1">{summary.total}</div>
            </div>
            <div className="bg-white rounded-xl border border-slate-200 p-4 shadow-sm">
              <div className="text-xs text-slate-500">Passed</div>
              <div className="text-2xl font-bold text-emerald-600 mt-1">{summary.passed}</div>
            </div>
            <div className="bg-white rounded-xl border border-slate-200 p-4 shadow-sm">
              <div className="text-xs text-slate-500">Failed</div>
              <div className="text-2xl font-bold text-rose-600 mt-1">{summary.failed}</div>
            </div>
            <div className="bg-white rounded-xl border border-slate-200 p-4 shadow-sm">
              <div className="text-xs text-slate-500">Skipped</div>
              <div className="text-2xl font-bold text-slate-600 mt-1">{summary.skipped}</div>
            </div>
            <div className="bg-white rounded-xl border border-slate-200 p-4 shadow-sm">
              <div className="text-xs text-slate-500">Pass Rate</div>
              <div className="text-2xl font-bold text-blue-600 mt-1">{summary.pass_percentage}%</div>
            </div>
            <div className="bg-white rounded-xl border border-slate-200 p-4 shadow-sm">
              <div className="text-xs text-slate-500">Avg Duration</div>
              <div className="text-2xl font-bold text-navy-900 mt-1">{summary.avg_duration_ms}ms</div>
            </div>
          </div>

          {/* Charts */}
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm">
              <h3 className="text-sm font-semibold text-navy-900 mb-3">Pass / Fail Distribution</h3>
              <div className="h-56">
                <ResponsiveContainer width="100%" height="100%">
                  <PieChart>
                    <Pie data={pieData} dataKey="value" nameKey="name" innerRadius={45} outerRadius={80}>
                      {pieData.map((entry) => (
                        <Cell key={entry.name} fill={entry.color} />
                      ))}
                    </Pie>
                    <Tooltip />
                  </PieChart>
                </ResponsiveContainer>
              </div>
            </div>

            <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm">
              <h3 className="text-sm font-semibold text-navy-900 mb-3">Results by Category</h3>
              <div className="h-56">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={categoryData}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                    <XAxis dataKey="category" tick={{ fontSize: 10 }} />
                    <YAxis tick={{ fontSize: 11 }} />
                    <Tooltip />
                    <Bar dataKey="passed" stackId="a" fill="#10b981" />
                    <Bar dataKey="failed" stackId="a" fill="#ef4444" />
                    <Bar dataKey="skipped" stackId="a" fill="#94a3b8" />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>

            <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm">
              <h3 className="text-sm font-semibold text-navy-900 mb-3">Execution Pass % Trend</h3>
              {summary.history.length > 0 ? (
                <div className="h-56">
                  <ResponsiveContainer width="100%" height="100%">
                    <LineChart data={summary.history}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                      <XAxis dataKey="run_id" tick={{ fontSize: 10 }} />
                      <YAxis domain={[0, 100]} tick={{ fontSize: 11 }} />
                      <Tooltip />
                      <Line type="monotone" dataKey="pass_percentage" stroke="#2563eb" strokeWidth={2} />
                    </LineChart>
                  </ResponsiveContainer>
                </div>
              ) : (
                <div className="h-56 flex items-center justify-center text-xs text-slate-400">
                  Run tests to record historical execution trends.
                </div>
              )}
            </div>
          </div>

          {/* DeepEval Panel */}
          {deepEval && (
            <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm">
              <div className="flex items-center justify-between mb-2">
                <h3 className="text-sm font-semibold text-navy-900">
                  DeepEval LLM Evaluation Metrics (Threshold: {deepEval.threshold})
                </h3>
                <StatusBadge status={deepEval.status === "completed" ? "passed" : "skipped"} />
              </div>
              {deepEval.status === "skipped" ? (
                <p className="text-xs text-slate-600">{deepEval.reason}</p>
              ) : (
                <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 mt-3">
                  {Object.entries(deepEval.metrics_summary).map(([name, score]) => (
                    <div key={name} className="p-3 rounded-lg bg-slate-50 border border-slate-200">
                      <div className="text-xs text-slate-500">{name}</div>
                      <div className="text-lg font-bold text-navy-900">{score}</div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}

          {/* Test Cases Table */}
          <div className="bg-white rounded-xl border border-slate-200 shadow-sm overflow-hidden">
            <div className="px-5 py-4 border-b border-slate-200">
              <h3 className="text-sm font-semibold text-navy-900">
                Test Case Results ({filteredCases.length})
              </h3>
            </div>
            <div className="overflow-x-auto">
              <table className="w-full text-sm text-left">
                <thead className="text-xs text-slate-500 uppercase bg-slate-50 border-b border-slate-200">
                  <tr>
                    <th className="py-3 px-4">ID</th>
                    <th className="py-3 px-4">Test Name</th>
                    <th className="py-3 px-4">Category</th>
                    <th className="py-3 px-4">Status</th>
                    <th className="py-3 px-4">Duration</th>
                    <th className="py-3 px-4">Error Details</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {filteredCases.map((tc) => (
                    <tr key={tc.test_id} className="hover:bg-slate-50">
                      <td className="py-2.5 px-4 font-mono text-xs">{tc.test_id}</td>
                      <td className="py-2.5 px-4 font-mono text-xs text-navy-900">{tc.name}</td>
                      <td className="py-2.5 px-4 text-xs text-slate-600">{tc.category}</td>
                      <td className="py-2.5 px-4">
                        <StatusBadge status={tc.status} />
                      </td>
                      <td className="py-2.5 px-4 text-xs text-slate-600">{tc.duration_ms} ms</td>
                      <td className="py-2.5 px-4 text-xs text-rose-600 max-w-md truncate">
                        {tc.error_details || "—"}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </>
      )}
    </div>
  );
}
