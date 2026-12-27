// Lịch sử các cuộc trò chuyện, lưu trong localStorage của trình duyệt.
// Mỗi mục: { id, title, threadId, messages, updatedAt }, mới nhất đứng đầu.
// Mọi thao tác ghi đều đọc lại kho trước, để hai tab không ghi đè lẫn nhau.
const HISTORY_KEY = 'lkg-chat-history'
const MAX_CONVERSATIONS = 50
const TITLE_CHARS = 80

export function newId() {
  return `${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 10)}`
}

const listeners = new Set()
let cachedRaw = null
let cachedList = []

// Trả về cùng một mảng khi kho chưa đổi, như useSyncExternalStore yêu cầu.
export function loadHistory() {
  try {
    const raw = localStorage.getItem(HISTORY_KEY)
    if (raw !== cachedRaw) {
      cachedRaw = raw
      cachedList = []
      const saved = JSON.parse(raw)
      if (Array.isArray(saved)) cachedList = saved.filter((c) => c?.id && Array.isArray(c.messages))
    }
  } catch {
    // Không đọc được kho (bị chặn, dữ liệu hỏng): coi như chưa có gì mới.
  }
  return cachedList
}

// Sự kiện `storage` báo thay đổi từ tab khác, `listeners` báo thay đổi trong tab này.
export function subscribeHistory(listener) {
  listeners.add(listener)
  window.addEventListener('storage', listener)
  return () => {
    listeners.delete(listener)
    window.removeEventListener('storage', listener)
  }
}

function store(list) {
  try {
    localStorage.setItem(HISTORY_KEY, JSON.stringify(list))
  } catch {
    // Trình duyệt chặn hoặc đầy bộ nhớ: vẫn trò chuyện được, chỉ không lưu.
  }
  listeners.forEach((listener) => listener())
}

export function saveConversation({ id, threadId, messages }) {
  const list = loadHistory()
  const old = list.find((c) => c.id === id)
  // Chỉ mở lại để xem thì giữ nguyên thứ tự.
  if (old && old.threadId === threadId && JSON.stringify(old.messages) === JSON.stringify(messages)) return
  const title = (messages.find((m) => m.role === 'user')?.text || 'Cuộc trò chuyện').slice(0, TITLE_CHARS)
  const current = { id, title, threadId, messages, updatedAt: Date.now() }
  store([current, ...list.filter((c) => c.id !== id)].slice(0, MAX_CONVERSATIONS))
}

export function deleteConversation(id) {
  store(loadHistory().filter((c) => c.id !== id))
}
