import { lazy, Suspense, useEffect, useRef, useState, useSyncExternalStore } from 'react'
import { askChat } from './api'
import { deleteConversation, loadHistory, newId, saveConversation, subscribeHistory } from './history'
import { Steps } from './Steps'
import { useTypewriter } from './useTypewriter'
import './App.css'

// Chỉ tải mã vẽ đồ thị khi người dùng mở nó.
const GraphView = lazy(() => import('./GraphView'))

// Đồ thị mở bằng địa chỉ #do-thi (3D: #do-thi-3d): gửi link được, và nút Quay lại của điện thoại đóng nó.
const GRAPH_HASH = '#do-thi'
const GRAPH_3D_HASH = '#do-thi-3d'
const subscribeHash = (onChange) => {
  window.addEventListener('hashchange', onChange)
  return () => window.removeEventListener('hashchange', onChange)
}
const getHash = () => window.location.hash

// Đổi 2D/3D không thêm mục lịch sử, để bấm Quay lại một lần là về chatbot.
function setGraphMode(is3d) {
  window.history.replaceState(null, '', is3d ? GRAPH_3D_HASH : GRAPH_HASH)
  window.dispatchEvent(new HashChangeEvent('hashchange'))
}

function closeGraph() {
  window.location.hash = ''
}

const STORAGE_KEY = 'lkg-chat'
const BOT_NAME = 'Trợ lý ĐHBK'

const SUGGESTIONS = [
  'Điều kiện xét học bổng khuyến khích học tập là gì?',
  'Sinh viên bị buộc thôi học trong trường hợp nào?',
  'Quy định mới nhất về học phí là văn bản nào?',
  'Văn bản 4511/QĐ-ĐHBK quy định gì?',
  'Sinh viên bị kỷ luật thế nào?',
  'Văn bản nào của ĐHBK về yêu cầu ngoại ngữ còn hiệu lực?',
]

const STATUS_LABEL = {
  CON_HIEU_LUC: 'còn hiệu lực',
  HET_HIEU_LUC: 'hết hiệu lực',
  CHUA_HIEU_LUC: 'chưa có hiệu lực',
}

// Hội thoại đang mở của tab; danh sách các hội thoại cũ nằm ở history.js.
// Tải lại trang vẫn giữ hội thoại trong tab. Không có sessionStorage (chế độ
// riêng tư, bị chặn...) thì coi như hội thoại mới, không làm hỏng trang.
function loadSaved() {
  try {
    const saved = JSON.parse(sessionStorage.getItem(STORAGE_KEY))
    return Array.isArray(saved?.messages) ? saved : null
  } catch {
    return null
  }
}

function save(id, threadId, messages) {
  try {
    sessionStorage.setItem(STORAGE_KEY, JSON.stringify({ id, threadId, messages }))
  } catch {
    // Chỉ là tiện ích, lưu không được thì thôi.
  }
}

// `sources` có cả dòng theo văn bản lẫn theo Điều (core/chat/answering/evidence.py):
// gom về mỗi văn bản một mục. Dòng theo Điều mang tiêu đề của Điều nên không lấy làm tiêu đề văn bản.
function groupSources(sources = []) {
  const docs = new Map()
  for (const source of sources) {
    if (!source.documentNumber) continue
    const doc = docs.get(source.documentNumber) || {
      number: source.documentNumber,
      title: null,
      status: null,
      articles: [],
    }
    if (!source.articleId && source.title) doc.title = source.title
    doc.status = doc.status || source.status
    const article = source.articleId?.split('#').pop()
    if (article && !doc.articles.includes(article)) doc.articles.push(article)
    docs.set(source.documentNumber, doc)
  }
  return [...docs.values()]
}

