// Hai bộ điều khiển góc nhìn cùng giao diện: { project, show(node), overview(), resize(old, size), dispose() }.
import { select } from 'd3-selection'
import { zoom as d3zoom, zoomIdentity } from 'd3-zoom'
import { createPuller, nodeAt, project2d, project3d } from './graphScene'

const NARROW = 820

// Tâm nhìn lệch đi để chừa chỗ cho bảng thông tin: nửa dưới ở màn hẹp, bên phải ở màn rộng.
function panelOffset(canvas) {
  return canvas.clientWidth <= NARROW ? [0, -canvas.clientHeight * 0.18] : [-170, 0]
}

const CLICK_SLACK = 6 // tay rung trong khoảng này vẫn là bấm, chưa phải kéo

function hit(canvas, graph, { clientX, clientY }) {
  const box = canvas.getBoundingClientRect()
  return nodeAt(graph, clientX - box.left, clientY - box.top, 3)
}

function listen(canvas, handlers) {
  for (const [name, handler] of Object.entries(handlers)) canvas.addEventListener(name, handler, { passive: false })
  return () => {
    for (const [name, handler] of Object.entries(handlers)) canvas.removeEventListener(name, handler)
  }
}

export function flatControls(canvas, graph, redraw, onPull) {
  let view = zoomIdentity
  let grabbed = null
  let moved = 0
  const puller = createPuller(graph, 2, redraw)
  const drop = () => {
    if (grabbed && moved > CLICK_SLACK) onPull(null)
    grabbed = null
    puller.drop()
  }
  const unlisten = listen(canvas, {
    pointerdown(e) {
      if (!e.isPrimary) {
        drop() // ngón thứ hai: chuyển sang chụm để thu phóng
        return
      }
      moved = 0
      grabbed = e.button === 0 ? hit(canvas, graph, e) : null
      if (grabbed) canvas.setPointerCapture(e.pointerId)
    },
    pointermove(e) {
      if (!grabbed || !e.isPrimary) return
      moved += Math.abs(e.movementX) + Math.abs(e.movementY)
      if (moved <= CLICK_SLACK) return
      const box = canvas.getBoundingClientRect()
      onPull(grabbed)
      puller.to(grabbed, view.invert([e.clientX - box.left, e.clientY - box.top]))
    },
    pointerup: drop,
    pointercancel: drop,
    click(e) {
      if (moved > CLICK_SLACK) e.stopImmediatePropagation()
      moved = 0
    },
  })
  const zoom = d3zoom()
    .scaleExtent([0.1, 8])
    // Bấm trúng văn bản thì kéo văn bản đó, không kéo cả hình.
    .filter((e) => !e.button && (e.type === 'wheel' || e.touches?.length > 1 || !hit(canvas, graph, e.touches?.[0] || e)))
    .on('zoom', (e) => {
      view = e.transform
      redraw()
    })
  const target = select(canvas).call(zoom)
  const go = (x, y, k, [ox, oy] = [0, 0]) =>
    target.call(zoom.transform, zoomIdentity
      .translate(canvas.clientWidth / 2 + ox, canvas.clientHeight / 2 + oy).scale(k).translate(-x, -y))

  function overview() {
    puller.release()
    // Bỏ 2% nút xa nhất mỗi phía khi canh khung, kẻo vài nút lẻ làm cả hình bé tí.
    const span = (key) => {
      const v = graph.nodes.map((n) => n[key]).sort((a, b) => a - b)
      return [v[Math.floor(v.length * 0.02)], v[Math.floor(v.length * 0.98)]]
    }
    const [x0, x1] = span('x')
    const [y0, y1] = span('y')
    go((x0 + x1) / 2, (y0 + y1) / 2, Math.min(canvas.clientWidth / (x1 - x0), canvas.clientHeight / (y1 - y0)) * 0.88)
  }

  return {
    project: () => project2d(graph, view),
    overview,
    show: (node) => go(node.x, node.y, Math.max(view.k, 1.6), panelOffset(canvas)),
    // Đổi cỡ khung (bàn phím điện thoại bật lên, xoay máy): giữ nguyên chỗ đang xem ở giữa.
    resize: (old, size) =>
      target.call(zoom.transform, zoomIdentity
        .translate(view.x + (size.w - old.w) / 2, view.y + (size.h - old.h) / 2).scale(view.k)),
    dispose() {
      target.on('.zoom', null)
      unlisten()
      puller.dispose()
    },
  }
}

const SPIN_PER_MS = 0.00012
const GLIDE = 0.14 // phần quãng đường còn lại máy quay đi được sau mỗi khung hình

