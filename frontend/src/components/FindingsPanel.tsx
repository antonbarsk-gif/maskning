import { Check, Edit3, Filter, Trash2 } from "lucide-react";
import { updateFinding } from "../api";
import type { Finding } from "../types";

type Props = {
  documentId: string;
  findings: Finding[];
  analysisStatus: string;
  selectedId?: string;
  onChanged: () => void;
  onSelect: (finding: Finding) => void;
};

export function FindingsPanel({ documentId, findings, analysisStatus, selectedId, onChanged, onSelect }: Props) {
  const approved = findings.filter((f) => f.status === "APPROVED" || f.status === "MANUAL").length;
  const rejected = findings.filter((f) => f.status === "REJECTED").length;
  const proposed = findings.filter((f) => f.status === "PROPOSED").length;

  async function setStatus(finding: Finding, status: "APPROVED" | "REJECTED" | "PROPOSED") {
    await updateFinding(documentId, finding.id, { status });
    onChanged();
  }

  async function approveHighRisk() {
    await Promise.all(findings.filter((f) => f.sensitivity === "HIGH" || f.sensitivity === "VERY_HIGH").map((f) => updateFinding(documentId, f.id, { status: "APPROVED" })));
    onChanged();
  }

  async function approveAllWithPosition() {
    await Promise.all(findings.filter((f) => f.rects.length > 0 && f.status !== "REJECTED").map((f) => updateFinding(documentId, f.id, { status: "APPROVED" })));
    onChanged();
  }

  return (
    <aside className="findings">
      <div className="panel-title">
        <Filter size={18} />
        <h2>Träffar</h2>
      </div>
      <div className="analysis-summary">
        <span className={`status-dot ${analysisStatus.toLowerCase()}`} />
        <span>{analysisStatus === "READY" ? "Fördjupad analys klar" : "Fördjupad analys körs"}</span>
        <strong>{findings.length}</strong>
      </div>
      <div className="finding-counts">
        <span>{proposed} föreslagna</span>
        <span>{approved} godkända</span>
        <span>{rejected} avvisade</span>
      </div>
      <button className="wide" onClick={approveHighRisk}>Godkänn alla högrisk</button>
      <button className="wide" onClick={approveAllWithPosition}>Godkänn alla förslag</button>
      <div className="finding-list">
        {findings.map((finding) => (
          <article key={finding.id} className={`finding ${finding.status.toLowerCase()} ${selectedId === finding.id ? "active" : ""}`} onClick={() => onSelect(finding)}>
            <div className="finding-head">
              <strong>{finding.category}</strong>
              <span className={`badge ${finding.sensitivity.toLowerCase()}`}>{finding.sensitivity}</span>
            </div>
            <p>{finding.text || "Manuell ruta"}</p>
            <small>{Math.round(finding.confidence * 100)}% · {finding.source} · {finding.status}</small>
            <div className="reason">{finding.reason}</div>
            <div className="actions">
              <button title="Godkänn maskering" onClick={(e) => { e.stopPropagation(); void setStatus(finding, "APPROVED"); }}><Check size={16} /></button>
              <button title="Avvisa maskering" onClick={(e) => { e.stopPropagation(); void setStatus(finding, "REJECTED"); }}><Trash2 size={16} /></button>
              <button title="Återställ till förslag" onClick={(e) => { e.stopPropagation(); void setStatus(finding, "PROPOSED"); }}><Edit3 size={16} /></button>
            </div>
          </article>
        ))}
      </div>
    </aside>
  );
}
