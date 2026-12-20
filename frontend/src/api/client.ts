import type {
  AdminOverview,
  ChatMessage,
  ChatResponse,
  Customer,
  DeepEvalReport,
  DocumentChunk,
  DocumentInfo,
  Invoice,
  Payment,
  Subscription,
  TestRunSummary,
  UsageSummary,
} from "../types";

const API_BASE = "/api";

let adminTokenCache: string | null = null;
const customerTokenCache = new Map<string, string>();

async function getAdminToken(): Promise<string> {
  if (adminTokenCache) return adminTokenCache;
  const res = await fetch(`${API_BASE}/auth/token`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ role: "admin" }),
  });
  if (!res.ok) throw new Error("Failed to obtain admin session token");
  const data = await res.json();
  adminTokenCache = data.access_token;
  return adminTokenCache!;
}

export async function getCustomerToken(customerId: string): Promise<string> {
  const cached = customerTokenCache.get(customerId);
  if (cached) return cached;
  const res = await fetch(`${API_BASE}/auth/token`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ role: "customer", customer_id: customerId }),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.detail || "Failed to authenticate customer session");
  }
  const data = await res.json();
  customerTokenCache.set(customerId, data.access_token);
  return data.access_token;
}

async function apiFetch<T>(
  path: string,
  options: RequestInit = {},
  token?: string
): Promise<T> {
  const authToken = token || (await getAdminToken());
  const res = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${authToken}`,
      ...(options.headers || {}),
    },
  });
  if (!res.ok) {
    const errBody = await res.json().catch(() => ({}));
    throw new Error(errBody.detail || `Request failed (${res.status})`);
  }
  return res.json() as Promise<T>;
}

export const api = {
  getHealth: () => fetch(`${API_BASE}/health`).then((r) => r.json()),
  getAdminOverview: () => apiFetch<AdminOverview>("/admin/overview"),
  listCustomers: () => apiFetch<Customer[]>("/customers"),
  getCustomerSubscriptions: (customerId: string) =>
    apiFetch<Subscription[]>(`/subscriptions/${customerId}`),
  getCustomerInvoices: (customerId: string) =>
    apiFetch<Invoice[]>(`/invoices/${customerId}`),
  getCustomerUsage: (customerId: string) =>
    apiFetch<UsageSummary>(`/usage/${customerId}`),
  getCustomerPayments: (customerId: string) =>
    apiFetch<Payment[]>(`/payments/${customerId}`),

  // Customer-scoped AI Assistant calls use the customer's own signed token
  sendChat: async (customerId: string, message: string, sessionId = "web-demo") => {
    const tok = await getCustomerToken(customerId);
    return apiFetch<ChatResponse>(
      "/chat",
      {
        method: "POST",
        body: JSON.stringify({ message, session_id: sessionId }),
      },
      tok
    );
  },
  getChatHistory: async (customerId: string, sessionId = "web-demo") => {
    const tok = await getCustomerToken(customerId);
    return apiFetch<ChatMessage[]>(
      `/chat/history?session_id=${encodeURIComponent(sessionId)}`,
      {},
      tok
    );
  },

  // Documents / RAG
  listDocuments: () => apiFetch<DocumentInfo[]>("/documents"),
  ingestDocuments: () =>
    apiFetch<{ status: string; chunks_indexed: number }>("/documents/ingest", {
      method: "POST",
    }),
  retrieveDocuments: (query: string, top_k = 3) =>
    apiFetch<{ query: string; results: DocumentChunk[] }>("/documents/retrieve", {
      method: "POST",
      body: JSON.stringify({ query, top_k }),
    }),

  // Automated QA & DeepEval
  getTestResults: () => apiFetch<TestRunSummary>("/tests/results"),
  runTests: (category: string | null = null) =>
    apiFetch<TestRunSummary>("/tests/run", {
      method: "POST",
      body: JSON.stringify({ category }),
    }),
  getDeepEval: () => apiFetch<DeepEvalReport>("/tests/deepeval"),
  downloadReport: async (format: "html" | "json") => {
    const tok = await getAdminToken();
    const res = await fetch(`${API_BASE}/tests/report/download?format=${format}`, {
      headers: { Authorization: `Bearer ${tok}` },
    });
    if (!res.ok) throw new Error("Report not available yet. Run tests first.");
    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `billing_qa_report.${format}`;
    a.click();
    URL.revokeObjectURL(url);
  },
};
