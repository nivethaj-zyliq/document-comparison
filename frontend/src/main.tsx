import { useEffect, useRef, useState } from 'react'
import { createRoot } from 'react-dom/client'
import { getDocument, GlobalWorkerOptions } from 'pdfjs-dist'
import worker from 'pdfjs-dist/build/pdf.worker.min.mjs?url'
import s from './view.module.css'

GlobalWorkerOptions.workerSrc = worker
type Word = { text:string, x:number, y:number, width:number, height:number }
type Side = 'original' | 'revised'
type Change = Record<Side, Word[]>

function Preview({side, words, zoom}:{side:Side, words:Word[], zoom:number}) {
  const canvas = useRef<HTMLCanvasElement>(null)
  const [error, setError] = useState(false)
  useEffect(() => {
    const task = getDocument({url:'/api/samples/' + side})
    task.promise.then(async pdf => {
      const page = await pdf.getPage(1)
      const viewport = page.getViewport({scale:3})
      const element = canvas.current!
      element.width = viewport.width
      element.height = viewport.height
      await page.render({canvas:element, viewport}).promise
    }).catch(() => setError(true))
    return () => { void task.destroy() }
  }, [side])
  return <section>
    <header><strong>{side}</strong><span>{side}.pdf</span></header>
    <div className={s.scroll}>
      {error && <p>Unable to render PDF. Check the API and reload.</p>}
      <div className={s.paper} style={{width:zoom+'%'}}>
        <canvas ref={canvas} aria-label={side+' agreement'}/>
        {words.map((w,i) => <mark key={i} title={w.text} className={s[side]}
          style={{left:w.x*100+'%',top:w.y*100+'%',width:w.width*100+'%',height:w.height*100+'%'}} />)}
      </div>
    </div>
  </section>
}

function App() {
  const [changes, setChanges] = useState<Change[]>([])
  const [zoom, setZoom] = useState(100)
  const [status, setStatus] = useState('Comparing samples…')
  useEffect(() => {
    fetch('/api/demo').then(r => {
      if (!r.ok) throw Error()
      return r.json()
    }).then(data => {
      setChanges(data)
      setStatus(data.length ? '' : 'No changes')
    }).catch(() => setStatus('Start the API and reload to compare.'))
  }, [])
  return <main>
    <small>PDF REVIEW &nbsp; / &nbsp; SAMPLE FILES</small>
    <h1>Document comparison</h1>
    <nav>
      <div aria-live="polite">{status || changes.map((change,i) =>
        <div key={i}>Page 1 &nbsp; <del>{change.original.map(w=>w.text).join(' ')}</del> → <ins>{change.revised.map(w=>w.text).join(' ')}</ins></div>)}</div>
      <div><button aria-label="Zoom out" disabled={zoom<=75} onClick={()=>setZoom(zoom-25)}>−</button>
        <output>{zoom}%</output>
        <button aria-label="Zoom in" disabled={zoom>=200} onClick={()=>setZoom(zoom+25)}>+</button></div>
    </nav>
    <div className={s.pair}>
      {(['original','revised'] as const).map(side =>
        <Preview key={side} side={side} words={changes.flatMap(c=>c[side])} zoom={zoom}/>)}
    </div>
  </main>
}
createRoot(document.getElementById('root')!).render(<App/>)
