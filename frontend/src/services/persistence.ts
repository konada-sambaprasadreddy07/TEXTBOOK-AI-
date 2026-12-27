import type { Book, ChatMessage } from '../types'

const BOOKS_KEY = 'textbook-ai-books-v1'
const CHATS_KEY = 'textbook-ai-chats-v1'
const SELECTED_BOOK_KEY = 'textbook-ai-selected-book-v1'

function readJson<T>(key: string, fallback: T): T {
  const saved = localStorage.getItem(key)
  return saved ? (JSON.parse(saved) as T) : fallback
}

export function loadBooks(): Book[] {
  return readJson<Book[]>(BOOKS_KEY, [])
}

export function saveBooks(books: Book[]): void {
  localStorage.setItem(BOOKS_KEY, JSON.stringify(books))
}

export function loadChats(): Record<string, ChatMessage[]> {
  return readJson<Record<string, ChatMessage[]>>(CHATS_KEY, {})
}

export function saveChats(chats: Record<string, ChatMessage[]>): void {
  localStorage.setItem(CHATS_KEY, JSON.stringify(chats))
}

export function loadSelectedBookId(): string | null {
  return localStorage.getItem(SELECTED_BOOK_KEY)
}

export function saveSelectedBookId(bookId: string): void {
  localStorage.setItem(SELECTED_BOOK_KEY, bookId)
}
