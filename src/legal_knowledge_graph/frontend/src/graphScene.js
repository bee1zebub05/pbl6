// Dựng và vẽ đồ thị lên canvas, dùng chung cho 2D và 3D: hai chế độ chỉ khác nhau ở cách
// tính vị trí trên màn hình (project2d / project3d ghi vào sx, sy, sr, near của mỗi nút).
import { forceCollide, forceLink, forceManyBody, forceSimulation, forceX, forceY, forceZ } from 'd3-force-3d'

const BACKGROUND = '#0d2344'

export const RELATIONS = {
  BASED_ON: { label: 'Căn cứ', color: '#6f9bd8', out: 'Căn cứ vào', in: 'Là căn cứ của' },
  REFERENCES: { label: 'Dẫn chiếu', color: '#4fb3a5', out: 'Dẫn chiếu tới', in: 'Được dẫn chiếu bởi' },
  AMENDS: { label: 'Sửa đổi', color: '#e3bd5b', out: 'Sửa đổi', in: 'Được sửa đổi bởi' },
  REPLACES: { label: 'Thay thế', color: '#f0815a', out: 'Thay thế', in: 'Bị thay thế bởi' },
  REPEALS: { label: 'Bãi bỏ', color: '#e2577f', out: 'Bãi bỏ', in: 'Bị bãi bỏ bởi' },
}

export const NODE_KINDS = [
  { label: 'Còn hiệu lực', color: '#eaf1fc' },
  { label: 'Hết hiệu lực', color: '#ff9b7a' },
  { label: 'Chỉ được nhắc tới, chưa có toàn văn', color: '#6c86ad' },
]

function nodeColor(node) {
  if (node.stub) return NODE_KINDS[2].color
  return node.status === 'HET_HIEU_LUC' ? NODE_KINDS[1].color : NODE_KINDS[0].color
}

export function plain(text) {
  return (text || '').normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/đ/gi, 'd').toLowerCase()
}

// Sắp chỗ sẵn, để mở ra là thấy hình hoàn chỉnh thay vì chờ các nút dạt ra.
function layout(graph, dimensions) {
  const points = graph.nodes.map((n) => ({ r: n.r, degree: n.links.length }))
  const links = graph.links.map((l) => ({ source: l.source.index, target: l.target.index }))
  const simulation = forceSimulation(points, dimensions)
    .force('link', forceLink(links).distance(34).strength((l) => 1 / Math.min(l.source.degree, l.target.degree)))
    .force('charge', forceManyBody().strength(-42).distanceMax(420))
    .force('x', forceX().strength(0.05))
    .force('y', forceY().strength(0.05))
    .force('collide', forceCollide((n) => n.r + 1.5))
  if (dimensions === 3) simulation.force('z', forceZ().strength(0.05))
  simulation.stop().tick(dimensions === 3 ? 140 : 220)
  graph.layouts[dimensions] = { simulation, points }
  place(graph, dimensions)
}

function place(graph, dimensions) {
  graph.layouts[dimensions].points.forEach(({ x, y, z }, i) => {
    if (dimensions === 3) graph.nodes[i].at = [x, y, z]
    else Object.assign(graph.nodes[i], { x, y })
  })
}

// Kéo một văn bản: nó đi theo tay, các văn bản nối với nó bị lôi theo như dây chun.
// Thả ra thì nằm lại chỗ vừa kéo tới, cho tới khi release() trả mọi nút về tự do.
export function createPuller(graph, dimensions, redraw) {
  const { simulation, points } = graph.layouts[dimensions]
  let held = null
  let frame = 0

  function tick() {
    simulation.tick()
    place(graph, dimensions)
    redraw()
    frame = held || simulation.alpha() > 0.02 ? requestAnimationFrame(tick) : 0
  }
  const run = () => {
    if (!frame) frame = requestAnimationFrame(tick)
  }

  return {
    to(node, [x, y, z]) {
      held = points[node.index]
      Object.assign(held, { fx: x, fy: y, fz: z })
      simulation.alphaTarget(0.25)
      run()
    },
    drop() {
      if (!held) return
      held = null
      simulation.alphaTarget(0)
      run()
    },
    release() {
      const pinned = points.filter((p) => p.fx != null)
      if (pinned.length === 0) return
      for (const p of pinned) Object.assign(p, { fx: null, fy: null, fz: null })
      simulation.alpha(0.5)
      run()
    },
    dispose() {
      cancelAnimationFrame(frame)
      simulation.alphaTarget(0)
    },
  }
}

