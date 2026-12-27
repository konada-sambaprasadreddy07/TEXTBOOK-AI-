import { ArrowUpRight, BookOpenText } from 'lucide-react'
import type { Citation } from '../types'

type CitationCardProps = {
  citation: Citation
  onOpenPage: (page: number) => void
}

export function CitationCard({ citation, onOpenPage }: CitationCardProps) {
  return (
    <button
      className="citation-card group"
      onClick={() => onOpenPage(citation.page_number)}
      type="button"
      title="Open this PDF page"
    >
      <span className="citation-icon">
        <BookOpenText size={16} />
      </span>
      <span className="min-w-0 flex-1 text-left">
        <span className="block truncate text-xs font-semibold text-slate-800">
          {citation.label}
        </span>
        <span className="mt-0.5 block text-[11px] text-slate-500">
          Source {citation.source_id}
        </span>
      </span>
      <ArrowUpRight
        className="shrink-0 text-slate-400 transition group-hover:-translate-y-0.5 group-hover:translate-x-0.5 group-hover:text-emerald-700"
        size={15}
      />
    </button>
  )
}
