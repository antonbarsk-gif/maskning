import { Eye, EyeOff } from "lucide-react";
import { pageImageUrl } from "../api";
import type { Finding, RedactionRect } from "../types";
import type { PageText } from "../types";

type Props = {
  documentId: string;
  page: number;
  pages: number;
  pageInfo?: PageText;
  findings: Finding[];
  selectedId?: string;
  showSuggestions: boolean;
  drawing: boolean;
  onDraw: (rect: RedactionRect) => void;
  onSelect: (id: string) => void;
  onPage: (page: number) => void;
  onToggleSuggestions: () => void;
};

export function DocumentViewer(props: Props) {
  const visible = props.findings.filter((f) => f.page === props.page && props.showSuggestions && f.status !== "REJECTED");
  let start: { x: number; y: number } | null = null;
  const pageWidth = props.pageInfo?.width || 595;
  const pageHeight = props.pageInfo?.height || 842;

  function pos(event: React.MouseEvent<HTMLDivElement>) {
    const box = event.currentTarget.getBoundingClientRect();
    return { x: ((event.clientX - box.left) / box.width) * pageWidth, y: ((event.clientY - box.top) / box.height) * pageHeight };
  }

  return (
    <section className="viewer">
      <div className="viewer-top">
        <button onClick={() => props.onPage(Math.max(0, props.page - 1))}>Föregående</button>
        <span>Sida {props.page + 1} av {props.pages}</span>
        <button onClick={() => props.onPage(Math.min(props.pages - 1, props.page + 1))}>Nästa</button>
        <button title="Visa eller dölj förslag" className="icon-button" onClick={props.onToggleSuggestions}>
          {props.showSuggestions ? <EyeOff size={18} /> : <Eye size={18} />}
        </button>
      </div>
      <div
        className={`page-frame ${props.drawing ? "drawing" : ""}`}
        style={{ aspectRatio: `${pageWidth} / ${pageHeight}` }}
        onMouseDown={(e) => {
          if (props.drawing) start = pos(e);
        }}
        onMouseUp={(e) => {
          if (!props.drawing || !start) return;
          const end = pos(e);
          props.onDraw({ page: props.page, x0: Math.min(start.x, end.x), y0: Math.min(start.y, end.y), x1: Math.max(start.x, end.x), y1: Math.max(start.y, end.y) });
          start = null;
        }}
      >
        <img src={pageImageUrl(props.documentId, props.page)} />
        {visible.flatMap((finding) =>
          finding.rects.map((rect, index) => (
            <button
              key={`${finding.id}-${index}`}
              className={`mark ${props.selectedId === finding.id ? "selected" : ""} ${finding.status.toLowerCase()}`}
              style={{ left: `${(rect.x0 / pageWidth) * 100}%`, top: `${(rect.y0 / pageHeight) * 100}%`, width: `${((rect.x1 - rect.x0) / pageWidth) * 100}%`, height: `${((rect.y1 - rect.y0) / pageHeight) * 100}%` }}
              onClick={() => props.onSelect(finding.id)}
              title={`${finding.category}: ${finding.reason}`}
            />
          ))
        )}
      </div>
    </section>
  );
}
