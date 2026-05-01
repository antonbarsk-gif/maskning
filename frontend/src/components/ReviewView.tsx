import { useEffect, useMemo, useState } from "react";
import { ArrowLeft } from "lucide-react";
import { createManualFinding, getDocument, getFindings, getPages } from "../api";
import type { DocumentSummary, ExportResult, Finding, PageText, RedactionRect } from "../types";
import { DocumentViewer } from "./DocumentViewer";
import { ExportPanel } from "./ExportPanel";
import { FindingsPanel } from "./FindingsPanel";
import { RedactionToolbar } from "./RedactionToolbar";

export function ReviewView({ document, onNewDocument }: { document: DocumentSummary; onNewDocument: () => void }) {
  const [summary, setSummary] = useState<DocumentSummary>(document);
  const [findings, setFindings] = useState<Finding[]>([]);
  const [pageInfos, setPageInfos] = useState<PageText[]>([]);
  const [page, setPage] = useState(0);
  const [selectedId, setSelectedId] = useState<string>();
  const [showSuggestions, setShowSuggestions] = useState(true);
  const [drawing, setDrawing] = useState(false);
  const [exportResult, setExportResult] = useState<ExportResult>();

  async function refresh() {
    setFindings(await getFindings(document.id));
  }

  useEffect(() => {
    void refresh();
    void getPages(document.id).then(setPageInfos);
  }, [document.id]);

  useEffect(() => {
    if (summary.status === "READY") return;
    const timer = window.setInterval(async () => {
      const next = await getDocument(document.id);
      setSummary(next);
      await refresh();
      if (next.status === "READY") {
        window.clearInterval(timer);
      }
    }, 2500);
    return () => window.clearInterval(timer);
  }, [document.id, summary.status]);

  const selected = useMemo(() => findings.find((f) => f.id === selectedId), [findings, selectedId]);

  async function addManual(rect: RedactionRect) {
    await createManualFinding(document.id, rect, "OTHER", "Manuellt markerad uppgift");
    setDrawing(false);
    await refresh();
  }

  return (
    <main className="review">
      <header className="topbar">
        <div className="topbar-main">
          <button title="Ladda upp nytt dokument" className="icon-button" onClick={onNewDocument}>
            <ArrowLeft size={18} />
          </button>
          <div>
            <h1>{summary.filename}</h1>
            <p>{summary.disclaimer}</p>
          </div>
        </div>
        <RedactionToolbar drawing={drawing} onToggle={() => setDrawing((value) => !value)} />
      </header>
      {summary.status !== "READY" && <div className="info">Snabba träffar är klara. Fördjupad analys med Privacy Filter och Ollama körs i bakgrunden.</div>}
      {summary.warnings.length > 0 && <div className="warning">{summary.warnings.join(" ")}</div>}
      <div className="workspace">
        <DocumentViewer
          documentId={document.id}
          page={page}
          pages={document.pages}
          pageInfo={pageInfos.find((p) => p.page === page)}
          findings={findings}
          selectedId={selectedId}
          showSuggestions={showSuggestions}
          drawing={drawing}
          onDraw={addManual}
          onSelect={setSelectedId}
          onPage={setPage}
          onToggleSuggestions={() => setShowSuggestions((v) => !v)}
        />
        <div className="side">
          <FindingsPanel
            documentId={document.id}
            findings={findings}
            analysisStatus={summary.status}
            selectedId={selectedId}
            onChanged={refresh}
            onSelect={(finding) => {
              setSelectedId(finding.id);
              setPage(finding.page);
            }}
          />
          {selected && <div className="selected-note">Vald träff: {selected.category} på sida {selected.page + 1}</div>}
          <ExportPanel documentId={document.id} result={exportResult} onResult={setExportResult} />
        </div>
      </div>
    </main>
  );
}
