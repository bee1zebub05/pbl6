const BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000'

// Backend tự dừng mỗi lượt ở 60 giây (LKG_TURN_DEADLINE_SECONDS); chờ dư một chút.
const TIMEOUT_MS = 90_000

const SERVER_ERROR = 'Xin lỗi, mình đang gặp trục trặc nên chưa trả lời được. Bạn thử lại sau ít phút nhé.'

// Ném Error với message rõ ràng cho MỌI trường hợp thất bại (network chết,
// backend trả lỗi có body JSON, backend trả lỗi không parse được JSON...)
// — App.jsx chỉ cần try/catch quanh 1 lời gọi này.
//
// threadId: mã hội thoại backend trả về ở lượt trước (null = hội thoại mới).
// Backend giữ lịch sử theo mã này (LangGraph checkpointer), FE không gửi lại lịch sử.
//
// Câu trả lời về dần theo Server-Sent Events: onStep({label, detail}) là bước
// tra cứu vừa bắt đầu, onDelta(chữ mới), onReset() = bỏ phần đã nhận. Giá trị trả về là kết quả đầy đủ, dùng làm câu trả lời chính thức.
export async function askChat(question, threadId, { onStep, onDelta, onReset }) {
  let res
  try {
    res = await fetch(`${BASE_URL}/api/chat/stream`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(threadId ? { question, thread_id: threadId } : { question }),
      signal: AbortSignal.timeout(TIMEOUT_MS),
    })
  } catch (err) {
    throw connectionError(err)
  }

  if (!res.ok) {
    const body = await res.json().catch(() => null) // body không phải JSON hợp lệ thì chỉ dựa vào status
    // Chi tiết lỗi đã nằm ở log backend; người dùng chỉ cần một câu dễ hiểu.
    if (res.status >= 500) {
      throw new Error(SERVER_ERROR)
    }
    throw new Error(typeof body?.error === 'string' ? body.error : 'Mình chưa đọc được câu hỏi này, bạn thử viết lại nhé.')
  }

  let result = null
  try {
    for await (const { event, data } of readEvents(res.body)) {
      if (event === 'step') onStep(data)
      else if (event === 'delta') onDelta(data.text)
      else if (event === 'reset') onReset()
      else if (event === 'done') result = data
      else if (event === 'error') break
    }
  } catch (err) {
    throw connectionError(err)
  }
  if (!result) throw new Error(SERVER_ERROR)
  return result
}

export async function fetchGraph() {
  let res
  try {
    res = await fetch(`${BASE_URL}/api/graph`, { signal: AbortSignal.timeout(TIMEOUT_MS) })
  } catch (err) {
    throw connectionError(err)
  }
  if (!res.ok) throw new Error('Chưa tải được đồ thị. Bạn thử lại sau ít phút nhé.')
  return res.json()
}

function connectionError(err) {
  return new Error(
    err.name === 'TimeoutError'
      ? 'Mình chờ lâu quá mà chưa có phản hồi. Bạn thử lại nhé.'
      : 'Mình chưa kết nối được tới máy chủ. Bạn thử lại sau một lát nhé.',
  )
}

// Mỗi sự kiện gồm "event: ..." và "data: <JSON một dòng>", kết thúc bằng dòng trống.
async function* readEvents(body) {
  const reader = body.getReader()
  const decoder = new TextDecoder()
  let buffer = ''
  for (;;) {
    const { done, value } = await reader.read()
    if (done) return
    buffer += decoder.decode(value, { stream: true })
    const blocks = buffer.split('\n\n')
    buffer = blocks.pop()
    for (const block of blocks) {
      const [event, data] = block.split('\n')
      yield { event: event.slice('event: '.length), data: JSON.parse(data.slice('data: '.length)) }
    }
  }
}
