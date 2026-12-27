export type Book = {
  book_id: string
  book_name: string
  page_count: number
  chunk_count: number
  uploaded_at: string
}

export type Citation = {
  source_id: string
  chunk_id: string
  book_id: string
  book_name: string
  chapter: string | null
  section: string | null
  page_number: number
  label: string
}

export type AnswerResponse = {
  question: string
  answer: string
  provider: string
  model: string
  sources: Array<{
    chunk_id: string
    book_id: string
    book_name: string
    chapter: string | null
    section: string | null
    page_number: number
    content: string
    score: number
  }>
  citations: Citation[]
}

export type ChatMessage = {
  id: string
  role: 'user' | 'assistant'
  content: string
  citations: Citation[]
  created_at: string
}
