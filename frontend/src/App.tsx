import { useEffect, useRef, useState } from 'react'
import type { ChangeEvent, FormEvent } from 'react'
import { Sidebar } from './components/Sidebar'
import { ChatPanel } from './components/ChatPanel'
import { PdfViewer } from './components/PdfViewer'
import { askQuestion, indexBook } from './services/api'
import {
  loadBooks,
  loadChats,
  loadSelectedBookId,
  saveBooks,
  saveChats,
  saveSelectedBookId,
} from './services/persistence'
import type { Book, ChatMessage } from './types'
import './App.css'

const MAX_PDF_SIZE_BYTES = 20 * 1024 * 1024

function createMessage(
  role: ChatMessage['role'],
  content: string,
  citations: ChatMessage['citations'] = [],
): ChatMessage {
  return {
    id: crypto.randomUUID(),
    role,
    content,
    citations,
    created_at: new Date().toISOString(),
  }
}

function App() {
  const [books, setBooks] = useState<Book[]>(loadBooks)
  const [chats, setChats] = useState<Record<string, ChatMessage[]>>(loadChats)
  const [selectedBookId, setSelectedBookId] = useState<string | null>(
    loadSelectedBookId,
  )
  const [question, setQuestion] = useState('')
  const [loading, setLoading] = useState(false)
  const [uploading, setUploading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [selectedPage, setSelectedPage] = useState<number | null>(null)
  const [viewerOpen, setViewerOpen] = useState(true)
  const [pdfUrls, setPdfUrls] = useState<Record<string, string>>({})
  const pdfUrlsRef = useRef<Record<string, string>>({})
  const fileInputRef = useRef<HTMLInputElement>(null)

  const activeBook =
    books.find((book) => book.book_id === selectedBookId) ?? books[0] ?? null
  const activeMessages = activeBook ? (chats[activeBook.book_id] ?? []) : []
  const recentQuestions = activeMessages
    .filter((message) => message.role === 'user')
    .map((message) => message.content)
    .reverse()

  useEffect(() => {
    saveBooks(books)
  }, [books])

  useEffect(() => {
    saveChats(chats)
  }, [chats])

  useEffect(() => {
    if (activeBook) saveSelectedBookId(activeBook.book_id)
  }, [activeBook])

  useEffect(
    () => () => {
      Object.values(pdfUrlsRef.current).forEach((url) => URL.revokeObjectURL(url))
    },
    [],
  )

  function chooseBook(bookId: string) {
    setSelectedBookId(bookId)
    setSelectedPage(null)
    setViewerOpen(true)
    setError(null)
  }

  function openUploadPicker() {
    fileInputRef.current?.click()
  }

  async function handleFileChange(event: ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0]
    event.target.value = ''
    if (!file) return

    if (!file.name.toLowerCase().endsWith('.pdf')) {
      setError('Please choose a PDF file.')
      return
    }
    if (file.size > MAX_PDF_SIZE_BYTES) {
      setError('This PDF is larger than 20 MB. Please choose a smaller file.')
      return
    }

    setUploading(true)
    setError(null)
    try {
      const book = await indexBook(file)
      const pdfUrl = URL.createObjectURL(file)
      pdfUrlsRef.current = { ...pdfUrlsRef.current, [book.book_id]: pdfUrl }
      setPdfUrls(pdfUrlsRef.current)
      setBooks((current) => [
        book,
        ...current.filter((item) => item.book_id !== book.book_id),
      ])
      setSelectedBookId(book.book_id)
      setSelectedPage(null)
      setViewerOpen(true)
    } catch (uploadError) {
      setError(
        uploadError instanceof Error
          ? uploadError.message
          : 'The textbook could not be uploaded.',
      )
    } finally {
      setUploading(false)
    }
  }

  async function handleAsk(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const query = question.trim()
    if (!activeBook || !query || loading) return

    const bookId = activeBook.book_id
    const userMessage = createMessage('user', query)
    setQuestion('')
    setError(null)
    setLoading(true)
    setChats((current) => ({
      ...current,
      [bookId]: [...(current[bookId] ?? []), userMessage],
    }))

    try {
      const result = await askQuestion(query, bookId)
      const assistantMessage = createMessage(
        'assistant',
        result.answer,
        result.citations,
      )
      setChats((current) => ({
        ...current,
        [bookId]: [...(current[bookId] ?? []), assistantMessage],
      }))
    } catch (askError) {
      setError(
        askError instanceof Error
          ? askError.message
          : 'The question could not be answered.',
      )
    } finally {
      setLoading(false)
    }
  }

  function openCitationPage(pageNumber: number) {
    setSelectedPage(pageNumber)
    setViewerOpen(true)
  }

  function handleQuestionChange(value: string) {
    setQuestion(value)
    if (error) setError(null)
  }

  return (
    <div className="app-shell">
      <Sidebar
        books={books}
        selectedBookId={activeBook?.book_id ?? null}
        recentQuestions={recentQuestions}
        uploading={uploading}
        onUpload={openUploadPicker}
        onSelectBook={chooseBook}
      />
      <div className="workspace">
        <div className={`workspace-grid ${viewerOpen ? '' : 'viewer-collapsed'}`}>
          <ChatPanel
            book={activeBook}
            messages={activeMessages}
            question={question}
            loading={loading}
            error={error}
            onQuestionChange={handleQuestionChange}
            onSubmit={handleAsk}
            onSuggestion={setQuestion}
            onOpenCitation={(citation) => openCitationPage(citation.page_number)}
          />
          {viewerOpen && (
            <PdfViewer
              book={activeBook}
              pdfUrl={activeBook ? (pdfUrls[activeBook.book_id] ?? null) : null}
              page={selectedPage}
              onClose={() => setViewerOpen(false)}
            />
          )}
        </div>
      </div>
      <input
        accept=".pdf,application/pdf"
        className="hidden"
        onChange={handleFileChange}
        ref={fileInputRef}
        type="file"
      />
    </div>
  )
}

export default App
