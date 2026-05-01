import { useState } from "react";
import { createRoot } from "react-dom/client";
import type { DocumentSummary } from "./types";
import { UploadView } from "./components/UploadView";
import { ReviewView } from "./components/ReviewView";
import "./styles.css";

function App() {
  const [document, setDocument] = useState<DocumentSummary>();
  return document ? <ReviewView document={document} onNewDocument={() => setDocument(undefined)} /> : <UploadView onReady={setDocument} />;
}

createRoot(document.getElementById("root")!).render(<App />);
