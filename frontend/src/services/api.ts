import type { AnswerResponse, Book } from '../types'

const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL ?? 'http://127.0.0.1:8001'

async function readError(response: Response): Promise<string> {
  try {
    const body = (await response.json()) as {
      detail?: string | Array<{ msg?: string }>
    }
    if (typeof body.detail === 'string') return body.detail
    if (Array.isArray(body.detail)) {
      return body.detail.map((item) => item.msg).filter(Boolean).join('; ')
    }
  } catch (error) {
    if (!(error instanceof SyntaxError)) throw error
    return `Request failed (${response.status}).`
  }
  return `Request failed (${response.status}).`
}

export async function indexBook(file: File): Promise<Book> {
  const form = new FormData()
  form.append('file', file)
  const response = await fetch(`${API_BASE_URL}/documents/index`, {
    method: 'POST',
    body: form,
  })
  if (!response.ok) throw new Error(await readError(response))

  const result = (await response.json()) as {
    book_id: string
    filename: string
    page_count: number
    indexed_chunk_count: number
    vector_dimension: number
  }
  return {
    book_id: result.book_id,
    book_name: result.filename,
    page_count: result.page_count,
    chunk_count: result.indexed_chunk_count,
    uploaded_at: new Date().toISOString(),
  }
}

export async function askQuestion(
  query: string,
  bookId: string,
): Promise<AnswerResponse> {
  const response = await fetch(`${API_BASE_URL}/ask`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ query, top_k: 5, book_id: bookId }),
  })
  if (!response.ok) throw new Error(await readError(response))
  return (await response.json()) as AnswerResponse
}
