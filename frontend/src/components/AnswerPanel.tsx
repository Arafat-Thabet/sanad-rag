import type { AskResponse } from '../types/ask'

type AnswerPanelProps = {
  answer: AskResponse | null
  error: string | null
}

export function AnswerPanel({ answer, error }: AnswerPanelProps) {
  if (error) {
    return (
      <div
        role="alert"
        className="mt-8 flex gap-3 rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-900"
      >
        <span className="font-semibold">تنبيه</span>
        <span>{error}</span>
      </div>
    )
  }

  if (!answer) {
    return null
  }

  return (
    <section className="mt-8 space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h2 className="text-lg font-bold text-zinc-900">الرد</h2>
        <span className="inline-flex items-center rounded-full bg-emerald-100 px-3 py-1 text-xs font-medium text-emerald-900">
          {answer.source_file}
        </span>
      </div>
      <article className="rounded-xl border border-zinc-100 bg-gradient-to-b from-white to-zinc-50/80 p-5 shadow-card">
        <p className="whitespace-pre-wrap text-sm leading-7 text-zinc-800">
          {answer.text.trim()}
        </p>
      </article>
    </section>
  )
}