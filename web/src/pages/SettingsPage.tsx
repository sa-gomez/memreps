import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { api, unwrap } from '../api/client'

export function SettingsPage() {
  const queryClient = useQueryClient()
  const me = useQuery({ queryKey: ['me'], queryFn: async () => unwrap(await api.GET('/me')) })
  const [retention, setRetention] = useState<number | null>(null)
  const value = retention ?? me.data?.desired_retention ?? 0.9

  const save = useMutation({
    mutationFn: async (desired_retention: number) =>
      unwrap(await api.PATCH('/me', { body: { desired_retention } })),
    onSuccess: (user) => {
      queryClient.setQueryData(['me'], user)
      setRetention(null)
      void queryClient.invalidateQueries({ queryKey: ['queue'] })
    },
  })

  if (me.isPending) return <p className="muted">Loading…</p>
  if (me.isError) return <p className="error">Couldn't load settings: {me.error.message}</p>

  const dirty = retention !== null && retention !== me.data.desired_retention

  return (
    <section className="card stack">
      <h2>Settings</h2>
      <p className="muted">Signed in as {me.data.email}</p>
      <label>
        Desired retention: <strong>{Math.round(value * 100)}%</strong>
        <input
          type="range"
          min={0.8}
          max={0.97}
          step={0.01}
          value={value}
          onChange={(e) => setRetention(Number(e.target.value))}
        />
      </label>
      <p className="muted small">
        The chance you'll still remember an item when it comes up for review. Higher means more
        frequent reviews and better recall; lower means fewer reviews and more forgetting. 90% is
        a good default.
      </p>
      {save.isError && <p className="error">Couldn't save: {save.error.message}</p>}
      <div className="row actions">
        <button
          type="button"
          className="primary"
          disabled={!dirty || save.isPending}
          onClick={() => save.mutate(value)}
        >
          {save.isPending ? 'Saving…' : 'Save'}
        </button>
        {save.isSuccess && !dirty && <span className="muted small">Saved</span>}
      </div>
    </section>
  )
}
