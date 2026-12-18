import { useEffect, useRef, useState } from 'react'
import { createRoot } from 'react-dom/client'
import { getDocument, GlobalWorkerOptions } from 'pdfjs-dist'
import worker from 'pdfjs-dist/build/pdf.worker.min.mjs?url'
import s from './view.module.css'

GlobalWorkerOptions.workerSrc = worker
type Word = { text:string, x:number, y:number, width:number, height:number }
type Side = 'original' | 'revised'
type Change = Record<Side, Word[]>

function Preview({side, words, zoom, number}:{number:number, side:Side, words:Word[], zoom:number}) {
  const canvas = useRef<HTMLCanvasElement>(null)
  const [error, setError] = useState(false)
  useEffect(() => {
    const task = getDocument({url:'/api/samples/handbook-' + side})
    task.promise.then(async pdf => {
      const page = await pdf.getPage(number)
      const viewport = page.getViewport({scale:3})
      const element = canvas.current!
      element.width = viewport.width
      element.height = viewport.height
      await page.render({canvas:element, viewport}).promise
    }).catch(() => setError(true))
    return () => { void task.destroy() }
  }, [side, number])
  return <section>
    <header><strong>{side}</strong><a href={`/api/samples/handbook-${side}`} download={`handbook-${side}.pdf`}>Download PDF</a></header>
    <div className={s.scroll}>
      {error && <p>Unable to render PDF. Check the API and reload.</p>}
      <div className={s.paper} style={{width:zoom+'%'}}>
        <canvas ref={canvas} aria-label={side+' handbook'}/>
        {words.map((w,i) => <mark key={i} title={w.text} className={s[side]}
          style={{left:w.x*100+'%',top:w.y*100+'%',width:w.width*100+'%',height:w.height*100+'%'}} />)}
      </div>
    </div>
  </section>
}

function App() {
  const [pages, setPages] = useState<Change[][]>([])
  const [index, setIndex] = useState(0)
  const changes = pages[index] ?? []
  const next = pages.findIndex((items,i) => i > index && items.length > 0)
  const previous = pages.slice(0,index).map(items => items.length > 0).lastIndexOf(true)
  const [zoom, setZoom] = useState(100)
  const [status, setStatus] = useState('Comparing samples…')
  useEffect(() => {
    fetch('/api/handbook').then(r => {
      if (!r.ok) throw Error()
      return r.json()
    }).then(data => {
      setPages(data)
      setStatus('')
    }).catch(() => setStatus('Start the API and reload to compare.'))
  }, [])
  return <main>
    <small>PDF REVIEW &nbsp; / &nbsp; SAMPLE FILES</small>
    <h1>Document comparison</h1>
    <nav>
      <div className={s.controls}>
        <button disabled={!index} onClick={()=>setIndex(index-1)} aria-label="Previous page">‹</button>
        <select aria-label="Page" value={index} onChange={e=>setIndex(Number(e.target.value))}>
          {pages.map((_, i) => <option key={i} value={i}>Page {i+1} of {pages.length}</option>)}
        </select>
        <button disabled={index+1>=pages.length} onClick={()=>setIndex(index+1)} aria-label="Next page">›</button>
      </div>
      <div className={s.controls}>
        <button disabled={previous<0} onClick={()=>setIndex(previous)}>Previous change</button>
        <button disabled={next<0} onClick={()=>setIndex(next)}>Next change</button>
      </div>
    </nav>
    <nav>
      <div aria-live="polite">{status || (!changes.length && "No changes on this page") || changes.map((change,i) =>
        <div key={i}>{change.original.length > 0 && <del>{change.original.map(w=>w.text).join(' ')}</del>} {change.original.length && change.revised.length ? " → " : ""} {change.revised.length > 0 && <ins>{change.revised.map(w=>w.text).join(' ')}</ins>}</div>)}</div>
      <div><button aria-label="Zoom out" disabled={zoom<=75} onClick={()=>setZoom(zoom-25)}>−</button>
        <output>{zoom}%</output>
        <button aria-label="Zoom in" disabled={zoom>=200} onClick={()=>setZoom(zoom+25)}>+</button></div>
    </nav>
    <div className={s.pair}>
      {(['original','revised'] as const).map(side =>
        <Preview key={side+index} number={index+1} side={side} words={changes.flatMap(c=>c[side])} zoom={zoom}/>)}
    </div>
  </main>
}
createRoot(document.getElementById('root')!).render(<App/>)
