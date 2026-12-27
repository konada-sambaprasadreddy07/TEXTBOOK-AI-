import { useEffect, useRef } from 'react'
import type { FormEvent } from 'react'
import {
  ArrowUp,
  BookOpenText,
  Check,
  Sparkles,
  UserRound,
} from 'lucide-react'
import type { Book, ChatMessage, Citation } from '../types'
import { CitationCard } from './CitationCard'

type ChatPanelProps = {
  book: Book | null
  messages: ChatMessage[]
  question: string
  loading: boolean
  error: string | null
  onQuestionChange: (question: string) => void
  onSubmit: (event: FormEvent<HTMLFormElement>) => void
  onSuggestion: (question: string) => void
  onOpenCitation: (citation: Citation) => void
}

const suggestions = [
  'What are the main ideas in this book?',
  'Explain an important event in simple words',
  'What should I remember from this chapter?',
]

export function ChatPanel({
  book,
  messages,
  question,
  loading,
  error,
  onQuestionChange,
  onSubmit,
  onSuggestion,
  onOpenCitation,
}: ChatPanelProps) {
  const endRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: 'smooth', block: 'end' })
  }, [messages, loading])

  return (
    <main className="chat-panel">
      <header className="chat-header">
        <div className="min-w-0">
          <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-[0.13em] text-emerald-700">
            <span className="h-1.5 w-1.5 rounded-full bg-emerald-500" />
            TEXTBOOK Q&amp;A
          </div>
          <h1 className="mt-1 truncate text-lg font-semibold tracking-tight text-slate-900">
            {book ? book.book_name : 'Your learning space'}
          </h1>
        </div>
        <div className="hidden items-center gap-2 rounded-full border border-slate-200 bg-white px-3 py-1.5 text-[11px] text-slate-500 sm:flex">
          <BookOpenText size={14} className="text-emerald-700" />
          Answers use your textbook
        </div>
      </header>

      <div className="conversation-scroll">
        {!book ? (
          <div className="welcome-state">
            <div className="welcome-orb">
              <Sparkles size={27} />
            </div>
            <p className="text-xs font-bold uppercase tracking-[0.18em] text-emerald-700">
              Learn with confidence
            </p>
            <h2 className="mt-3 max-w-lg text-center text-3xl font-semibold leading-tight tracking-tight text-slate-900 sm:text-4xl">
              Your textbook, ready to answer.
            </h2>
            <p className="mt-4 max-w-md text-center text-sm leading-6 text-slate-500">
              Add a textbook and ask questions in your own words. Each answer comes
              with a page reference so you can check the book yourself.
            </p>
            <div className="mt-8 grid w-full max-w-xl gap-3 sm:grid-cols-3">
              {['Upload a PDF', 'Ask a question', 'Explore cited pages'].map(
                (step, index) => (
                  <div className="welcome-step" key={step}>
                    <span>{index + 1}</span>
                    <span>{step}</span>
                  </div>
                ),
              )}
            </div>
          </div>
        ) : messages.length === 0 ? (
          <div className="first-question-state">
            <div className="assistant-avatar mb-4"><Sparkles size={18} /></div>
            <h2 className="text-xl font-semibold tracking-tight text-slate-900">
              What would you like to learn?
            </h2>
            <p className="mt-2 max-w-md text-center text-sm leading-6 text-slate-500">
              Ask a question about <span className="font-medium text-slate-700">{book.book_name}</span>.
              I’ll look through its passages and show where I found the answer.
            </p>
            <div className="mt-7 flex max-w-2xl flex-wrap justify-center gap-2">
              {suggestions.map((suggestion) => (
                <button
                  className="suggestion-chip"
                  key={suggestion}
                  onClick={() => onSuggestion(suggestion)}
                  type="button"
                >
                  {suggestion}
                </button>
              ))}
            </div>
          </div>
        ) : (
          <div className="mx-auto flex w-full max-w-3xl flex-col gap-7 px-4 py-8 sm:px-7">
            {messages.map((message) => (
              <article
                className={`message-row ${message.role === 'user' ? 'message-row-user' : ''}`}
                key={message.id}
              >
                <div className={`message-avatar ${message.role}`}>
                  {message.role === 'assistant' ? <Sparkles size={16} /> : <UserRound size={16} />}
                </div>
                <div className="min-w-0 flex-1">
                  <div className="mb-1.5 text-xs font-semibold text-slate-700">
                    {message.role === 'assistant' ? 'TextBookAI' : 'You'}
                    <span className="ml-2 font-normal text-slate-400">
                      {new Date(message.created_at).toLocaleTimeString([], {
                        hour: 'numeric',
                        minute: '2-digit',
                      })}
                    </span>
                  </div>
                  <p className="message-content">{message.content}</p>
                  {message.citations.length > 0 && (
                    <div className="mt-4">
                      <div className="mb-2 flex items-center gap-2 text-[11px] font-semibold uppercase tracking-wide text-slate-500">
                        <Check size={13} className="text-emerald-700" />
                        Sources from your textbook
                      </div>
                      <div className="flex flex-wrap gap-2">
                        {message.citations.map((citation) => (
                          <CitationCard
                            citation={citation}
                            key={citation.source_id}
                            onOpenPage={() => onOpenCitation(citation)}
                          />
                        ))}
                      </div>
                    </div>
                  )}
                </div>
              </article>
            ))}
            {loading && (
              <div className="message-row">
                <div className="message-avatar assistant"><Sparkles size={16} /></div>
                <div className="flex items-center gap-2 pt-1 text-sm text-slate-500">
                  <span className="typing-dots"><i /><i /><i /></span>
                  Finding passages and preparing a grounded answer…
                </div>
              </div>
            )}
            <div ref={endRef} />
          </div>
        )}
        {error && (
          <div className="mx-auto mb-4 max-w-3xl px-4 sm:px-7">
            <div className="error-banner" role="alert">{error}</div>
          </div>
        )}
      </div>

      <div className="composer-wrap">
        <form className="composer" onSubmit={onSubmit}>
          <textarea
            aria-label="Ask a question about your textbook"
            disabled={!book || loading}
            maxLength={2000}
            onChange={(event) => onQuestionChange(event.target.value)}
            onKeyDown={(event) => {
              if (event.key === 'Enter' && !event.shiftKey) {
                event.preventDefault()
                event.currentTarget.form?.requestSubmit()
              }
            }}
            placeholder={book ? 'Ask anything about your textbook…' : 'Upload a textbook to start asking'}
            rows={1}
            value={question}
          />
          <button
            aria-label="Send question"
            className="send-button"
            disabled={!book || loading || !question.trim()}
            type="submit"
          >
            <ArrowUp size={18} strokeWidth={2.4} />
          </button>
        </form>
        <div className="composer-note">
          <span><BookOpenText size={12} /> Answers are based on your selected textbook</span>
          <span className="hidden sm:inline">Press Enter to send · Shift + Enter for a new line</span>
        </div>
      </div>
    </main>
  )
}
