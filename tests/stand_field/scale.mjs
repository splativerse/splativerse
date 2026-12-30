// Study-only comparison. Run with a Studies checkout and a Bodies bin directory.
import assert from 'node:assert/strict'
import { execFileSync } from 'node:child_process'
import { openSync, closeSync } from 'node:fs'
import { join, resolve } from 'node:path'
import { pathToFileURL } from 'node:url'

const [studies, bin] = process.argv.slice(2)
const load = file => import(pathToFileURL(resolve(studies, file)))
const { network } = await load('cosmos/src/web.js')
const { random } = await load('atlas/paint.js')
const example = new URL('../../../bodies/atlas/example.jsonl', import.meta.url)
function query(tool, args, input) {
  const fd = input ? openSync(input, 'r') : 'ignore'
  try {
    return JSON.parse(execFileSync(join(bin, tool), args, { stdio: [fd, 'pipe', 'inherit'], timeout: 10000 }))
  } finally {
    if (input) closeSync(fd)
  }
}

// Match web() at structure 0.5, before its scatter and bend. A non-cut
// rim shared by three wall triangles is one finite filament segment.
function overlap() {
  const rand = random(17305)
  const sites = Array.from({length: 24}, () => Array.from({length: 3}, () => 2*rand()-1))
  const { faces, edges, nodes } = network(sites)
  const key = p => p.map(x => Math.round(x * 1e6)).join(',')
  const rim = ({x, y}) => [key(x), key(y)].sort().join('/')
  const walls = new Map()
  for (const f of faces) {
    if (f.cut) continue
    const id = rim(f)
    if (!walls.has(id)) walls.set(id, new Set())
    walls.get(id).add(key(f.center))
  }
  assert.equal(edges.length, walls.size)
  const {x, y} = edges.find(e => walls.get(rim(e)).size === 3)
  const midpoint = x.map((v, i) => (v+y[i])/2)
  const distances = sites.map(p => Math.hypot(...p.map((v, i) => v-midpoint[i]))).sort((a,b) => a-b)
  assert.ok(distances[2]-distances[0] < 1e-9 && distances[3]-distances[0] > 1e-9)
  return {triangles: faces.length, edges: edges.length, nodes: nodes.length,
          midpoint, nearest: distances.slice(0, 4)}
}

function placement() {
  const path = query('atlas', ['--path', 'spiral'], example)
  assert.deepEqual(path.map(p => p.id), ['world', 'arc', 'cluster', 'group', 'spiral'])
  const orbit = query('atlas', ['--inspect', 'home.orbits'], example)
  assert.equal(orbit.parent, 'binary')
  assert.equal(orbit.value, 'centre')
  return {path: path.map(p => p.id), parent: orbit.parent, orbits: orbit.value}
}

function inventory() {
  const rows = new Map()
  function visit(key) {
    if (rows.has(key)) return
    assert.ok(rows.size < 32)
    const {value, unit, origin, dice, reads} = query('system', ['17305', '--inspect', key])
    const parents = reads.map(p => p.id+'.'+p.property)
    rows.set(key, {value, unit, origin, dice, parents})
    parents.forEach(visit)
  }
  for (const root of ['p2.rock', 'p2.mass', 'star.solids']) visit(root)
  assert.deepEqual(rows.get('p2.iron').parents, ['p2.ice'])
  assert.equal(rows.get('p2.iron').origin, 'drawn')
  assert.deepEqual(rows.get('star.metals').parents, [])
  assert.equal(rows.get('star.metals').origin, 'drawn')
  assert.ok(rows.get('p2.mass').parents.includes('star.metals'))
  assert.ok(rows.get('star.solids').parents.includes('star.metals'))
  return Object.fromEntries(rows)
}

for (const test of [overlap, placement, inventory]) {
  const result = test()
  const times = []
  for (let i=0; i<5; ++i) {
    const start = performance.now()
    const next = test()
    times.push(performance.now()-start)
    assert.deepEqual(next, result)
  }
  console.log(JSON.stringify({test: test.name, medianMs: times.sort((a,b) => a-b)[2], result}))
}
