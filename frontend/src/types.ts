export type FindingStatus = "PROPOSED" | "APPROVED" | "REJECTED" | "MANUAL";

export type RedactionRect = {
  page: number;
  x0: number;
  y0: number;
  x1: number;
  y1: number;
};

export type Finding = {
  id: string;
  document_id: string;
  page: number;
  text: string;
  category: string;
  sensitivity: string;
  confidence: number;
  reason: string;
  recommended_action: string;
  source: string;
  legal_basis_hint: string;
  requires_human_review: boolean;
  status: FindingStatus;
  rects: RedactionRect[];
};

export type DocumentSummary = {
  id: string;
  filename: string;
  status: string;
  pages: number;
  warnings: string[];
  disclaimer: string;
};

export type PageText = {
  page: number;
  width: number;
  height: number;
  text: string;
  words: Array<Record<string, unknown>>;
};

export type ExportResult = {
  export_path: string;
  verification_passed: boolean;
  removed_terms_checked: number;
  remaining_terms: string[];
  audit_events: number;
};
