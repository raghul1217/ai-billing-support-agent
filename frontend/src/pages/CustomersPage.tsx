import { useEffect, useState } from "react";
import { api } from "../api/client";
import { StatusBadge } from "../components/StatusBadge";
import type { Customer, Subscription, UsageSummary } from "../types";

export function CustomersPage() {
  const [customers, setCustomers] = useState<Customer[]>([]);
  const [selected, setSelected] = useState<Customer | null>(null);
  const [subscriptions, setSubscriptions] = useState<Subscription[]>([]);
  const [usage, setUsage] = useState<UsageSummary | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api
      .listCustomers()
      .then((list) => {
        setCustomers(list);
        if (list.length > 0) setSelected(list[0]);
      })
      .catch((err) => setError(err.message));
  }, []);

  useEffect(() => {
    if (!selected) return;
    Promise.all([
      api.getCustomerSubscriptions(selected.customer_id),
      api.getCustomerUsage(selected.customer_id),
    ])
      .then(([subs, usg]) => {
        setSubscriptions(subs);
        setUsage(usg);
      })
      .catch((err) => setError(err.message));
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
      <div className="bg-white rounded-xl border border-slate-200 shadow-sm overflow-hidden">
        <div className="px-5 py-4 border-b border-slate-200">
          <h2 className="text-sm font-semibold text-navy-900">Demo Customers ({customers.length})</h2>
        </div>
        <div className="divide-y divide-slate-100">
          {customers.map((c) => {
            const isSelected = selected?.customer_id === c.customer_id;
            return (
              <button
                key={c.customer_id}
                onClick={() => setSelected(c)}
                className={`w-full text-left px-5 py-3.5 transition-colors flex items-center justify-between ${
                  isSelected ? "bg-blue-50" : "hover:bg-slate-50"
                }`}
              >
                <div>
                  <div className="text-sm font-medium text-navy-900">{c.name}</div>
                  <div className="text-xs text-slate-500 font-mono">{c.customer_id}</div>
                </div>
                <StatusBadge status={c.account_status} />
              </button>
            );
          })}
        </div>
      </div>

      <div className="lg:col-span-2 space-y-6">
        {selected && (
          <>
            <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm">
              <div className="flex items-start justify-between">
                <div>
                  <h3 className="text-lg font-semibold text-navy-900">{selected.name}</h3>
                  <p className="text-sm text-slate-500">{selected.email}</p>
                </div>
                <StatusBadge status={selected.account_status} />
              </div>
            </div>

            <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm">
              <h4 className="text-sm font-semibold text-navy-900 mb-3">Subscription Details</h4>
              {subscriptions.map((sub) => (
                <div
                  key={sub.subscription_id}
                  className="grid grid-cols-2 sm:grid-cols-4 gap-4 text-sm border border-slate-100 rounded-lg p-4 bg-slate-50"
                >
                  <div>
                    <div className="text-xs text-slate-500">Plan</div>
                    <div className="font-semibold text-navy-900">{sub.plan_name}</div>
                  </div>
                  <div>
                    <div className="text-xs text-slate-500">Monthly Fee</div>
                    <div className="font-semibold">${sub.monthly_price}</div>
                  </div>
                  <div>
                    <div className="text-xs text-slate-500">Included Calls</div>
                    <div className="font-semibold">{sub.included_api_calls.toLocaleString()}</div>
                  </div>
                  <div>
                    <div className="text-xs text-slate-500">Status</div>
                    <div className="mt-0.5">
                      <StatusBadge status={sub.subscription_status} />
                    </div>
                  </div>
                </div>
              ))}
            </div>

            {usage && (
              <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm">
                <h4 className="text-sm font-semibold text-navy-900 mb-3">Metered API Usage</h4>
                <div className="grid grid-cols-2 sm:grid-cols-4 gap-4 text-sm">
                  <div className="p-3 rounded-lg bg-slate-50 border border-slate-100">
                    <div className="text-xs text-slate-500">Total API Calls</div>
                    <div className="text-lg font-bold text-navy-900">
                      {usage.total_api_calls.toLocaleString()}
                    </div>
                  </div>
                  <div className="p-3 rounded-lg bg-slate-50 border border-slate-100">
                    <div className="text-xs text-slate-500">Remaining</div>
                    <div className="text-lg font-bold text-emerald-700">
                      {usage.remaining_api_calls.toLocaleString()}
                    </div>
                  </div>
                  <div className="p-3 rounded-lg bg-slate-50 border border-slate-100">
                    <div className="text-xs text-slate-500">Overage Calls</div>
                    <div className="text-lg font-bold text-amber-700">
                      {usage.overage_calls.toLocaleString()}
                    </div>
                  </div>
                  <div className="p-3 rounded-lg bg-slate-50 border border-slate-100">
                    <div className="text-xs text-slate-500">Est. Overage</div>
                    <div className="text-lg font-bold text-navy-900">
                      ${usage.estimated_overage_charge}
                    </div>
                  </div>
                </div>
              </div>
            )}
          </>
        )}
      </div>
    </div>
  );
}
