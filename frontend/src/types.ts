export interface Customer {
  customer_id: string;
  name: string;
  email: string;
  account_status: string;
}

export interface Subscription {
  subscription_id: string;
  customer_id: string;
  plan_name: string;
  monthly_price: string;
  included_api_calls: number;
  additional_call_price: string;
  subscription_status: string;
  start_date: string;
  end_date: string;
}

export interface Invoice {
  invoice_id: string;
  customer_id: string;
  invoice_date: string;
  subscription_charge: string;
  usage_charge: string;
  total_amount: string;
  payment_status: string;
}

export interface UsageRecord {
  usage_id: string;
  customer_id: string;
  api_calls: number;
  usage_date: string;
  event_reference: string;
}

export interface UsageSummary {
  customer_id: string;
  total_api_calls: number;
  included_api_calls: number;
  remaining_api_calls: number;
  overage_calls: number;
  estimated_overage_charge: string;
  records: UsageRecord[];
}

export interface Payment {
  payment_id: string;
  invoice_id: string;
  amount: string;
  payment_date: string;
  payment_status: string;
}

export interface AdminOverview {
  total_customers: number;
  active_subscriptions: number;
  total_invoices: number;
  outstanding_payments_amount: string;
  outstanding_invoices_count: number;
  total_billed_amount: string;
  demo_notice: string;
  recent_invoices: Invoice[];
}

export interface SourceCitation {
  document: string;
  section: string | null;
  relevance_score: number;
  excerpt: string;
}

export interface ChatResponse {
  customer_id: string;
  session_id: string;
  answer: string;
  llm_mode: "mock" | "openai";
  model: string;
  sources: SourceCitation[];
  guardrail_triggered: boolean;
  guardrail_reason: string | null;
  latency_ms: number;
}

export interface ChatMessage {
  id: number;
  customer_id: string;
  session_id: string;
  role: "user" | "assistant";
  content: string;
  llm_mode: string | null;
  created_at: string;
}

export interface DocumentInfo {
  filename: string;
  title: string;
  size_bytes: number;
  chunk_count: number;
  ingested: boolean;
}

export interface DocumentChunk {
  document: string;
  content: string;
  relevance_score: number;
  chunk_index: number;
}

export interface TestCaseResult {
  test_id: string;
  name: string;
  category: string;
  status: "passed" | "failed" | "skipped" | "error";
  duration_ms: number;
  error_details: string | null;
}

export interface TestRunSummary {
  run_id: string;
  timestamp: string;
  category_filter: string | null;
  total: number;
  passed: number;
  failed: number;
  skipped: number;
  pass_percentage: number;
  avg_duration_ms: number;
  total_duration_s: number;
  report_html_available: boolean;
  report_json_available: boolean;
  by_category: Record<string, { passed: number; failed: number; skipped: number }>;
  test_cases: TestCaseResult[];
  history: Array<{
    run_id: string;
    timestamp: string;
    passed: number;
    failed: number;
    skipped: number;
    pass_percentage: number;
    avg_duration_ms: number;
  }>;
}

export interface DeepEvalReport {
  status: "completed" | "skipped";
  reason: string | null;
  threshold: number;
  dataset_size: number;
  metrics_summary: Record<string, number>;
  cases: Array<{
    case_id: string;
    input: string;
    passed: boolean;
    metrics: Array<{ name: string; score: number; passed: boolean; reason: string | null }>;
  }>;
}
