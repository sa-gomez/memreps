const MINUTE = 60_000
const HOUR = 60 * MINUTE
const DAY = 24 * HOUR

function oneDecimal(value: number): string {
  return value >= 10 ? String(Math.round(value)) : String(Math.round(value * 10) / 10)
}

/** Compact interval like Anki's: "<1m", "10m", "3h", "4d", "2.5mo", "1.2y". */
export function formatInterval(ms: number): string {
  if (ms < MINUTE) return '<1m'
  if (ms < HOUR) return `${Math.round(ms / MINUTE)}m`
  if (ms < DAY) return `${Math.round(ms / HOUR)}h`
  const days = ms / DAY
  if (days < 30) return `${Math.round(days)}d`
  if (days < 365) return `${oneDecimal(days / 30.44)}mo`
  return `${oneDecimal(days / 365.25)}y`
}

/** "now" if due, otherwise "in 3d". */
export function formatDue(iso: string, now: number = Date.now()): string {
  const ms = new Date(iso).getTime() - now
  return ms <= 0 ? 'now' : `in ${formatInterval(ms)}`
}
