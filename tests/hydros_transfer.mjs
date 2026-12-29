// Offline study only. Supply a trusted checkout of Hydros on the command line.
// Compare reconstructions at the same final grid size and view time.
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { resolve } from 'node:path'
import { pathToFileURL } from 'node:url'

const [root, option] = process.argv.slice(2)
assert(root && (!option || option === '--json'), 'Usage: node tests/hydros_transfer.mjs HYDROS_ROOT [--json]')
const source = name => import(pathToFileURL(resolve(root, 'src', name + '.js')))
const example = name => JSON.parse(readFileSync(resolve(root, 'examples', name + '.json'), 'utf8'))
const { field } = await source('field')
const { preset } = await source('model')
const { fitSurface, reconstruct, errors } = await source('gaussian')
const { environment } = await source('climate')
const { tank } = await source('transport')

const results = []
const cases = [
  ['Swell over a shelf', 1], ['Wind fetch', 12], ['Passing wave group', 18],
  ['Freezing lake', 1], ['Titan freeze', 1], ['Titan freeze', 1, 15],
]
const budgets = [384, 1024, 2304]
for (const [name, time, pores = 0] of cases) {
  const recipe = { ...preset(name), pores }
  for (const seed of [1729, 101, 509]) {
    const fine = field(recipe, seed, 160)
    const direct = field(recipe, seed, 64)
    const decode = (f, count) => reconstruct(fitSurface(f, recipe, seed, count), recipe.span, 64)
    // Hydros reuses its frame arrays. Capture the change before advancing.
    const start = fine.frame(time)
    const before = start.h.slice()
    const priorFits = budgets.map(count => decode(start, count).h)
    const frame = fine.frame(time + .1)
    const previous = direct.frame(time).h.slice()
    const coarse = direct.frame(time + .1)
    const delta = (a, b) => ({ n: a.n, h: a.h.map((v, i) => v - b[i]) })
    const referenceChange = delta(frame, before)
    const compare = (current, prior) => {
      assert.equal(current.n, 64)
      const spatial = errors(frame, current, recipe.span)
      const temporal = errors(referenceChange, delta(current, prior), recipe.span)
      const metrics = { ...spatial, changeRMS: temporal.heightRMS }
      assert(Object.values(metrics).every(Number.isFinite))
      return metrics
    }
    const baseline = compare(coarse, previous)
    const fits = budgets.map(count => decode(frame, count))
    const { env } = frame.transport
    const { outgoing, residual } = frame.budget
    assert(Math.abs(residual) < 1e-6 && Math.abs(env.balanceJ) < 1e-4)
    assert(Math.abs(outgoing - coarse.budget.outgoing) < 1e-6)
    const scores = budgets.map((count, i) => ({ count, ...compare(fits[i], priorFits[i]) }))
    assert.deepEqual(fine.frame(time).h, before)
    if (name === 'Titan freeze') {
      assert.equal(env.ice.floats, pores === 15)
      assert(pores ? env.cover > 0 && env.bedIce === 0 : env.cover === 0 && env.bedIce > 0)
    }
    results.push({ name, time: time + .1, seed, pores, outgoing, residual, bedIce: env.bedIce,
      cover: env.cover, baseline, scores })
  }
}

const precipitation = []
for (const [name, kind] of [['Wind fetch', 'rain'], ['Titan freeze', 'methaneRain']]) {
  const recipe = preset(name)
  const event = example(kind)
  const model = tank({ ...recipe, event }, event.seed)
  const amount = event.liquidKgM2 + event.solidKgM2
  for (const t of [0, 10, 20, 10]) {
    const budget = model.advance(t)
    assert(budget.rain > 0 && Math.abs(budget.residual) < 1e-6)
    assert(Math.abs(model.env.inventory - environment(recipe).inventory - amount) < 1e-6)
  }
  precipitation.push({ name, material: event.material, kgM2: amount })
}

if (option === '--json') console.log(JSON.stringify({ results, precipitation }, null, 2))
else for (const [index, count] of budgets.entries()) {
  const wins = metric => results.filter(r => r.scores[index][metric] < r.baseline[metric]).length
  console.log(count, 'kernels, wins over direct grid across', results.length,
    'cases · height', wins('heightRMS'), '· slope', wins('slopeRMS'), '· change', wins('changeRMS'))
}
