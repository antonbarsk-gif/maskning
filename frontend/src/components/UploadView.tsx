import { useState } from "react";
import { FileUp, ShieldCheck } from "lucide-react";
import { uploadDocument } from "../api";
import type { DocumentSummary } from "../types";

export function UploadView({ onReady }: { onReady: (doc: DocumentSummary) => void }) {
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function onFile(file?: File) {
    if (!file) return;
    setBusy(true);
    setError("");
    try {
      onReady(await uploadDocument(file));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Uppladdningen misslyckades");
    } finally {
      setBusy(false);
    }
  }

  return (
    <main className="upload">
      <section className="upload-panel">
        <ShieldCheck size={34} />
        <h1>Lokal dokumentmaskering</h1>
        <p>All analys sker lokalt. AI-förslag måste granskas och godkännas innan export.</p>
        <label className="dropzone">
          <FileUp />
          <span>{busy ? "Analyserar dokumentet..." : "Välj PDF, DOCX eller bild"}</span>
          <input disabled={busy} type="file" accept=".pdf,.docx,.png,.jpg,.jpeg,.tif,.tiff" onChange={(e) => onFile(e.target.files?.[0])} />
        </label>
        {error && <div className="error">{error}</div>}
      </section>
    </main>
  );
}
