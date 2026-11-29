import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useCallback, useEffect, useRef, useState } from 'react'
import { Link } from 'react-router'
import { api, type QueueEntry, type Rating, unwrap } from '../api/client'
import { formatDue, formatInterval } from '../lib/format'

const RATINGS: { rating: Rating; label: string; key: keyof QueueEntry['previews'] }[] = [
  { rating: 1, label: 'Again', key: 'again' },
  { rating: 2, label: 'Hard', key: 'hard' },
  { rating: 3, label: 'Good', key: 'good' },
  { rating: 4, label: 'Easy', key: 'easy' },
]

export function ReviewPage() {
  const queryClient = useQueryClient()
  const queue = useQuery({
    queryKey: ['queue'],
    queryFn: async () => unwrap(await api.GET('/reviews/queue', { params: { query: { limit: 20 } } })),
    // Short learning steps (1m, 10m) bring items back soon, so poll for newly due items.
    refetchInterval: 30_000,
  })
  const entry = queue.data?.entries[0]
  // Keyed by item id, so a new item on screen starts hidden without resetting state.
  const [revealedId, setRevealedId] = useState<string | null>(null)
  const revealed = entry !== undefined && revealedId === entry.item.id
  const reveal = useCallback(() => setRevealedId(entry?.item.id ?? null), [entry])
  const shownAt = useRef<number | null>(null)

  // New item on screen: restart the review timer.
  useEffect(() => {
    shownAt.current = Date.now()
  }, [entry?.item.id])

  const review = useMutation({
    mutationFn: async ({ id, rating }: { id: string; rating: Rating }) =>
      unwrap(
        await api.POST('/items/{item_id}/review', {
          params: { path: { item_id: id } },
          body: {
            rating,
            duration_ms: shownAt.current ? Date.now() - shownAt.current : null,
          },
        }),
      ),
    onSuccess: () => {
      // Hide the answer in case this item comes back later in the session.
      setRevealedId(null)
      void queryClient.invalidateQueries({ queryKey: ['queue'] })
      void queryClient.invalidateQueries({ queryKey: ['stats'] })
      void queryClient.invalidateQueries({ queryKey: ['items'] })
    },
  })

  const canRate = entry !== undefined && (entry.kind === 'reread' || revealed) && !review.isPending

  const rate = useCallback(
    (rating: Rating) => {
      if (entry && canRate) review.mutate({ id: entry.item.id, rating })
    },
    [entry, canRate, review],
  )

  useEffect(() => {
    function onKey(event: KeyboardEvent) {
      if (event.target instanceof HTMLInputElement || event.target instanceof HTMLTextAreaElement) {
        return
      }
      if (event.key === ' ' && entry?.kind === 'recall' && !revealed) {
        event.preventDefault()
        reveal()
      } else if (['1', '2', '3', '4'].includes(event.key)) {
        rate(Number(event.key) as Rating)
      }
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [entry, revealed, rate, reveal])

  if (queue.isPending) return <p className="muted">Loading…</p>
  if (queue.isError) return <p className="error">Couldn't load reviews: {queue.error.message}</p>

  if (!entry) {
    const nextDue = queue.data.next_due
    return (
      <section className="card empty">
        <h2>All caught up</h2>
        {nextDue ? (
          <p className="muted">Next review {formatDue(nextDue)}.</p>
        ) : (
          <p className="muted">
            Nothing to review yet. <Link to="/items">Add something to remember</Link>.
          </p>
        )}
      </section>
    )
  }

  // Previews were computed by the server when the queue was fetched.
  const fetchedAt = queue.dataUpdatedAt
  return (
    <section className="review">
      <p className="muted">{queue.data.due_count} due</p>
      <article className="card flashcard">
        <p className="front">{entry.front}</p>
        {entry.kind === 'recall' && revealed && (
          <>
            <hr />
            <p className="back">{entry.back}</p>
          </>
        )}
        {entry.item.source && <p className="muted small">Source: {entry.item.source}</p>}
      </article>

      {entry.kind === 'recall' && !revealed ? (
        <button type="button" className="primary wide" onClick={reveal}>
          Show answer <kbd>Space</kbd>
        </button>
      ) : (
        <div className="ratings">
          {RATINGS.map(({ rating, label, key }) => (
            <button
              key={rating}
              type="button"
              className={`rating rating-${key}`}
              disabled={!canRate}
              onClick={() => rate(rating)}
            >
              <span>{label}</span>
              <span className="small">
                {formatInterval(new Date(entry.previews[key]).getTime() - fetchedAt)}
              </span>
              <kbd>{rating}</kbd>
            </button>
          ))}
        </div>
      )}
      {review.isError && <p className="error">Couldn't save review: {review.error.message}</p>}
    </section>
  )
}
