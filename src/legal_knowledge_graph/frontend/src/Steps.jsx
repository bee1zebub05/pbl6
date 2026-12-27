import { useEffect, useState } from 'react'

function useSeconds(running) {
  const [seconds, setSeconds] = useState(0)
  useEffect(() => {
    if (!running) return undefined
    const started = Date.now()
    const timer = setInterval(() => setSeconds(Math.floor((Date.now() - started) / 1000)), 500)
    return () => clearInterval(timer)
  }, [running])
  return seconds
}

function Line({ step, active }) {
  return (
    <>
      <span className="muted">
        {active ? 'Đang' : 'Đã'} {step.label}
      </span>
      {step.detail && ` ${step.detail}`}
    </>
  )
}

// Các bước tra cứu do backend báo ra. Chỉ hiện một dòng, bước sau thay bước trước;
// bấm mũi tên mới xổ cả danh sách. `running`: lượt hỏi chưa xong, `writing`: đã sang
// viết câu trả lời nên bước cuối cũng xong.
export function Steps({ steps, running = false, writing = false, seconds = 0 }) {
  const elapsed = useSeconds(running)
  const [open, setOpen] = useState(false)
  const searching = running && !writing
  const last = steps.at(-1)

  // Chào hỏi, ngoài phạm vi: chỉ có bước phân tích câu hỏi, xong rồi thì không cần hiện.
  if (!last || (!searching && steps.length < 2)) return null
  return (
    <div className="steps">
      <button type="button" className="steps-summary" aria-expanded={open} onClick={() => setOpen(!open)}>
        <span className={searching ? 'steps-title searching' : 'steps-title'} role={searching ? 'status' : undefined}>
          {searching ? <Line step={last} active /> : <span className="muted">Đã tra cứu qua {steps.length} bước</span>}
        </span>
        <span className="muted steps-time">{running ? elapsed : seconds} giây</span>
        <svg viewBox="0 0 24 24" aria-hidden="true" className={open ? 'flipped' : undefined}>
          <path d="m9 6 6 6-6 6" />
        </svg>
      </button>
      {open && (
        <ol>
          {steps.map((step, i) => (
            <li key={i}>
              <Line step={step} active={searching && i === steps.length - 1} />
            </li>
          ))}
        </ol>
      )}
    </div>
  )
}
