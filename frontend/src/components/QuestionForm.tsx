type QuestionFormProps = {
  value: string
  loading: boolean
  onChange: (value: string) => void
  onSubmit: () => void
}

export function QuestionForm({
  value,
  loading,
  onChange,
  onSubmit,
}: QuestionFormProps) {
  return (
    <form
      className="space-y-4"
      onSubmit={(event) => {
        event.preventDefault()
        onSubmit()
      }}
    >
      <div className="space-y-2">
        <label htmlFor="question" className="block text-sm font-semibold text-zinc-800">
          سؤالك
        </label>
        <textarea
          id="question"
          name="question"
          rows={4}
          required
          value={value}
          onChange={(event) => onChange(event.target.value)}
          placeholder="مثال: كم يوم إجازة سنوية؟"
          className="w-full resize-y rounded-xl border border-zinc-200 bg-white px-4 py-3 text-base leading-relaxed shadow-sm outline-none transition focus:border-emerald-500 focus:ring-2 focus:ring-emerald-500/25"
        />
      </div>
      <button
        type="submit"
        disabled={loading || value.trim().length === 0}
        className="w-full rounded-xl bg-gradient-to-l from-emerald-700 to-teal-700 px-4 py-2.5 text-sm font-semibold text-white shadow-md transition hover:from-emerald-800 hover:to-teal-800 disabled:cursor-not-allowed disabled:from-zinc-400 disabled:to-zinc-400 disabled:shadow-none sm:w-auto sm:min-w-[8rem]"
      >
        {loading ? 'جاري البحث…' : 'ارسل'}
      </button>
    </form>
  )
}