const Icon = {
  graph: (
    <svg viewBox="0 0 24 24" aria-hidden="true">
      <circle cx="6" cy="6" r="2.5" />
      <circle cx="18" cy="8" r="2.5" />
      <circle cx="10" cy="18" r="2.5" />
      <path d="m8.5 6.4 7 1.2M6.800 8.400l2.400 7.200M16.500 10l-5 6" />
    </svg>
  ),
  plus: (
    <svg viewBox="0 0 24 24" aria-hidden="true">
      <path d="M12 5v14M5 12h14" />
    </svg>
  ),
  send: (
    <svg viewBox="0 0 24 24" aria-hidden="true">
      <path d="M21 3 10 14M21 3l-7 18-4-7-7-4 18-7z" />
    </svg>
  ),
  chat: (
    <svg viewBox="0 0 24 24" aria-hidden="true">
      <path d="M21 12a8 8 0 0 1-11.6 7.1L4 20l1-4.6A8 8 0 1 1 21 12z" />
    </svg>
  ),
  trash: (
    <svg viewBox="0 0 24 24" aria-hidden="true">
      <path d="M4 7h16M9 7V4h6v3M6 7l1 13h10l1-13" />
    </svg>
  ),
  menu: (
    <svg viewBox="0 0 24 24" aria-hidden="true">
      <path d="M4 7h16M4 12h16M4 17h16" />
    </svg>
  ),
  copy: (
    <svg viewBox="0 0 24 24" aria-hidden="true">
      <rect x="9" y="9" width="12" height="12" rx="2" />
      <path d="M5 15V5a2 2 0 0 1 2-2h10" />
    </svg>
  ),
  check: (
    <svg viewBox="0 0 24 24" aria-hidden="true">
      <path d="m5 12 5 5L20 7" />
    </svg>
  ),
  user: (
    <svg viewBox="0 0 24 24" aria-hidden="true">
      <circle cx="12" cy="8" r="4" />
      <path d="M4 21a8 8 0 0 1 16 0" />
    </svg>
  ),
  spark: (
    <svg viewBox="0 0 24 24" aria-hidden="true">
      <path d="M12 3v4M12 17v4M3 12h4M17 12h4M6 6l2.5 2.5M15.5 15.5 18 18M6 18l2.5-2.5M15.5 8.5 18 6" />
    </svg>
  ),
}

function Sources({ sources }) {
  const docs = groupSources(sources)
  if (docs.length === 0) return null
  return (
    <details className="sources">
      <summary>Nguồn ({docs.length})</summary>
      <ul>
        {docs.map((doc) => (
          <li key={doc.number}>
            <strong>{doc.number}</strong>
            {doc.title && ` ${doc.title}`}
            {doc.articles.length > 0 && ` (${doc.articles.join(', ')})`}
            {STATUS_LABEL[doc.status] && <span className="muted"> · {STATUS_LABEL[doc.status]}</span>}
          </li>
        ))}
      </ul>
    </details>
  )
}

function CopyButton({ text }) {
  const [copied, setCopied] = useState(false)

  async function copy() {
    try {
      await navigator.clipboard.writeText(text)
      setCopied(true)
      setTimeout(() => setCopied(false), 1500)
    } catch {
      // Trình duyệt chặn clipboard (trang không phải https...): bỏ qua.
    }
  }

  return (
    <button type="button" className="icon-btn" onClick={copy} title={copied ? 'Đã chép' : 'Chép câu trả lời'}>
      {copied ? Icon.check : Icon.copy}
    </button>
  )
}

function Question({ text }) {
  return (
    <div className="question">
      <span className="avatar">{Icon.user}</span>
      <p>{text}</p>
    </div>
  )
}

function BotLabel() {
  return (
    <div className="bot-label">
      {BOT_NAME} {Icon.spark}
    </div>
  )
}

function Answer({ result, onPickCandidate, disabled }) {
  const candidates = result.clarification?.candidates || []
  const answered = result.kind === 'answer' || result.kind === 'agent_answer'
  return (
    <div className="answer">
      <BotLabel />
      <Steps steps={result.steps || []} seconds={result.seconds} />
      <p className="answer-text">{result.answer}</p>
      {candidates.length > 0 && (
        <div className="chip-list">
          {candidates.map((c) => (
            <button key={c} type="button" className="chip" disabled={disabled} onClick={() => onPickCandidate(c)}>
              {c}
            </button>
          ))}
        </div>
      )}
      {answered && <Sources sources={result.sources} />}
      <div className="answer-actions">
        <CopyButton text={result.answer} />
      </div>
    </div>
  )
}

