import {
  BookOpen,
  Clock3,
  GraduationCap,
  LibraryBig,
  Plus,
  Upload,
} from 'lucide-react'
import type { Book } from '../types'

type SidebarProps = {
  books: Book[]
  selectedBookId: string | null
  recentQuestions: string[]
  uploading: boolean
  onUpload: () => void
  onSelectBook: (bookId: string) => void
}

export function Sidebar({
  books,
  selectedBookId,
  recentQuestions,
  uploading,
  onUpload,
  onSelectBook,
}: SidebarProps) {
  return (
    <aside className="sidebar-panel">
      <div className="flex items-center gap-3 px-5 pb-8 pt-6">
        <div className="brand-mark">
          <GraduationCap size={22} strokeWidth={2.2} />
        </div>
        <div>
          <div className="text-[17px] font-bold tracking-tight text-white">
            TextBook<span className="text-emerald-300">AI</span>
          </div>
          <div className="text-[10px] font-medium uppercase tracking-[0.18em] text-slate-400">
            Your study companion
          </div>
        </div>
      </div>

      <button className="upload-button mx-4 mb-7" onClick={onUpload} type="button">
        {uploading ? (
          <span className="spinner spinner-light" />
        ) : (
          <Plus size={17} strokeWidth={2.5} />
        )}
        <span>{uploading ? 'Adding textbook…' : 'Upload textbook'}</span>
        {!uploading && <Upload className="ml-auto opacity-70" size={15} />}
      </button>

      <section className="px-4">
        <div className="sidebar-heading">
          <LibraryBig size={14} />
          <span>YOUR LIBRARY</span>
          <span className="ml-auto rounded-full bg-white/10 px-2 py-0.5 text-[10px]">
            {books.length}
          </span>
        </div>
        {books.length === 0 ? (
          <p className="px-3 py-3 text-xs leading-5 text-slate-400">
            Your textbooks will appear here after you upload them.
          </p>
        ) : (
          <div className="mt-2 space-y-1">
            {books.map((book) => {
              const selected = book.book_id === selectedBookId
              return (
                <button
                  className={`book-row ${selected ? 'book-row-active' : ''}`}
                  key={book.book_id}
                  onClick={() => onSelectBook(book.book_id)}
                  type="button"
                >
                  <span className={`book-file-icon ${selected ? 'selected' : ''}`}>
                    <BookOpen size={16} />
                  </span>
                  <span className="min-w-0 flex-1 text-left">
                    <span className="block truncate text-[13px] font-medium">
                      {book.book_name}
                    </span>
                    <span className="mt-0.5 block text-[10px] text-slate-400">
                      {book.chunk_count} study passages
                    </span>
                  </span>
                  {selected && <span className="selected-dot" />}
                </button>
              )
            })}
          </div>
        )}
      </section>

      <section className="mt-8 px-4">
        <div className="sidebar-heading">
          <Clock3 size={14} />
          <span>RECENT QUESTIONS</span>
        </div>
        {recentQuestions.length === 0 ? (
          <p className="px-3 py-3 text-xs leading-5 text-slate-400">
            Questions you ask will be saved here.
          </p>
        ) : (
          <div className="mt-2 space-y-1">
            {recentQuestions.slice(0, 5).map((question, index) => (
              <div className="recent-question" key={`${question}-${index}`}>
                <span className="mt-1.5 h-1 w-1 shrink-0 rounded-full bg-emerald-300/70" />
                <span className="line-clamp-2">{question}</span>
              </div>
            ))}
          </div>
        )}
      </section>

      <div className="sidebar-footer">
        <span className="status-pulse" />
        <span>Answers grounded in your books</span>
      </div>
    </aside>
  )
}
