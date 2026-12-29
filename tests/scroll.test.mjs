import { test } from 'node:test'
import assert from 'node:assert/strict'
import { mapScroll, mirror, place } from '../frontend/src/scroll.ts'

function pane(top, height = 1000) {
  return {
    scrollTop: top,
    scrollHeight: height,
    clientHeight: 200,
    scrollLeft: 0,
    scrollWidth: 600,
    clientWidth: 400,
  }
}

test('matching lines align across insertions and in reverse', () => {
  const a = pane(300),
    b = pane(500)
  const points = [
    [0.4, 0.6],
    [0.7, 0.8],
  ]
  assert.equal(mapScroll(a, b, points, false), 500)
  assert.equal(mapScroll(b, a, points, true), 300)
  a.scrollTop = 450
  assert.equal(mapScroll(a, b, points, false), 600)
})

test('unmatched pages use the relative scroll range, including boundaries', () => {
  const a = pane(400),
    b = pane(0, 1400)
  assert.equal(mapScroll(a, b, [], false), 600)
  a.scrollTop = 800
  assert.equal(mapScroll(a, b, [[0.7, 0.6]], false), 1200)
  assert.equal(mapScroll(pane(0, 200), b, [], false), 0)
  assert.equal(mapScroll(a, pane(0, 200), [], false), 0)
})

test('zoomed horizontal scrolling and programmatic feedback suppression', () => {
  const a = pane(400),
    b = pane(0)
  a.scrollLeft = 60
  b.scrollWidth = 800
  assert.equal(mirror(a, b, [], false), true)
  assert.equal(b.scrollLeft, 120)
  assert.equal(b.scrollTop, 400)
  assert.equal(mirror(b, a, [], true), false)
  place(a, 20, 0)
  assert.equal(mirror(a, b, [], false), false)
  mirror(a, b, [], false, true)
  assert.equal(b.scrollTop, 20)
})

test('page coordinates exclude the padding around the PDF', () => {
  const from = pane(400),
    to = pane(0)
  assert.equal(mapScroll(from, to, [[0.5, 0.6]], false, 950, 950), 495)
})