export default function App() {
  const [saved] = useState(loadSaved)
  const [question, setQuestion] = useState('')
  const [messages, setMessages] = useState(saved?.messages || [])
  const [loading, setLoading] = useState(false)
  // Mã hội thoại do backend cấp ở lượt đầu; null = lượt kế tiếp mở hội thoại mới.
  const [threadId, setThreadId] = useState(saved?.threadId || null)
  const [conversationId, setConversationId] = useState(() => saved?.id || newId())
  const history = useSyncExternalStore(subscribeHistory, loadHistory)
  // Chỉ dùng trên màn hình hẹp, nơi thanh bên bị ẩn.
  const [menuOpen, setMenuOpen] = useState(false)
  const inputRef = useRef(null)
  const threadRef = useRef(null)
  // Đang bám đáy hội thoại; người dùng cuộn lên đọc lại thì thôi kéo xuống.
  const stickRef = useRef(true)
  const lastScrollRef = useRef(0)
  const [steps, setSteps] = useState([])
  const hash = useSyncExternalStore(subscribeHash, getHash)
  const { text: draft, append, reset, finish } = useTypewriter()

  useEffect(() => {
    save(conversationId, threadId, messages)
    if (messages.length > 0) saveConversation({ id: conversationId, threadId, messages })
  }, [conversationId, threadId, messages])

  // So vị trí cuộn với lần trước: đi lên là người dùng đang đọc lại, về sát đáy là bám tiếp.
  // Gọi cả trước khi tự cuộn, vì chữ mới có thể tới trước sự kiện scroll của người dùng.
  function updateStick(thread) {
    const { scrollTop, scrollHeight, clientHeight } = thread
    const distance = scrollHeight - scrollTop - clientHeight
    const moved = scrollTop - lastScrollRef.current
    if (distance < 5 || (moved > 0 && distance < 60)) stickRef.current = true
    else if (moved < -1) stickRef.current = false
    lastScrollRef.current = scrollTop
  }

  // Cuộn tới tận đáy, gồm cả khoảng đệm dành cho ô nhập nổi; cuộn tới phần tử
  // cuối thì đoạn cuối câu trả lời bị ô nhập che mất.
  useEffect(() => {
    const thread = threadRef.current
    if (stickRef.current) thread?.scrollTo({ top: thread.scrollHeight, behavior: 'smooth' })
  }, [messages, loading, steps])

  // Chữ đang chạy: nhảy thẳng xuống đáy, cuộn mượt sẽ không theo kịp.
  useEffect(() => {
    const thread = threadRef.current
    if (!draft || !thread) return
    updateStick(thread)
    if (!stickRef.current) return
    thread.scrollTo({ top: thread.scrollHeight })
    lastScrollRef.current = thread.scrollTop
  }, [draft])

  useEffect(() => {
    if (!loading) inputRef.current?.focus()
  }, [loading])

  // Ô nhập giãn theo nội dung; trần chiều cao nằm ở CSS.
  useEffect(() => {
    const input = inputRef.current
    if (!input) return
    input.style.height = 'auto'
    // scrollHeight không tính viền: thiếu phần này ô nhập luôn hiện thanh cuộn.
    input.style.height = `${input.scrollHeight + input.offsetHeight - input.clientHeight}px`
  }, [question])

  async function ask(q) {
    setLoading(true)
    const done = []
    function onStep(step) {
      done.push(step)
      setSteps([...done])
    }
    try {
      const result = await askChat(q, threadId, { onStep, onDelta: append, onReset: reset })
      const seconds = Math.round(result.elapsed_ms / 1000)
      await finish(result.answer)
      setThreadId(result.thread_id)
      const { kind, answer, clarification, sources } = result
      setMessages((prev) => [...prev, { role: 'bot', result: { kind, answer, clarification, sources, steps: done, seconds } }])
    } catch (err) {
      // Lỗi gọi API -> một message riêng có nút thử lại, vẫn giữ hội thoại.
      setMessages((prev) => [...prev, { role: 'error', text: err.message, retry: q }])
    } finally {
      reset()
      setSteps([])
      setLoading(false)
    }
  }

  function send(text) {
    const q = text.trim()
    if (!q || loading) return
    stickRef.current = true
    setMessages((prev) => [...prev, { role: 'user', text: q }])
    setQuestion('')
    setMenuOpen(false)
    ask(q)
  }

  function retry(index, q) {
    if (loading) return
    setMessages((prev) => prev.filter((_, i) => i !== index))
    ask(q)
  }

  function showConversation(id, thread, list) {
    stickRef.current = true
    setConversationId(id)
    setThreadId(thread)
    setMessages(list)
    setQuestion('')
    setMenuOpen(false)
    inputRef.current?.focus()
  }

  function openGraph() {
    setMenuOpen(false)
    window.location.hash = GRAPH_HASH
  }

  function newConversation() {
    showConversation(newId(), null, [])
  }

  function openConversation(id) {
    // Đọc lại kho: tab khác có thể vừa hỏi tiếp hoặc xoá hội thoại này.
    const found = loadHistory().find((c) => c.id === id)
    if (found) showConversation(found.id, found.threadId, found.messages)
  }

  function removeConversation(conversation) {
    if (!window.confirm(`Xoá cuộc trò chuyện "${conversation.title}"?`)) return
    deleteConversation(conversation.id)
    if (conversation.id === conversationId) newConversation()
  }

  function onInputKeyDown(e) {
    // isComposing: Enter đang chốt chữ của bộ gõ, chưa phải lệnh gửi.
    if (e.key === 'Enter' && !e.shiftKey && !e.nativeEvent.isComposing) {
      e.preventDefault()
      send(question)
    }
  }

  return (
    <div className="app">
      {(hash === GRAPH_HASH || hash === GRAPH_3D_HASH) && (
        <Suspense fallback={null}>
          <GraphView is3d={hash === GRAPH_3D_HASH} onMode={setGraphMode} onClose={closeGraph} />
        </Suspense>
      )}
      <div className="shell">
        <aside className={menuOpen ? 'sidebar open' : 'sidebar'}>
          <div className="brand">TRỢ LÝ ĐHBK</div>
          <button type="button" className="new-chat" onClick={newConversation} disabled={loading}>
            {Icon.plus}
            Cuộc trò chuyện mới
          </button>
          <button type="button" className="open-graph" onClick={openGraph}>
            {Icon.graph}
            Xem đồ thị tri thức
          </button>

          {history.length > 0 && (
            <>
              <div className="sidebar-section">Lịch sử trò chuyện</div>
              <ul className="history-list">
                {history.map((c) => (
                  <li key={c.id} className={c.id === conversationId ? 'active' : undefined}>
                    <button type="button" className="history-open" onClick={() => openConversation(c.id)}
                      disabled={loading} title={c.title} aria-current={c.id === conversationId || undefined}>
                      {c.title}
                    </button>
                    <button type="button" className="history-delete" onClick={() => removeConversation(c)}
                      disabled={loading} title="Xoá cuộc trò chuyện" aria-label={`Xoá cuộc trò chuyện ${c.title}`}>
                      {Icon.trash}
                    </button>
                  </li>
                ))}
              </ul>
            </>
          )}

          <div className="sidebar-section">Câu hỏi gợi ý</div>
          <ul className="suggestion-list">
            {SUGGESTIONS.map((s) => (
              <li key={s}>
                <button type="button" onClick={() => send(s)} disabled={loading} title={s}>
                  {Icon.chat}
                  <span>{s}</span>
                </button>
              </li>
            ))}
          </ul>

          <p className="sidebar-note">
            Tra cứu quy chế, quy định của Trường Đại học Bách khoa – Đại học Đà Nẵng.
          </p>
        </aside>

        <main className="main">
          <header className="mobile-header">
            <button type="button" className="icon-btn" onClick={() => setMenuOpen((open) => !open)}
              title="Lịch sử trò chuyện" aria-expanded={menuOpen}>
              {Icon.menu}
            </button>
            <span className="brand">TRỢ LÝ ĐHBK</span>
            <div className="mobile-actions">
              <button type="button" className="icon-btn" onClick={openGraph} title="Xem đồ thị tri thức">
                {Icon.graph}
              </button>
              <button type="button" className="icon-btn" onClick={newConversation} disabled={loading}
                title="Cuộc trò chuyện mới">
                {Icon.plus}
              </button>
            </div>
          </header>

          <div className="thread" ref={threadRef} onScroll={(e) => updateStick(e.currentTarget)}>
            {messages.length === 0 && (
              <div className="welcome">
                <h1>Chào bạn!</h1>
                <p>Bạn muốn hỏi gì về quy chế, quy định của Trường?</p>
                <div className="chip-list">
                  {SUGGESTIONS.slice(0, 4).map((s) => (
                    <button key={s} type="button" className="chip" onClick={() => send(s)}>
                      {s}
                    </button>
                  ))}
                </div>
              </div>
            )}
            {messages.map((m, i) => {
              if (m.role === 'user') return <Question key={i} text={m.text} />
              if (m.role === 'error') {
                return (
                  <div key={i} className="answer answer-error">
                    <BotLabel />
                    <p className="answer-text">{m.text}</p>
                    <button type="button" className="chip" disabled={loading} onClick={() => retry(i, m.retry)}>
                      Thử lại
                    </button>
                  </div>
                )
              }
              return <Answer key={i} result={m.result} onPickCandidate={send} disabled={loading} />
            })}
            {loading && (
              <div className="answer">
                <BotLabel />
                <Steps steps={steps} running writing={Boolean(draft)} />
                {draft ? (
                  <p className="answer-text writing">{draft}</p>
                ) : steps.length === 0 && (
                  <div className="typing" role="status" aria-label="Đang trả lời">
                    <span />
                    <span />
                    <span />
                  </div>
                )}
              </div>
            )}
          </div>

          <form
            className="composer"
            onSubmit={(e) => {
              e.preventDefault()
              send(question)
            }}
          >
            <textarea
              ref={inputRef}
              rows={1}
              value={question}
              onChange={(e) => setQuestion(e.target.value)}
              onKeyDown={onInputKeyDown}
              placeholder="Bạn muốn hỏi gì?"
              aria-label="Câu hỏi"
              maxLength={1000}
            />
            <button type="submit" className="send" disabled={loading || !question.trim()} title="Gửi">
              {Icon.send}
            </button>
          </form>
        </main>
      </div>
    </div>
  )
}
