import { useEffect, useRef, useState } from 'react'
import { createRoot } from 'react-dom/client'
import {
  getDocument,
  GlobalWorkerOptions,
  type PDFDocumentProxy,
} from 'pdfjs-dist'
import worker from 'pdfjs-dist/build/pdf.worker.min.mjs?url'
import { mirror, place, type Point } from './scroll'
import s from './view.module.css'

GlobalWorkerOptions.workerSrc = worker
const sides = ['original', 'revised'] as const
type Side = (typeof sides)[number]
type Pair<T> = Record<Side, T>
type Word = {
  text: string
  page: number
  x: number
  y: number
  width: number
  height: number
}
type Change = Pair<Word[]> & {
  id: number
  type: 'added' | 'removed' | 'modified'
  pages: Pair<number>
}
type Result = {
  anchors?: Record<string, Point[]>
  pages: Pair<number>
  changes: Change[]
}
type Review = Result & { key?: number; files?: Pair<File> }
type Limits = { maxBytes: number; maxPages: number }
let reviewId = 0

function Preview({
  side,
  review,
  page,
  active,
  zoom,
  paneRef,
  onScroll,
}: {
  paneRef: React.RefObject<HTMLDivElement | null>
  onScroll: () => void
  side: Side
  review: Review
  page: number
  active?: Change
  zoom: number
}) {
  const file = review.files?.[side]
  const [url, setUrl] = useState('')
  const [pdf, setPdf] = useState<PDFDocumentProxy>()
  const [failed, setFailed] = useState(false)
  const [rendered, setRendered] = useState(0)
  const canvas = useRef<HTMLCanvasElement>(null)
  const paper = useRef<HTMLDivElement>(null)
  useEffect(() => {
    const source = file
      ? URL.createObjectURL(file)
      : '/api/samples/handbook-' + side + '?v=2'
    setUrl(source)
    const task = getDocument({ url: source })
    let live = true
    task.promise
      .then((doc) => {
        if (live) setPdf(doc)
      })
      .catch(() => {
        if (live) setFailed(true)
      })
    return () => {
      live = false
      void task.destroy()
      if (file) URL.revokeObjectURL(source)
    }
  }, [side, file])

  useEffect(() => {
    if (!pdf || !canvas.current || page > review.pages[side]) return
    const element = canvas.current
    let live = true
    let cancel: (() => void) | undefined
    setRendered(0)
    setFailed(false)
    pdf
      .getPage(page)
      .then(async (sheet) => {
        if (!live) return
        const base = sheet.getViewport({ scale: 1 })
        const viewport = sheet.getViewport({
          scale: Math.min(1800 / base.width, 3200 / base.height),
        })
        element.width = Math.ceil(viewport.width)
        element.height = Math.ceil(viewport.height)
        const task = sheet.render({ canvas: element, viewport })
        cancel = () => task.cancel()
        await task.promise
        if (live) setRendered(page)
      })
      .catch(() => {
        if (live) setFailed(true)
      })
    return () => {
      live = false
      cancel?.()
    }
  }, [pdf, page, review, side])

  useEffect(() => {
    const container = paper.current?.parentElement
    if (!container || !rendered) return
    const focus = paper.current?.querySelector<HTMLElement>(
      '[data-active="true"]',
    )
    const counterpart =
      active?.[side === 'original' ? 'revised' : 'original'][0]
    const y =
      focus?.offsetTop ??
      (counterpart?.y ?? 0) * (paper.current?.clientHeight ?? 0)
    place(
      container,
      y - container.clientHeight / 2,
      focus ? focus.offsetLeft - container.clientWidth / 2 : 0,
    )
  }, [active, rendered, zoom])

  const missing = page > review.pages[side]
  const name = file?.name ?? 'handbook-' + side + '.pdf'
  return (
    <section>
      <header>
        <strong>
          {side} {missing ? '' : '· ' + page + ' / ' + review.pages[side]}
        </strong>
        <a href={url} download={name} title={name}>
          {name}
        </a>
      </header>
      <div
        className={s.scroll}
        ref={paneRef}
        onScroll={onScroll}
        role="region"
        aria-label={side + ' document'}
        tabIndex={0}
        data-ready={rendered === page && !missing && !failed}
      >
        {missing ? (
          <p>No corresponding page</p>
        ) : failed ? (
          <p role="alert">Could not display this PDF.</p>
        ) : (
          <div ref={paper} className={s.paper} style={{ width: zoom + '%' }}>
            <canvas
              key={page}
              ref={canvas}
              aria-label={side + ' page ' + page}
              style={{ visibility: rendered === page ? 'visible' : 'hidden' }}
            />
            {rendered === page &&
              review.changes
                .filter((c) => c.pages[side] === page)
                .map((c) =>
                  c[side].map((w, i) => (
                    <mark
                      key={c.id + '-' + i}
                      data-active={active === c}
                      title={w.text}
                      className={s[c.type]}
                      style={{
                        left: w.x * 100 + '%',
                        top: w.y * 100 + '%',
                        width: w.width * 100 + '%',
                        height: w.height * 100 + '%',
                      }}
                    />
                  )),
                )}
          </div>
        )}
      </div>
    </section>
  )
}

