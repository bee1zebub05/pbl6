import { useCallback, useEffect, useRef, useState } from 'react'

const TICK_MS = 16
// Mỗi nhịp hiện 1/20 phần còn chờ: mạng dồn nhiều chữ thì chạy nhanh, sắp hết thì chậm lại.
const CATCH_UP = 20

function showAtOnce() {
  return document.hidden || window.matchMedia('(prefers-reduced-motion: reduce)').matches
}

// Chữ từ mô hình về theo từng cụm; hook này rải ra đều thành từng chữ.
// `text` là phần đang hiện (null = chưa có gì).
export function useTypewriter() {
  const [text, setText] = useState(null)
  const target = useRef('')
  const shown = useRef(0)
  const timer = useRef(null)
  const onDone = useRef(null)

  const stop = useCallback(() => {
    clearInterval(timer.current)
    timer.current = null
  }, [])

  const tick = useCallback(() => {
    const waiting = target.current.length - shown.current
    if (waiting > 0) {
      shown.current += showAtOnce() ? waiting : Math.ceil(waiting / CATCH_UP)
      setText(target.current.slice(0, shown.current))
      return
    }
    stop()
    onDone.current?.()
  }, [stop])

  const start = useCallback(() => {
    if (timer.current === null) timer.current = setInterval(tick, TICK_MS)
  }, [tick])

  const append = useCallback((chunk) => {
    target.current += chunk
    start()
  }, [start])

  const reset = useCallback(() => {
    stop()
    target.current = ''
    shown.current = 0
    onDone.current = null
    setText(null)
  }, [stop])

  // Chốt câu trả lời chính thức; promise xong khi chữ cuối cùng đã hiện.
  const finish = useCallback((finalText) => new Promise((resolve) => {
    target.current = finalText
    shown.current = Math.min(shown.current, finalText.length)
    onDone.current = resolve
    start()
  }), [start])

  useEffect(() => stop, [stop])

  return { text, append, reset, finish }
}
