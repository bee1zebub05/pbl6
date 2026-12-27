import { useEffect, useMemo, useRef, useState } from 'react'
import { fetchGraph } from './api'
import { flatControls, spaceControls } from './graphControls'
import { buildGraph, draw, ensure3d, NODE_KINDS, nodeAt, plain, RELATIONS } from './graphScene'
import './GraphView.css'

const STATUS = { CON_HIEU_LUC: 'Còn hiệu lực', HET_HIEU_LUC: 'Hết hiệu lực', CHUA_HIEU_LUC: 'Chưa có hiệu lực' }

function Details({ node, hidden, onPick, onClose }) {
  const groups = new Map()
  for (const l of node.links) {
    if (hidden.has(l.type)) continue
    const outgoing = l.source === node
    const label = RELATIONS[l.type][outgoing ? 'out' : 'in']
    if (!groups.has(label)) groups.set(label, { color: RELATIONS[l.type].color, items: [] })
    groups.get(label).items.push(outgoing ? l.target : l.source)
  }
  return (
    <section className="graph-details" aria-label={`Văn bản ${node.number}`}>
      <header>
        <strong>{node.number}</strong>
        <button type="button" onClick={onClose} aria-label="Đóng thông tin văn bản">×</button>
      </header>
      {node.title && <p>{node.title}</p>}
      <p className="graph-meta">
        {node.stub ? 'Chỉ được nhắc tới, chưa có toàn văn trong kho' : STATUS[node.status] || 'Chưa rõ hiệu lực'}
        {node.issueDate && ` · ban hành ${node.issueDate.split('-').reverse().join('/')}`}
      </p>
      {[...groups].map(([label, { color, items }]) => (
        <div key={label}>
          <h3><i style={{ background: color }} />{label} ({items.length})</h3>
          <ul>
            {items.map((n) => (
              <li key={n.index}>
                <button type="button" onClick={() => onPick(n)} title={n.title || undefined}>{n.number}</button>
              </li>
            ))}
          </ul>
        </div>
      ))}
    </section>
  )
}