export function buildGraph(data) {
  const nodes = data.nodes.map((n, index) => ({ ...n, index, links: [], cited: 0 }))
  const links = data.edges.map(([s, t, type]) => ({ source: nodes[s], target: nodes[t], type }))
  for (const link of links) {
    link.source.links.push(link)
    link.target.links.push(link)
    link.target.cited += 1
  }
  for (const n of nodes) {
    n.r = 2.2 + Math.sqrt(n.cited) * 1.25
    n.color = nodeColor(n)
    n.search = plain(`${n.number} ${n.title || ''}`)
  }
  const graph = { nodes, links, layouts: {}, byCited: [...nodes].sort((a, b) => b.cited - a.cited) }
  layout(graph, 2)
  return graph
}

// Chỗ của các nút trong không gian, chỉ tính khi mở 3D lần đầu. `radius`: bán kính ôm gần hết các nút.
export function ensure3d(graph) {
  if (graph.radius) return
  layout(graph, 3)
  const distances = graph.nodes.map((n) => Math.hypot(...n.at)).sort((a, b) => a - b)
  graph.radius = distances[Math.floor(distances.length * 0.95)]
}

export function project2d(graph, view) {
  for (const n of graph.nodes) {
    n.sx = view.applyX(n.x)
    n.sy = view.applyY(n.y)
    n.sr = n.r * view.k
    n.near = 1
  }
}

// near: 0 = xa nhất, 1 = gần nhất; nút nằm sau máy quay có near = -1 và không được vẽ.
export function project3d(graph, camera, width, height) {
  const { yaw, pitch, distance, target, offset } = camera
  const [cy, sy, cp, sp] = [Math.cos(yaw), Math.sin(yaw), Math.cos(pitch), Math.sin(pitch)]
  const focal = Math.min(width, height) * 1.15
  for (const n of graph.nodes) {
    const x = n.at[0] - target[0]
    const y = n.at[1] - target[1]
    const z = n.at[2] - target[2]
    const depth = z * cy - x * sy
    const toward = y * sp + depth * cp
    const gap = distance - toward
    if (gap < distance * 0.05) {
      n.near = -1
      continue
    }
    const scale = focal / gap
    n.sx = width / 2 + offset[0] + (x * cy + z * sy) * scale
    n.sy = height / 2 + offset[1] + (y * cp - depth * sp) * scale
    n.sr = n.r * scale
    n.near = Math.min(1, Math.max(0, 0.5 + toward / (2 * graph.radius)))
  }
}

export function nodeAt(graph, x, y, slack) {
  let best = null
  let bestScore = Infinity
  for (const n of graph.nodes) {
    if (n.near < 0) continue
    const gap = Math.hypot(n.sx - x, n.sy - y) - n.sr
    // Nhiều nút chồng nhau thì lấy nút ở gần người xem hơn.
    const score = Math.max(gap, 0) - n.near * 2
    if (gap < slack && score < bestScore) {
      best = n
      bestScore = score
    }
  }
  return best
}

const balls = new Map()

// Quả cầu có vùng sáng, vẽ sẵn một lần cho mỗi màu rồi dán lại nhiều lần cho nhanh.
function ball(color) {
  if (!balls.has(color)) {
    const canvas = document.createElement('canvas')
    canvas.width = canvas.height = 128
    const ctx = canvas.getContext('2d')
    ctx.beginPath()
    ctx.arc(64, 64, 63, 0, 2 * Math.PI)
    ctx.fillStyle = color
    ctx.fill()
    const shade = ctx.createRadialGradient(44, 40, 4, 64, 64, 64)
    shade.addColorStop(0, 'rgb(255 255 255 / 75%)')
    shade.addColorStop(0.35, 'rgb(255 255 255 / 0%)')
    shade.addColorStop(1, 'rgb(6 18 40 / 70%)')
    ctx.fillStyle = shade
    ctx.fill()
    balls.set(color, canvas)
  }
  return balls.get(color)
}

