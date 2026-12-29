export type Point = [number, number]
type Dimensions = Pick<
  HTMLElement,
  'scrollTop' | 'scrollHeight' | 'clientHeight'
>

// Interpolate between matching lines that can be centered in both panes.
// The endpoints keep the top and bottom reachable even after insertions.
export function mapScroll(
  source: Dimensions,
  target: Dimensions,
  points: Point[],
  reverse: boolean,
  sourcePageHeight = source.scrollHeight,
  targetPageHeight = target.scrollHeight,
) {
  const limit = source.scrollHeight - source.clientHeight
  const end = target.scrollHeight - target.clientHeight
  if (limit <= 0 || end <= 0) return 0
  const position = Math.max(0, Math.min(source.scrollTop, limit))
  let x = 0,
    y = 0
  for (const pair of points) {
    const from = limit / 2 + (pair[reverse ? 1 : 0] - 0.5) * sourcePageHeight
    const to = end / 2 + (pair[reverse ? 0 : 1] - 0.5) * targetPageHeight
    if (from <= x || to <= y || from >= limit || to >= end) continue
    if (position <= from) return y + ((position - x) * (to - y)) / (from - x)
    x = from
    y = to
  }
  return y + ((position - x) * (end - y)) / (limit - x)
}

// Remember actual, browser-clamped positions. Programmatic scroll events
// arrive asynchronously and must not drive the other pane back again.
const applied = new WeakMap<HTMLElement, Point>()
export function place(pane: HTMLElement, top: number, left: number) {
  pane.scrollTop = top
  pane.scrollLeft = left
  applied.set(pane, [pane.scrollTop, pane.scrollLeft])
}

export function mirror(
  source: HTMLElement,
  target: HTMLElement,
  points: Point[],
  reverse: boolean,
  force = false,
) {
  const previous = applied.get(source)
  applied.delete(source)
  if (
    !force &&
    previous &&
    previous[0] === source.scrollTop &&
    previous[1] === source.scrollLeft
  )
    return false
  const across = source.scrollWidth - source.clientWidth
  const left =
    across > 0
      ? (source.scrollLeft / across) * (target.scrollWidth - target.clientWidth)
      : 0
  // The scroll ranges include equal margins above and below each PDF.
  const top = mapScroll(
    source,
    target,
    points,
    reverse,
    source.firstElementChild?.getBoundingClientRect().height,
    target.firstElementChild?.getBoundingClientRect().height,
  )
  place(target, top, left)
  return true
}
