import { useEffect, useState } from "react";
import { api } from "./api/client";
import { Layout, type NavPage } from "./components/Layout";
import { AssistantPage } from "./pages/AssistantPage";
import { CustomersPage } from "./pages/CustomersPage";
import { DashboardPage } from "./pages/DashboardPage";
import { DocumentsPage } from "./pages/DocumentsPage";
import { InvoicesPage } from "./pages/InvoicesPage";
import { TestingDashboardPage } from "./pages/TestingDashboardPage";

export default function App() {
  const [page, setPage] = useState<NavPage>("dashboard");
  const [llmMode, setLlmMode] = useState<string>("mock");

  useEffect(() => {
    api
      .getHealth()
      .then((h) => {
        if (h?.llm_mode) setLlmMode(h.llm_mode);
      })
      .catch(() => {});
  }, []);

  return (
    <Layout activePage={page} onNavigate={setPage} llmMode={llmMode}>
      {page === "dashboard" && <DashboardPage />}
      {page === "customers" && <CustomersPage />}
      {page === "invoices" && <InvoicesPage />}
      {page === "assistant" && <AssistantPage />}
      {page === "testing" && <TestingDashboardPage />}
      {page === "documents" && <DocumentsPage />}
    </Layout>
  );
}
