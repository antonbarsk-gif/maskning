import { Download, FileCheck2 } from "lucide-react";
import { exportDocument, exportUrl } from "../api";
import type { ExportResult } from "../types";

export function ExportPanel({ documentId, result, onResult }: { documentId: string; result?: ExportResult; onResult: (result: ExportResult) => void }) {
  async function runExport() {
    onResult(await exportDocument(documentId));
  }
  return (
    <section className="export-panel">
      <button className="export" onClick={runExport}>
        <FileCheck2 size={18} />
        Exportera säker PDF
      </button>
      {result && (
        <div className={result.verification_passed ? "ok" : "error"}>
          Verifiering: {result.verification_passed ? "godkänd" : "träffar kvar i extraherbar text"}
          {result.verification_passed && <a href={exportUrl(documentId)} target="_blank"><Download size={16} /> Hämta PDF</a>}
        </div>
      )}
    </section>
  );
}
