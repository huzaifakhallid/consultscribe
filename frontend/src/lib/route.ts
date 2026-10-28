import { useEffect, useState } from 'react'

export type Route = { page: 'list' } | { page: 'consultation'; id: number }

function parse(hash: string): Route {
  const match = /^#\/consultations\/(\d+)$/.exec(hash)
  return match ? { page: 'consultation', id: Number(match[1]) } : { page: 'list' }
}

export function useRoute(): Route {
  const [route, setRoute] = useState(() => parse(window.location.hash))
  useEffect(() => {
    const onChange = () => setRoute(parse(window.location.hash))
    window.addEventListener('hashchange', onChange)
    return () => window.removeEventListener('hashchange', onChange)
  }, [])
  return route
}

export const goTo = (path: string) => {
  window.location.hash = path
}