// Kéo nền để xoay, kéo văn bản để lôi nó ra, lăn chuột hoặc chụm hai ngón để thu phóng. Tự xoay chậm cho tới khi người dùng chạm vào.
export function spaceControls(canvas, graph, redraw, onPull) {
  const camera = { yaw: 0.5, pitch: 0.3, distance: graph.radius * 2.7, target: [0, 0, 0], offset: [0, 0] }
  const goal = { distance: camera.distance, target: camera.target, offset: camera.offset }
  const pointers = new Map()
  const puller = createPuller(graph, 3, redraw)
  let grabbed = null
  let spinning = !window.matchMedia('(prefers-reduced-motion: reduce)').matches
  let gliding = false
  let dragged = 0
  let frame = 0
  let last = 0

  function tick(now) {
    const elapsed = last ? Math.min(now - last, 50) : 16
    last = now
    if (spinning) camera.yaw += elapsed * SPIN_PER_MS
    if (gliding) {
      const near = (a, b) => a + (b - a) * GLIDE
      camera.distance = near(camera.distance, goal.distance)
      camera.target = camera.target.map((v, i) => near(v, goal.target[i]))
      camera.offset = camera.offset.map((v, i) => near(v, goal.offset[i]))
      const left = Math.abs(camera.distance - goal.distance)
        + Math.hypot(...camera.target.map((v, i) => v - goal.target[i]))
        + Math.hypot(...camera.offset.map((v, i) => v - goal.offset[i]))
      gliding = left > 0.5
    }
    redraw()
    frame = spinning || gliding ? requestAnimationFrame(tick) : 0
  }
  const run = () => {
    if (frame) return
    last = 0
    frame = requestAnimationFrame(tick)
  }
  const glide = (next) => {
    Object.assign(goal, next)
    gliding = true
    run()
  }
  const zoomBy = (factor) => {
    const distance = Math.min(graph.radius * 6, Math.max(graph.radius * 0.12, goal.distance * factor))
    glide({ distance })
  }
  const spread = () => {
    const [a, b] = [...pointers.values()]
    return Math.hypot(a.x - b.x, a.y - b.y)
  }

  const drop = () => {
    if (grabbed && dragged > CLICK_SLACK) onPull(null)
    grabbed = null
    puller.drop()
  }
  // Dời văn bản theo tay trên mặt phẳng song song với màn hình, giữ nguyên độ sâu.
  const pull = (dx, dy) => {
    const { yaw, pitch } = camera
    const scale = grabbed.sr / grabbed.r
    const [right, down] = [dx / scale, dy / scale]
    grabbed.goal = [
      grabbed.goal[0] + right * Math.cos(yaw) + down * Math.sin(pitch) * Math.sin(yaw),
      grabbed.goal[1] + down * Math.cos(pitch),
      grabbed.goal[2] + right * Math.sin(yaw) - down * Math.sin(pitch) * Math.cos(yaw),
    ]
    onPull(grabbed)
    puller.to(grabbed, grabbed.goal)
  }
  const lift = (e) => {
    pointers.delete(e.pointerId)
    drop()
  }

  const unlisten = listen(canvas, {
    pointerdown(e) {
      if (pointers.size === 0) {
        dragged = 0
        grabbed = hit(canvas, graph, e)
        if (grabbed) grabbed.goal = grabbed.at
      } else drop()
      pointers.set(e.pointerId, { x: e.clientX, y: e.clientY })
      canvas.setPointerCapture(e.pointerId)
      spinning = false
    },
    pointermove(e) {
      const from = pointers.get(e.pointerId)
      if (!from) return
      const before = pointers.size === 2 ? spread() : 0
      const [dx, dy] = [e.clientX - from.x, e.clientY - from.y]
      pointers.set(e.pointerId, { x: e.clientX, y: e.clientY })
      dragged += Math.abs(dx) + Math.abs(dy)
      if (before) {
        zoomBy(before / Math.max(spread(), 1))
        return
      }
      if (grabbed) {
        if (dragged > CLICK_SLACK) pull(dx, dy)
        return
      }
      camera.yaw += dx * 0.006
      camera.pitch = Math.min(1.45, Math.max(-1.45, camera.pitch + dy * 0.006))
      redraw()
    },
    pointerup: lift,
    pointercancel: lift,
    wheel(e) {
      e.preventDefault()
      spinning = false
      zoomBy(Math.exp(e.deltaY * (e.deltaMode === 1 ? 0.04 : 0.0012)))
    },
    // Kéo thì không tính là bấm chọn văn bản.
    click(e) {
      if (dragged > CLICK_SLACK) e.stopImmediatePropagation()
      dragged = 0
    },
  })
  run()

  return {
    project: () => project3d(graph, camera, canvas.clientWidth, canvas.clientHeight),
    overview() {
      puller.release()
      glide({ distance: graph.radius * 2.7, target: [0, 0, 0], offset: [0, 0] })
    },
    show(node) {
      spinning = false
      glide({ distance: Math.min(goal.distance, graph.radius * 1.1), target: node.at, offset: panelOffset(canvas) })
    },
    resize: () => {},
    dispose() {
      cancelAnimationFrame(frame)
      unlisten()
      puller.dispose()
    },
  }
}
