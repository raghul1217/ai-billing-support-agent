import {
  Bot,
  FileText,
  FlaskConical,
  LayoutDashboard,
  Receipt,
  ShieldCheck,
  Users,
} from "lucide-react";
import type { ReactNode } from "react";

export type NavPage =
  | "dashboard"
  | "customers"
  | "invoices"
  | "assistant"
  | "testing"
  | "documents";

interface LayoutProps {
  activePage: NavPage;
  onNavigate: (page: NavPage) => void;
  llmMode: string;
  children: ReactNode;
}

const NAV_ITEMS: Array<{ id: NavPage; label: string; icon: typeof LayoutDashboard }> = [
  { id: "dashboard", label: "Dashboard", icon: LayoutDashboard },
  { id: "customers", label: "Customers", icon: Users },
  { id: "invoices", label: "Invoices", icon: Receipt },
  { id: "assistant", label: "AI Assistant", icon: Bot },
  { id: "testing", label: "AI QA Testing", icon: FlaskConical },
  { id: "documents", label: "Billing Docs (RAG)", icon: FileText },
];

export function Layout({ activePage, onNavigate, llmMode, children }: LayoutProps) {
  return (
    <div className="min-h-screen flex bg-slate-50">
      {/* Sidebar */}
      <aside className="w-64 bg-navy-900 text-white flex flex-col shrink-0">
        <div className="px-5 py-5 border-b border-navy-700 flex items-center gap-3">
          <div className="h-9 w-9 rounded-lg bg-blue-600 flex items-center justify-center">
            <ShieldCheck className="h-5 w-5 text-white" />
          </div>
          <div>
            <div className="text-sm font-semibold tracking-tight">BillGuard AI</div>
            <div className="text-[11px] text-blue-200">Billing &amp; LLM QA Suite</div>
          </div>
        </div>

        <nav className="flex-1 p-3 space-y-1">
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            const active = activePage === item.id;
            return (
              <button
                key={item.id}
                onClick={() => onNavigate(item.id)}
                className={`w-full flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-colors ${
                  active
                    ? "bg-blue-600 text-white shadow-sm"
                    : "text-slate-300 hover:bg-navy-800 hover:text-white"
                }`}
              >
                <Icon className="h-4 w-4 shrink-0" />
                {item.label}
              </button>
            );
          })}
        </nav>

        <div className="p-4 border-t border-navy-700 text-xs text-slate-300 space-y-1">
          <div className="flex items-center justify-between">
            <span>LLM Mode</span>
            <span className="px-2 py-0.5 rounded bg-navy-800 text-blue-200 font-mono uppercase">
              {llmMode}
            </span>
          </div>
          <p className="text-[11px] text-slate-400 leading-relaxed pt-1">
            Independent SaaS billing &amp; AI QA simulation with [DEMO] data.
          </p>
        </div>
      </aside>

      {/* Main Content */}
      <div className="flex-1 flex flex-col min-w-0">
        <header className="h-14 bg-white border-b border-slate-200 px-6 flex items-center justify-between shrink-0">
          <h1 className="text-base font-semibold text-navy-900">
            AI-Powered Billing Support Agent &mdash; Automated LLM Testing Framework
          </h1>
          <span className="text-xs px-2.5 py-1 rounded-full bg-blue-50 text-blue-700 border border-blue-200 font-medium">
            Demo Environment
          </span>
        </header>
        <main className="flex-1 p-6 overflow-y-auto">{children}</main>
      </div>
    </div>
  );
}
