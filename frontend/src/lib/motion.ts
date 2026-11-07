const reduced = window.matchMedia('(prefers-reduced-motion: reduce)')

export const scrollBehavior = (): ScrollBehavior => (reduced.matches ? 'auto' : 'smooth')

/** Apply a query cache change inside a view transition, so items glide to their new places. */
export function withTransition(change: () => void) {
  if (reduced.matches || !('startViewTransition' in document)) {
    change()
    return
  }
  const root = document.documentElement
  root.dataset.transition = ''
  const transition = document.startViewTransition(async () => {
    change()
    // TanStack Query tells React in a zero-delay timer. This one is queued after it.
    await new Promise((resolve) => setTimeout(resolve))
  })
  void transition.finished.finally(() => delete root.dataset.transition)
}
