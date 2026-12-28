import { useState } from 'react'
import { ArrowRight, Trash2 } from 'lucide-react'
import type { DocumentListItem } from '../types'

interface HistoryViewProps {
  items: DocumentListItem[]
  onOpen: (documentId: string) => void
  onDelete: (documentId: string) => Promise<void>
}

export function HistoryView({ items, onOpen, onDelete }: HistoryViewProps) {
  const [confirmId, setConfirmId] = useState<string | null>(null)
  const [deletingId, setDeletingId] = useState<string | null>(null)

  if (items.length === 0) {
    return (
      <div className="py-16 text-center text-sm text-[#6F7470]">
        No documents verified yet.
      </div>
    )
  }

  const handleConfirmDelete = async (documentId: string) => {
    setDeletingId(documentId)
    try {
      await onDelete(documentId)
    } finally {
      setDeletingId(null)
      setConfirmId(null)
    }
  }

  return (
    <div className="divide-y divide-[#DEDED8] border-y border-[#DEDED8]">
      {items.map((item) => (
        <div
          key={item.document_id}
          className="py-5 hover:bg-[#ECECE7] px-2 -mx-2 flex flex-col sm:flex-row sm:items-center justify-between gap-3 transition-colors group"
        >
          <button
            type="button"
            onClick={() => onOpen(item.document_id)}
            className="text-left flex-1 min-w-0 space-y-0.5"
          >
            <div className="font-bold text-sm text-[#141514] truncate">{item.filename}</div>
            <div className="text-xs text-[#6F7470]">
              {new Date(item.created_at).toLocaleString()} · {item.total_claims} claims · {item.total_references} refs · {item.processing_time_ms} ms
            </div>
          </button>

          <div className="flex items-center gap-4 shrink-0 text-xs font-mono tabular">
            <span className="text-[#2F463B]">{item.supported}S</span>
            <span className="text-[#876216]">{item.partially_supported}P</span>
            <span className="text-[#8E3227]">{item.unsupported}U</span>
            <span className="text-[#6F7470]">{item.unverifiable}?</span>

            {confirmId === item.document_id ? (
              <div className="flex items-center gap-2 font-sans text-xs ml-2">
                <button
                  type="button"
                  disabled={deletingId === item.document_id}
                  onClick={() => handleConfirmDelete(item.document_id)}
                  className="font-semibold text-[#8E3227] hover:underline disabled:opacity-50"
                >
                  {deletingId === item.document_id ? 'Deleting...' : 'Confirm'}
                </button>
                <button
                  type="button"
                  onClick={() => setConfirmId(null)}
                  className="text-[#6F7470] hover:text-[#141514]"
                >
                  Cancel
                </button>
              </div>
            ) : (
              <button
                type="button"
                onClick={() => setConfirmId(item.document_id)}
                title="Delete report"
                className="text-[#8E928E] hover:text-[#8E3227] transition-colors ml-1"
              >
                <Trash2 className="w-3.5 h-3.5" />
              </button>
            )}

            <button
              type="button"
              onClick={() => onOpen(item.document_id)}
              aria-label={`Open ${item.filename}`}
              className="text-[#8E928E] group-hover:text-[#141514] transition-colors"
            >
              <ArrowRight className="w-4 h-4" />
            </button>
          </div>
        </div>
      ))}
    </div>
  )
}
