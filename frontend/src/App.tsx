import { useState } from 'react'
import { AnswerPanel } from './components/AnswerPanel'
import { AppShell } from './components/AppShell'
import { ExampleQuestions } from './components/ExampleQuestions'
import { LoadingPanel } from './components/LoadingPanel'
import { QuestionForm } from './components/QuestionForm'
import { WelcomeHint } from './components/WelcomeHint'
import { askQuestion } from './lib/api'
import type { AskResponse } from './types/ask'

function App() {
  const [question, setQuestion] = useState('')
  const [loading, setLoading] = useState(false)
  const [answer, setAnswer] = useState<AskResponse | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [hasSearched, setHasSearched] = useState(false)

  async function runSearch(text: string) {
    const trimmed = text.trim()
    if (!trimmed) {
      return
    }
    setQuestion(trimmed)
    setLoading(true)
    setError(null)
    setAnswer(null)
    setHasSearched(true)
    try {
      const result = await askQuestion(trimmed)
      setAnswer(result)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'حدث خطأ غير متوقع')
    } finally {
      setLoading(false)
    }
  }

  return (
    <AppShell>
      {!hasSearched && !loading && <WelcomeHint />}
      <h2 className="sr-only">نموذج السؤال</h2>
      <div className="mt-4">
        <QuestionForm
          value={question}
          loading={loading}
          onChange={setQuestion}
          onSubmit={() => runSearch(question)}
        />
      </div>
      <div className="mt-5">
        <ExampleQuestions
          disabled={loading}
          onPick={(text) => {
            void runSearch(text)
          }}
        />
      </div>
      {loading && <LoadingPanel />}
      <AnswerPanel answer={loading ? null : answer} error={error} />
    </AppShell>
  )
}

export default App