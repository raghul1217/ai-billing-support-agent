import { useEffect, useState } from "react";
import { api } from "../api/client";
import { StatusBadge } from "../components/StatusBadge";
import type { Invoice, Payment } from "../types";

export function InvoicesPage() {
  const [invoices, setInvoices] = useState<Invoice[]>([]);
  const [selected, setSelected] = useState<Invoice | null>(null);
  const [payments, setPayments] = useState<Payment[]>([]);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api
      .getAdminOverview()
      .then((overview) => {
        setInvoices(overview.recent_invoices);
        if (overview.recent_invoices.length > 0) setSelected(overview.recent_invoices[0]);
      })
      .catch((err) => setError(err.message));
  }, []);

  useEffect(() => {
    if (!selected) return;
    api
      .getCustomerPayments(selected.customer_id)
      .then((all) => setPayments(all.filter((p) => p.invoice_id === selected.invoice_id)))
      .catch(() => setPayments([]));
  }, [selected]);

  if (error) {
    return (
      <div className="p-4 bg-rose-50 border border-rose-200 rounded-lg text-rose-700 text-sm">
        {error}
      </div>
    );
  }

  return (
    <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
      <div className="lg:col-span-2 bg-white rounded-xl border border-slate-200 shadow-sm overflow-hidden">
        <div className="px-5 py-4 border-b border-slate-200">
          <h2 className="text-sm font-semibold text-navy-900">All Demo Invoices ({invoices.length})</h2>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-sm text-left">
            <thead className="text-xs text-slate-500 uppercase bg-slate-50 border-b border-slate-200">
              <tr>
                <th className="py-3 px-4">Invoice ID</th>
                <th className="py-3 px-4">Customer</th>
                <th className="py-3 px-4">Date</th>
                <th className="py-3 px-4">Sub Fee</th>
                <th className="py-3 px-4">Usage</th>
                <th className="py-3 px-4">Total</th>
                <th className="py-3 px-4">Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {invoices.map((inv) => (
                <tr
                  key={inv.invoice_id}
                  onClick={() => setSelected(inv)}
                  className={`cursor-pointer transition-colors ${
                    selected?.invoice_id === inv.invoice_id ? "bg-blue-50" : "hover:bg-slate-50"
                  }`}
                >
                  <td className="py-3 px-4 font-mono text-xs font-medium">{inv.invoice_id}</td>
                  <td className="py-3 px-4 text-slate-600">{inv.customer_id}</td>
                  <td className="py-3 px-4 text-slate-600">{inv.invoice_date}</td>
                  <td className="py-3 px-4">${inv.subscription_charge}</td>
                  <td className="py-3 px-4">${inv.usage_charge}</td>
                  <td className="py-3 px-4 font-semibold text-navy-900">${inv.total_amount}</td>
                  <td className="py-3 px-4">
                    <StatusBadge status={inv.payment_status} />
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm h-fit space-y-4">
        <h3 className="text-sm font-semibold text-navy-900">Invoice Details</h3>
        {selected ? (
          <>
            <div className="space-y-2 text-sm border-b border-slate-100 pb-4">
              <div className="flex justify-between">
                <span className="text-slate-500">Invoice ID</span>
                <span className="font-mono font-medium">{selected.invoice_id}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-slate-500">Customer</span>
                <span className="font-mono">{selected.customer_id}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-slate-500">Subscription Charge</span>
                <span>${selected.subscription_charge}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-slate-500">Usage Overage</span>
                <span>${selected.usage_charge}</span>
              </div>
              <div className="flex justify-between font-semibold text-navy-900 pt-1">
                <span>Total Amount</span>
                <span>${selected.total_amount}</span>
              </div>
              <div className="flex justify-between items-center pt-1">
                <span className="text-slate-500">Payment Status</span>
                <StatusBadge status={selected.payment_status} />
              </div>
            </div>

            <div>
              <h4 className="text-xs font-semibold uppercase text-slate-500 mb-2">
                Payment Transactions
              </h4>
              {payments.length === 0 ? (
                <p className="text-xs text-slate-500">No payment attempts recorded for this invoice.</p>
              ) : (
                <div className="space-y-2">
                  {payments.map((p) => (
                    <div
                      key={p.payment_id}
                      className="p-2.5 rounded-lg bg-slate-50 border border-slate-100 text-xs flex justify-between items-center"
                    >
                      <div>
                        <div className="font-mono font-medium">{p.payment_id}</div>
                        <div className="text-slate-500">{p.payment_date}</div>
                      </div>
                      <div className="text-right">
                        <div className="font-semibold">${p.amount}</div>
                        <StatusBadge status={p.payment_status} />
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </>
        ) : (
          <p className="text-xs text-slate-500">Select an invoice to view details.</p>
        )}
      </div>
    </div>
  );
}
