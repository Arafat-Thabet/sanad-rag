import type { ReactNode } from 'react'

type AppShellProps = {
  children: ReactNode
}

export function AppShell({ children }: AppShellProps) {
  return (
    <div className="min-h-screen font-sans">
      <div className="pointer-events-none fixed inset-0 overflow-hidden">
        <div className="absolute -left-24 top-0 h-72 w-72 rounded-full bg-emerald-200/40 blur-3xl" />
        <div className="absolute -right-16 bottom-0 h-80 w-80 rounded-full bg-teal-200/35 blur-3xl" />
      </div>

      <div className="relative mx-auto max-w-2xl px-4 pb-12 pt-6 sm:px-6">
        <header className="mb-8 rounded-2xl border border-white/60 bg-white/80 p-6 shadow-card backdrop-blur-sm">
          <div className="flex items-start gap-4">
            <div
              className="flex h-12 w-12 shrink-0 items-center justify-center rounded-xl bg-gradient-to-br from-emerald-600 to-teal-600 text-lg font-bold text-white shadow-md"
              aria-hidden
            >
              س
            </div>
            <div>
              <h1 className="text-2xl font-bold tracking-tight text-zinc-900">سند</h1>
              <p className="mt-1 text-sm leading-relaxed text-zinc-600">
                ابحث في سياسات الشركة بالعربية — إجابة من المستند مع اسم الملف كمصدر.
              </p>
            </div>
          </div>
        </header>

        <main className="rounded-2xl border border-white/70 bg-white/90 p-6 shadow-lift backdrop-blur-sm sm:p-8">
          {children}
        </main>

        <footer className="mt-6 text-center text-xs text-zinc-500">
          Haystack + pgvector · Ollama أو NVIDIA أو استرجاع فقط
        </footer>
      </div>
    </div>
  )
}