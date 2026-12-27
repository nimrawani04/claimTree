import { ArrowRight } from 'lucide-react'
import type { DocumentListItem } from '../types'

interface HistoryViewProps {
  items: DocumentListItem[]
  onOpen: (documentId: string) => void
}

export function HistoryView({ items, onOpen }: HistoryViewProps) {
  if (items.length === 0) {
    return (
      <div className="py-16 text-center text-sm text-[#6F7470]">
        No documents verified yet.
      </div>
    )
  }

  return (
    <div className="divide-y divide-[#DEDED8] border-y border-[#DEDED8]">
      {items.map((item) => (
        <button
          key={item.document_id}
          type="button"
          onClick={() => onOpen(item.document_id)}
          className="w-full text-left py-5 hover:bg-[#ECECE7] px-2 -mx-2 flex flex-col sm:flex-row sm:items-center justify-between gap-3 transition-colors group"
        >
          <div className="space-y-0.5 min-w-0">
            <div className="font-bold text-sm text-[#141514] truncate">{item.filename}</div>
            <div className="text-xs text-[#6F7470]">
              {new Date(item.created_at).toLocaleString()} · {item.total_claims} claims · {item.total_references} refs · {item.processing_time_ms} ms
            </div>
          </div>
          <div className="flex items-center gap-5 shrink-0 text-xs font-mono tabular">
            <span className="text-[#2F463B]">{item.supported}S</span>
            <span className="text-[#876216]">{item.partially_supported}P</span>
            <span className="text-[#8E3227]">{item.unsupported}U</span>
            <span className="text-[#6F7470]">{item.unverifiable}?</span>
            <ArrowRight className="w-4 h-4 text-[#8E928E] group-hover:text-[#141514] transition-colors" />
          </div>
        </button>
      ))}
    </div>
  )
}
