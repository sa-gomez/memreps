import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { type FormEvent, useState } from 'react'
import { api, type Item, unwrap } from '../api/client'
import { formatDue } from '../lib/format'

interface Draft {
  content: string
  prompt: string
  source: string
  notes: string
}

const EMPTY: Draft = { content: '', prompt: '', source: '', notes: '' }

function toDraft(item: Item): Draft {
  return {
    content: item.content,
    prompt: item.prompt ?? '',
    source: item.source ?? '',
    notes: item.notes ?? '',
  }
}

// Empty optional fields are sent as null so the API clears them.
function toBody(draft: Draft) {
  const optional = (value: string) => (value.trim() ? value : null)
  return {
    content: draft.content,
    prompt: optional(draft.prompt),
    source: optional(draft.source),
    notes: optional(draft.notes),
  }
}

function ItemForm({
  initial,
  submitLabel,
  onSubmit,
  onCancel,
}: {
  initial: Draft
  submitLabel: string
  onSubmit: (draft: Draft) => Promise<unknown>
  onCancel?: () => void
}) {
  const [draft, setDraft] = useState(initial)
  const [error, setError] = useState<string | null>(null)
  const [pending, setPending] = useState(false)
  const set = (field: keyof Draft) => (e: { target: { value: string } }) =>
    setDraft((d) => ({ ...d, [field]: e.target.value }))

  async function submit(event: FormEvent) {
    event.preventDefault()
    setError(null)
    setPending(true)
    try {
      await onSubmit(draft)
      if (!onCancel) setDraft(EMPTY)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Something went wrong')
    } finally {
      setPending(false)
    }
  }

  return (
    <form className="stack" onSubmit={submit}>
      <label>
        What do you want to remember?
        <textarea
          required
          rows={3}
          value={draft.content}
          onChange={set('content')}
          placeholder="The capital of Australia is Canberra"
        />
      </label>
      <label>
        Prompt <span className="muted">(optional question to test yourself)</span>
        <input value={draft.prompt} onChange={set('prompt')} placeholder="Capital of Australia?" />
      </label>
      <div className="row">
        <label>
          Source <span className="muted">(optional)</span>
          <input value={draft.source} onChange={set('source')} />
        </label>
        <label>
          Notes <span className="muted">(optional)</span>
          <input value={draft.notes} onChange={set('notes')} />
        </label>
      </div>
      {error && <p className="error" role="alert">{error}</p>}
      <div className="row actions">
        <button type="submit" className="primary" disabled={pending}>
          {pending ? 'Saving…' : submitLabel}
        </button>
        {onCancel && (
          <button type="button" onClick={onCancel}>
            Cancel
          </button>
        )}
      </div>
    </form>
  )
}

function ItemRow({ item }: { item: Item }) {
  const queryClient = useQueryClient()
  const [editing, setEditing] = useState(false)
  const [confirmingDelete, setConfirmingDelete] = useState(false)
  const refresh = () =>
    Promise.all(
      ['items', 'queue', 'stats'].map((key) => queryClient.invalidateQueries({ queryKey: [key] })),
    )

  const remove = useMutation({
    mutationFn: async () =>
      unwrap(await api.DELETE('/items/{item_id}', { params: { path: { item_id: item.id } } })),
    onSuccess: refresh,
  })

  if (editing) {
    return (
      <li className="card">
        <ItemForm
          initial={toDraft(item)}
          submitLabel="Save"
          onCancel={() => setEditing(false)}
          onSubmit={async (draft) => {
            unwrap(
              await api.PATCH('/items/{item_id}', {
                params: { path: { item_id: item.id } },
                body: toBody(draft),
              }),
            )
            await refresh()
            setEditing(false)
          }}
        />
        {item.original_content_raw.trim() !== item.content && (
          <p className="muted small">Originally entered: {item.original_content_raw}</p>
        )}
      </li>
    )
  }

  return (
    <li className="card item">
      <div className="item-body">
        {item.prompt && <p className="muted small">{item.prompt}</p>}
        <p>{item.content}</p>
        <p className="muted small">
          {item.status} · due {formatDue(item.due)}
          {item.source && <> · {item.source}</>}
        </p>
      </div>
      <div className="row actions">
        <button type="button" onClick={() => setEditing(true)}>
          Edit
        </button>
        {confirmingDelete ? (
          <>
            <button type="button" className="danger" onClick={() => remove.mutate()}>
              Confirm delete
            </button>
            <button type="button" onClick={() => setConfirmingDelete(false)}>
              Keep
            </button>
          </>
        ) : (
          <button type="button" onClick={() => setConfirmingDelete(true)}>
            Delete
          </button>
        )}
      </div>
    </li>
  )
}

export function ItemsPage() {
  const queryClient = useQueryClient()
  const items = useQuery({
    queryKey: ['items'],
    queryFn: async () => unwrap(await api.GET('/items')),
  })

  return (
    <div className="stack">
      <section className="card">
        <h2>Add a memory item</h2>
        <ItemForm
          initial={EMPTY}
          submitLabel="Add"
          onSubmit={async (draft) => {
            unwrap(await api.POST('/items', { body: toBody(draft) }))
            await Promise.all(
              ['items', 'queue', 'stats'].map((key) =>
                queryClient.invalidateQueries({ queryKey: [key] }),
              ),
            )
          }}
        />
      </section>

      <section>
        <h2>Your items {items.data && <span className="muted">({items.data.length})</span>}</h2>
        {items.isPending && <p className="muted">Loading…</p>}
        {items.isError && <p className="error">Couldn't load items: {items.error.message}</p>}
        {items.data?.length === 0 && <p className="muted">Nothing here yet.</p>}
        <ul className="items">
          {items.data?.map((item) => <ItemRow key={item.id} item={item} />)}
        </ul>
      </section>
    </div>
  )
}
