import { AlertCircle, CreditCard, FileSpreadsheet, Users } from "lucide-react";
import { useEffect, useState } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { api } from "../api/client";
import { StatusBadge } from "../components/StatusBadge";
import type { AdminOverview } from "../types";

export function DashboardPage() {
  const [overview, setOverview] = useState<AdminOverview | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api
      .getAdminOverview()
      .then(setOverview)
      .catch((err) => setError(err.message));
  }, []);

  if (error) {
    return (
      <div className="p-4 bg-rose-50 border border-rose-200 rounded-lg text-rose-700 text-sm">
        Failed to load dashboard overview: {error}
      </div>
    );
  }

  if (!overview) {
    return <div className="text-sm text-slate-500">Loading billing overview...</div>;
  }

  const chartData = overview.recent_invoices.map((inv) => ({
    invoice: inv.invoice_id,
    subscription: Number(inv.subscription_charge),
    usage: Number(inv.usage_charge),
  }));

  const cards = [
    {
      label: "Demo Customers",
      value: overview.total_customers,
      icon: Users,
      accent: "text-blue-600 bg-blue-50",
    },
    {
      label: "Active Subscriptions",
      value: overview.active_subscriptions,
      icon: CreditCard,
      accent: "text-emerald-600 bg-emerald-50",
    },
    {
      label: "Total Invoices",
      value: overview.total_invoices,
      icon: FileSpreadsheet,
      accent: "text-indigo-600 bg-indigo-50",
    },
    {
      label: "Outstanding Payments",
      value: `$${overview.outstanding_payments_amount}`,
      sub: `${overview.outstanding_invoices_count} unpaid/overdue`,
      icon: AlertCircle,
      accent: "text-amber-600 bg-amber-50",
    },
  ];

  return (
    <div className="space-y-6">
      <div className="bg-blue-50 border border-blue-200 rounded-lg px-4 py-2.5 text-xs text-blue-800">
        {overview.demo_notice} Total billed across demo invoices:{" "}
        <span className="font-semibold">${overview.total_billed_amount}</span>.
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        {cards.map((c) => {
          const Icon = c.icon;
          return (
            <div
              key={c.label}
              className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm flex items-start justify-between"
            >
              <div>
                <p className="text-xs font-medium text-slate-500 uppercase tracking-wider">
                  {c.label}
                </p>
                <p className="text-2xl font-bold text-navy-900 mt-1">{c.value}</p>
                {c.sub && <p className="text-xs text-slate-500 mt-1">{c.sub}</p>}
              </div>
              <div className={`p-2.5 rounded-lg ${c.accent}`}>
                <Icon className="h-5 w-5" />
              </div>
            </div>
          );
        })}
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm">
          <h2 className="text-sm font-semibold text-navy-900 mb-4">
            Invoice Breakdown (Subscription vs. Usage Overage)
          </h2>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={chartData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="invoice" tick={{ fontSize: 12 }} />
                <YAxis tick={{ fontSize: 12 }} />
                <Tooltip />
                <Bar dataKey="subscription" stackId="a" fill="#1A3B6B" name="Subscription ($)" />
                <Bar dataKey="usage" stackId="a" fill="#3B82F6" name="Usage Overage ($)" />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm">
          <h2 className="text-sm font-semibold text-navy-900 mb-4">Recent Invoices</h2>
          <div className="overflow-x-auto">
            <table className="w-full text-sm text-left">
              <thead className="text-xs text-slate-500 uppercase border-b border-slate-200">
                <tr>
                  <th className="py-2 pr-3">Invoice</th>
                  <th className="py-2 pr-3">Customer</th>
                  <th className="py-2 pr-3">Total</th>
                  <th className="py-2">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {overview.recent_invoices.map((inv) => (
                  <tr key={inv.invoice_id}>
                    <td className="py-2.5 pr-3 font-mono text-xs font-medium">{inv.invoice_id}</td>
                    <td className="py-2.5 pr-3 text-slate-600">{inv.customer_id}</td>
                    <td className="py-2.5 pr-3 font-medium">${inv.total_amount}</td>
                    <td className="py-2.5">
                      <StatusBadge status={inv.payment_status} />
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </div>
  );
}
