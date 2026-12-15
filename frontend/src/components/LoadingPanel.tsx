function Pulse({ className }: { className: string }) {
  return <div className={`animate-pulse rounded bg-zinc-200 ${className}`} />
}

export function LoadingPanel() {
  return (
    <section className="mt-8 space-y-4" aria-live="polite" aria-busy="true">
      <p className="text-sm font-medium text-emerald-800">جاري البحث في المستندات…</p>
      <div className="space-y-3 rounded-xl border border-zinc-100 bg-zinc-50/80 p-5">
        <Pulse className="h-4 w-3/4" />
        <Pulse className="h-4 w-full" />
        <Pulse className="h-4 w-5/6" />
        <Pulse className="h-4 w-2/3" />
      </div>
    </section>
  )
}