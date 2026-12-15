const EXAMPLES = [
  'كم عدد ايام الإجازة السنوية؟',
  'ما ساعات العمل الرسمية؟',
  'يُسمح بالعمل عن بُعد كم يوم في الأسبوع؟',
]

type ExampleQuestionsProps = {
  disabled: boolean
  onPick: (text: string) => void
}

export function ExampleQuestions({ disabled, onPick }: ExampleQuestionsProps) {
  return (
    <div className="space-y-2">
      <p className="text-xs font-medium text-zinc-500">أمثلة سريعة</p>
      <div className="flex flex-wrap gap-2">
        {EXAMPLES.map((example) => (
          <button
            key={example}
            type="button"
            disabled={disabled}
            onClick={() => onPick(example)}
            className="rounded-full border border-emerald-200/80 bg-emerald-50/80 px-3 py-1.5 text-xs text-emerald-900 transition hover:border-emerald-300 hover:bg-emerald-100 disabled:opacity-50"
          >
            {example}
          </button>
        ))}
      </div>
    </div>
  )
}