// `is3d` và `onMode` do App giữ theo địa chỉ trang, nên gửi được link mở thẳng bản 3D.
export default function GraphView({ is3d, onMode, onClose }) {
  const [graph, setGraph] = useState(null)
  const [error, setError] = useState(null)
  const [hidden, setHidden] = useState(() => new Set())
  const [selected, setSelected] = useState(null)
  const [hovered, setHovered] = useState(null)
  const [pulled, setPulled] = useState(null)
  const [query, setQuery] = useState('')
  const canvasRef = useRef(null)
  const controlsRef = useRef(null)
  const sceneRef = useRef(null)
  const redrawRef = useRef(() => {})

  useEffect(() => {
    let live = true
    fetchGraph().then(
      (data) => live && setGraph(buildGraph(data)),
      (err) => live && setError(err.message),
    )
    return () => {
      live = false
    }
  }, [])

  // Những gì đang chọn đổi thì vẽ lại; khai báo trước phần góc nhìn để lần vẽ đầu đã có đủ.
  useEffect(() => {
    sceneRef.current = { hidden, focus: pulled || selected || hovered, selected, is3d }
    redrawRef.current()
  }, [hidden, selected, hovered, pulled, is3d])

  // Góc nhìn và khung vẽ: dựng lại khi đổi giữa 2D và 3D.
  useEffect(() => {
    if (!graph) return undefined
    const canvas = canvasRef.current
    if (is3d) ensure3d(graph)
    let frame = 0
    let size = null
    let controls = null
    const redraw = () => {
      if (frame) return
      frame = requestAnimationFrame(() => {
        frame = 0
        if (!size) return
        controls.project()
        draw(canvas, graph, sceneRef.current)
      })
    }
    controls = (is3d ? spaceControls : flatControls)(canvas, graph, redraw, setPulled)
    controlsRef.current = controls
    redrawRef.current = redraw

    const observer = new ResizeObserver(() => {
      const { clientWidth: w, clientHeight: h } = canvas
      if (!w || !h) return
      const ratio = window.devicePixelRatio || 1
      canvas.width = Math.round(w * ratio)
      canvas.height = Math.round(h * ratio)
      const old = size
      size = { w, h }
      if (old) controls.resize(old, size)
      else {
        controls.overview()
        if (sceneRef.current.selected) controls.show(sceneRef.current.selected)
      }
      redraw()
    })
    observer.observe(canvas)
    return () => {
      cancelAnimationFrame(frame)
      observer.disconnect()
      controls.dispose()
      redrawRef.current = () => {}
    }
  }, [graph, is3d])

  useEffect(() => {
    const onKey = (e) => e.key === 'Escape' && onClose()
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [onClose])

  const matches = useMemo(() => {
    const q = plain(query.trim())
    return graph && q ? graph.byCited.filter((n) => n.search.includes(q)).slice(0, 8) : []
  }, [graph, query])

  function under(e) {
    const box = canvasRef.current.getBoundingClientRect()
    return nodeAt(graph, e.clientX - box.left, e.clientY - box.top, e.pointerType === 'touch' ? 14 : 5)
  }

  function pick(node) {
    setSelected(node)
    setHovered(null)
    setQuery('')
    controlsRef.current.show(node)
  }

  function overview() {
    setSelected(null)
    controlsRef.current.overview()
  }

  function toggle(type) {
    const next = new Set(hidden)
    if (!next.delete(type)) next.add(type)
    setHidden(next)
  }

  return (
    <div className="graph-view" role="dialog" aria-modal="true" aria-label="Đồ thị tri thức">
      <canvas
        ref={canvasRef}
        style={{ cursor: hovered ? 'pointer' : 'grab' }}
        onPointerMove={(e) => graph && e.pointerType === 'mouse' && e.buttons === 0 && setHovered(under(e))}
        onPointerLeave={() => setHovered(null)}
        onClick={(e) => graph && setSelected(under(e))}
      />
      <div className="graph-top">
        <button type="button" className="graph-back" onClick={onClose}>← <span>Quay lại </span>chatbot</button>
        <div className="graph-search">
          <input
            type="search"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && matches[0] && pick(matches[0])}
            placeholder="Tìm văn bản"
            aria-label="Tìm văn bản trên đồ thị"
          />
          {query.trim() && graph && (
            <ul>
              {matches.map((n) => (
                <li key={n.index}>
                  <button type="button" onClick={() => pick(n)}>
                    <b>{n.number}</b>
                    {n.title && <span>{n.title}</span>}
                  </button>
                </li>
              ))}
              {matches.length === 0 && <li className="graph-empty">Không tìm thấy văn bản nào</li>}
            </ul>
          )}
        </div>
        <div className="graph-mode" role="group" aria-label="Kiểu hiển thị">
          <button type="button" aria-pressed={!is3d} onClick={() => onMode(false)}>2D</button>
          <button type="button" aria-pressed={is3d} onClick={() => onMode(true)}>3D</button>
        </div>
        <button type="button" className="graph-back" onClick={overview} disabled={!graph}>Toàn cảnh</button>
      </div>
      {graph && !selected && (
        <p className="graph-hint">Kéo một văn bản để lôi các văn bản liên quan ra · {is3d ? 'kéo nền để xoay' : 'kéo nền để di chuyển'} · bấm để xem chi tiết</p>
      )}
      {!graph && <p className="graph-status" role="status">{error || 'Đang dựng đồ thị…'}</p>}
      {graph && (
        <div className={selected ? 'graph-legend with-details' : 'graph-legend'}>
          <p>{graph.nodes.length.toLocaleString('vi')} văn bản, {graph.links.length.toLocaleString('vi')} quan hệ</p>
          <div>
            {Object.entries(RELATIONS).map(([type, { label, color }]) => (
              <button key={type} type="button" aria-pressed={!hidden.has(type)} onClick={() => toggle(type)}>
                <i className="line" style={{ background: color }} />{label}
              </button>
            ))}
          </div>
          <div>
            {NODE_KINDS.map(({ label, color }) => (
              <span key={label}><i style={{ background: color }} />{label}</span>
            ))}
          </div>
        </div>
      )}
      {selected && <Details node={selected} hidden={hidden} onPick={pick} onClose={() => setSelected(null)} />}
    </div>
  )
}