function Viewer({ review }: { review: Review }) {
  const { pages, changes } = review
  const [zoom, setZoom] = useState(100)
  const [selected, setSelected] = useState(changes.length ? 0 : -1)
  const [manual, setManual] = useState(1)
  const active = changes[selected]
  const shown = active?.pages ?? { original: manual, revised: manual }
  const page = active ? Math.max(...Object.values(shown)) : manual
  const [linked, setLinked] = useState(true)
  const panes = {
    original: useRef<HTMLDivElement>(null),
    revised: useRef<HTMLDivElement>(null),
  }
  const lastSide = useRef<Side>('original')
  const points = review.anchors?.[shown.original + ':' + shown.revised] ?? []
  function sync(side: Side, force = false) {
    const from = panes[side].current
    const to = panes[side === 'original' ? 'revised' : 'original'].current
    if (from?.dataset.ready !== 'true' || to?.dataset.ready !== 'true') return
    if (!linked && !force) {
      lastSide.current = side
      return
    }
    if (mirror(from, to, points, side === 'revised', force))
      lastSide.current = side
  }
  const count = Math.max(...Object.values(pages))
  const anchor = (c: Change) => Math.max(c.pages.original, c.pages.revised)
  function jump(n: number) {
    setManual(n)
    setSelected(
      changes.findIndex((c) => c.pages.original === n && c.pages.revised === n),
    )
  }
  const next = active
    ? selected + 1
    : changes.findIndex((c) => anchor(c) >= page)
  const prev = active ? selected - 1 : (next < 0 ? changes.length : next) - 1
  return (
    <>
      <nav>
        <div className={s.controls}>
          <button
            disabled={page === 1}
            onClick={() => jump(page - 1)}
            aria-label="Previous page"
          >
            ‹
          </button>
          <select
            aria-label="Page"
            value={page}
            onChange={(e) => jump(Number(e.target.value))}
          >
            {Array.from({ length: count }, (_, i) => (
              <option key={i} value={i + 1}>
                Page {i + 1} of {count}
              </option>
            ))}
          </select>
          <button
            disabled={page === count}
            onClick={() => jump(page + 1)}
            aria-label="Next page"
          >
            ›
          </button>
        </div>
        <div className={s.controls}>
          <button disabled={prev < 0} onClick={() => setSelected(prev)}>
            Previous change
          </button>
          <strong aria-live="polite">
            {active
              ? active.id + ' of ' + changes.length
              : changes.length + ' changes'}
          </strong>
          <button
            disabled={next < 0 || next >= changes.length}
            onClick={() => setSelected(next)}
          >
            Next change
          </button>
        </div>
        <label className={s.sync}>
          <input
            type="checkbox"
            checked={linked}
            onChange={(e) => {
              setLinked(e.target.checked)
              if (e.target.checked) sync(lastSide.current, true)
            }}
          />
          Sync scrolling
        </label>
        <div className={s.controls}>
          <button
            aria-label="Zoom out"
            disabled={zoom <= 75}
            onClick={() => setZoom(zoom - 25)}
          >
            −
          </button>
          <output>{zoom}%</output>
          <button
            aria-label="Zoom in"
            disabled={zoom >= 200}
            onClick={() => setZoom(zoom + 25)}
          >
            +
          </button>
        </div>
      </nav>
      <div key={selected} className={s.summary} aria-live="polite">
        {active ? (
          <>
            <b className={s[active.type]}>{active.type}</b>
            <div>
              {active.original.length > 0 && (
                <del>{active.original.map((w) => w.text).join(' ')}</del>
              )}
              {active.type === 'modified' && ' → '}
              {active.revised.length > 0 && (
                <ins>{active.revised.map((w) => w.text).join(' ')}</ins>
              )}
            </div>
          </>
        ) : !changes.length ? (
          'No differences in extracted text.'
        ) : changes.some((c) => Object.values(c.pages).includes(page)) ? (
          'Use change navigation to view matched pages.'
        ) : (
          'No changes on this page.'
        )}
      </div>
      <div className={s.pair}>
        {sides.map((side) => (
          <Preview
            key={side}
            {...{ side, review, active, zoom }}
            paneRef={panes[side]}
            onScroll={() => sync(side)}
            page={shown[side]}
          />
        ))}
      </div>
    </>
  )
}

