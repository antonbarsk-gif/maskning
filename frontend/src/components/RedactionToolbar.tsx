import { MousePointer2, SquareDashedMousePointer } from "lucide-react";

export function RedactionToolbar({ drawing, onToggle }: { drawing: boolean; onToggle: () => void }) {
  return (
    <div className="toolbar">
      <button className={drawing ? "active" : ""} onClick={onToggle} title="Rita manuell maskeringsruta">
        {drawing ? <MousePointer2 size={18} /> : <SquareDashedMousePointer size={18} />}
        <span>{drawing ? "Ritläge aktivt" : "Rita ruta"}</span>
      </button>
    </div>
  );
}