const DEPTH_BANDS = 4

function drawLinks(ctx, graph, hidden, focus, is3d) {
  const paths = new Map()
  for (const l of graph.links) {
    if (hidden.has(l.type) || l.source.near < 0 || l.target.near < 0) continue
    const bright = l.source === focus || l.target === focus
    const band = Math.min(DEPTH_BANDS - 1, Math.floor(((l.source.near + l.target.near) / 2) * DEPTH_BANDS))
    const key = `${bright ? 1 : 0}${band}${l.type}`
    if (!paths.has(key)) paths.set(key, { bright, band, type: l.type, path: new Path2D() })
    const { path } = paths.get(key)
    path.moveTo(l.source.sx, l.source.sy)
    path.lineTo(l.target.sx, l.target.sy)
  }
  for (const [, { bright, band, type, path }] of [...paths].sort(([a], [b]) => (a < b ? -1 : 1))) {
    const depth = is3d ? 0.4 + (0.9 * band) / (DEPTH_BANDS - 1) : 1
    ctx.strokeStyle = RELATIONS[type].color
    ctx.globalAlpha = bright ? 0.95 : focus ? 0.06 : Math.min(1, (type === 'BASED_ON' ? 0.22 : 0.5) * depth)
    ctx.lineWidth = bright ? 2 : 0.9
    ctx.stroke(path)
  }
}

export function draw(canvas, graph, { hidden, focus, is3d }) {
  const ratio = canvas.width / canvas.clientWidth
  const width = canvas.clientWidth
  const height = canvas.clientHeight
  const ctx = canvas.getContext('2d')
  ctx.setTransform(ratio, 0, 0, ratio, 0, 0)
  ctx.clearRect(0, 0, width, height)

  const around = new Set(focus ? [focus] : [])
  if (focus) {
    for (const l of focus.links) if (!hidden.has(l.type)) around.add(l.source).add(l.target)
  }

  drawLinks(ctx, graph, hidden, focus, is3d)

  const visible = graph.nodes.filter((n) => n.near >= 0)
  if (is3d) visible.sort((a, b) => a.near - b.near)
  for (const n of visible) {
    const dim = focus && !around.has(n)
    if (is3d) {
      const r = Math.max(n.sr, 0.8)
      ctx.globalAlpha = dim ? 0.12 : 0.45 + 0.55 * n.near
      ctx.drawImage(ball(n.color), n.sx - r, n.sy - r, 2 * r, 2 * r)
    } else {
      ctx.globalAlpha = dim ? 0.15 : 1
      ctx.beginPath()
      ctx.arc(n.sx, n.sy, n.sr, 0, 2 * Math.PI)
      ctx.fillStyle = n.color
      ctx.fill()
    }
  }
  ctx.globalAlpha = 1
  if (focus && focus.near >= 0) {
    ctx.beginPath()
    ctx.arc(focus.sx, focus.sy, focus.sr + 3, 0, 2 * Math.PI)
    ctx.strokeStyle = '#ffffff'
    ctx.lineWidth = 2
    ctx.stroke()
  }

  // Nhãn: nút được viện dẫn nhiều trước, bỏ nhãn nào đè lên nhãn đã vẽ.
  ctx.font = '12px "Be Vietnam Pro", system-ui, sans-serif'
  ctx.textAlign = 'center'
  ctx.lineJoin = 'round'
  ctx.lineWidth = 3
  ctx.strokeStyle = BACKGROUND
  const boxes = []
  for (const n of focus ? around : graph.byCited) {
    if (n.near < 0 || (!focus && n.sr <= 9)) continue
    const x = n.sx
    const y = n.sy + n.sr + 14
    if (x < -60 || y < 0 || x > width + 60 || y > height + 14) continue
    const w = ctx.measureText(n.number).width / 2 + 4
    if (boxes.some((b) => Math.abs(b.x - x) < b.w + w && Math.abs(b.y - y) < 15)) continue
    boxes.push({ x, y, w })
    ctx.strokeText(n.number, x, y)
    ctx.fillStyle = n === focus ? '#ffffff' : '#c9d9f2'
    ctx.fillText(n.number, x, y)
  }
}