function App() {
  const [sample, setSample] = useState<Review & Limits>()
  const [custom, setCustom] = useState<Review>()
  const [files, setFiles] = useState<Partial<Pair<File>>>({})
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const form = useRef<HTMLFormElement>(null)
  const review = custom ?? sample
  useEffect(() => {
    fetch('/api/example')
      .then((r) => {
        if (!r.ok) throw Error()
        return r.json()
      })
      .then(setSample)
      .catch(() =>
        setError('Sample unavailable. Check the API or try your own files.'),
      )
  }, [])

  async function compareFiles() {
    const { original, revised } = files
    if (!original || !revised) return
    const body = new FormData()
    for (const file of [original, revised]) {
      if (!/\.(pdf|docx)$/i.test(file.name) || !file.size)
        return setError('Select two non-empty PDF or DOCX files.')
      if (sample && file.size > sample.maxBytes)
        return setError(
          'Each PDF must be at most ' + sample.maxBytes / 1048576 + ' MB.',
        )
    }
    body.append('original', original)
    body.append('revised', revised)
    setBusy(true)
    setError('')
    try {
      const response = await fetch('/api/compare', { method: 'POST', body })
      const data = await response.json()
      if (!response.ok) {
        setError(
          typeof data.detail === 'string'
            ? data.detail
            : 'Please select two valid PDF or DOCX files.',
        )
        return
      }
      const { previews, ...result } = data
      const displayed = { original, revised }
      for (const side of sides) {
        if (!previews?.[side]) continue
        const bytes = Uint8Array.from(atob(previews[side]), (c) =>
          c.charCodeAt(0),
        )
        displayed[side] = new File(
          [bytes],
          displayed[side].name.replace(/\.docx$/i, ' (Word preview).pdf'),
          {
            type: 'application/pdf',
          },
        )
      }
      setCustom({ ...result, key: ++reviewId, files: displayed })
    } catch {
      setError(
        'Comparison unavailable. Check that the API is running and retry.',
      )
    } finally {
      setBusy(false)
    }
  }

  return (
    <main>
      <small>
        DOCUMENT REVIEW &nbsp; / &nbsp; {custom ? 'YOUR FILES' : 'SAMPLE FILES'}
      </small>
      <h1>Document comparison</h1>
      <form
        ref={form}
        onSubmit={(e) => {
          e.preventDefault()
          void compareFiles()
        }}
      >
        {sides.map((side) => (
          <label key={side}>
            {side} file
            <input
              aria-label={
                side === 'original' ? 'Original file' : 'Revised file'
              }
              type="file"
              accept=".pdf,.docx,application/pdf,application/vnd.openxmlformats-officedocument.wordprocessingml.document"
              disabled={busy}
              onChange={(e) => {
                setFiles({ ...files, [side]: e.target.files?.[0] })
                setError('')
              }}
            />
          </label>
        ))}
        <button
          className={s.primary}
          disabled={busy || !files.original || !files.revised}
        >
          {busy ? 'Processing…' : 'Compare files'}
        </button>
        <button
          type="button"
          disabled={busy}
          onClick={() => {
            form.current?.reset()
            setCustom(undefined)
            setFiles({})
            setError('')
          }}
        >
          Reset to sample
        </button>
      </form>
      <p className={s.hint}>
        PDF or DOCX{' '}
        {sample &&
          '· ' +
            sample.maxPages +
            ' pages and ' +
            sample.maxBytes / 1048576 +
            ' MB per file'}{' '}
        · Word files are converted locally to PDF for preview.
      </p>
      {error && (
        <p role="alert">
          {error} {review && 'The previous comparison is still displayed.'}
        </p>
      )}
      {review ? (
        <Viewer key={review.key ?? 0} review={review} />
      ) : (
        !error && 'Loading samples…'
      )}
    </main>
  )
}
createRoot(document.getElementById('root')!).render(<App />)
