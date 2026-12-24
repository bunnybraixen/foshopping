/** Must match the `Color` type in backend/app/schemas.py. */
export const COLORS: Record<string, string> = {
  rose: 'bg-rose-200 text-rose-900',
  blue: 'bg-sky-200 text-sky-900',
  amber: 'bg-amber-200 text-amber-900',
  green: 'bg-lime-200 text-lime-900',
  violet: 'bg-violet-200 text-violet-900',
  orange: 'bg-orange-200 text-orange-900',
  teal: 'bg-teal-200 text-teal-900',
  pink: 'bg-pink-200 text-pink-900',
}

/** First color nobody uses yet; starts repeating when all are taken. */
export function nextColor(used: string[]): string {
  const names = Object.keys(COLORS)
  return names.find((name) => !used.includes(name)) ?? names[used.length % names.length]!
}
