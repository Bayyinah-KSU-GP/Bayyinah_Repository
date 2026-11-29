import { useCallback, useEffect, useState } from 'react'

/** Three pages, selected by the URL hash (#/, #/analyze, #/about): no router package needed. */
const ROUTES = ['/', '/analyze', '/about']
const read = () => {
  const p = (window.location.hash || '#/').slice(1) || '/'
  return ROUTES.includes(p) ? p : '/'
}

export function useRoute() {
  const [route, setRoute] = useState(read)
  useEffect(() => {
    const onChange = () => { setRoute(read()); window.scrollTo({ top: 0 }) }
    window.addEventListener('hashchange', onChange)
    return () => window.removeEventListener('hashchange', onChange)
  }, [])
  const go = useCallback((path) => {
    if (read() === path) window.scrollTo({ top: 0, behavior: 'smooth' })
    else window.location.hash = path
  }, [])
  return [route, go]
}
