import { BookOpen, ExternalLink, FileText, X } from 'lucide-react'
import type { Book } from '../types'

type PdfViewerProps = {
  book: Book | null
  pdfUrl: string | null
  page: number | null
  onClose: () => void
}

export function PdfViewer({ book, pdfUrl, page, onClose }: PdfViewerProps) {
  return (
    <aside className="pdf-panel">
      <div className="pdf-panel-header">
        <div className="flex min-w-0 items-center gap-2.5">
          <span className="panel-icon"><FileText size={16} /></span>
          <div className="min-w-0">
            <div className="text-sm font-semibold text-slate-800">Book viewer</div>
            <div className="max-w-[220px] truncate text-[11px] text-slate-500">
              {book?.book_name ?? 'Choose a textbook'}
            </div>
          </div>
        </div>
        <button
          className="icon-button"
          onClick={onClose}
          type="button"
          aria-label="Close PDF viewer"
        >
          <X size={17} />
        </button>
      </div>

      {!book ? (
        <div className="pdf-empty">
          <div className="pdf-empty-icon"><BookOpen size={25} /></div>
          <p className="text-sm font-semibold text-slate-700">Your book will open here</p>
          <p className="mt-2 max-w-[230px] text-center text-xs leading-5 text-slate-500">
            Upload a textbook, then click one of its citations to jump to that page.
          </p>
        </div>
      ) : pdfUrl ? (
        <>
          <div className="page-indicator">
            <span>PDF preview</span>
            <span className="rounded-full bg-emerald-50 px-2.5 py-1 font-semibold text-emerald-800">
              {page ? `Page ${page}` : 'Ready'}
            </span>
          </div>
          <iframe
            className="pdf-frame"
            key={`${book.book_id}-${page ?? 1}`}
            src={`${pdfUrl}#page=${page ?? 1}&toolbar=0`}
            title={`PDF preview of ${book.book_name}`}
          />
          <a
            className="open-pdf-link"
            href={`${pdfUrl}#page=${page ?? 1}`}
            rel="noreferrer"
            target="_blank"
          >
            Open PDF in a new tab <ExternalLink size={13} />
          </a>
        </>
      ) : (
        <div className="pdf-empty">
          <div className="pdf-empty-icon"><FileText size={24} /></div>
          <p className="text-sm font-semibold text-slate-700">Preview unavailable</p>
          <p className="mt-2 max-w-[240px] text-center text-xs leading-5 text-slate-500">
            The book is saved in your library, but its PDF preview is only kept for
            this browser session. Upload it again to preview pages.
          </p>
        </div>
      )}
    </aside>
  )
}
