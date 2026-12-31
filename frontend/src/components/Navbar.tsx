import {
  Activity,
  ArrowUpRight,
  BookOpen,
  ChartNoAxesCombined,
  Code2,
  FileCheck2,
  History,
  Info,
  ScanSearch,
  Search,
  Settings2,
} from 'lucide-react'
import { BrandLogo } from './BrandLogo'

export type NavTab = 'verify' | 'results' | 'history' | 'benchmark' | 'developer' | 'about'

interface NavbarProps {
  activeTab: NavTab
  onTabChange: (tab: NavTab) => void
  hasReport: boolean
  title: string
  subtitle: string
  searchQuery: string
  onSearchChange: (value: string) => void
}

const NAV_ITEMS: {
  id: NavTab
  label: string
  description: string
  icon: typeof ScanSearch
  requiresReport?: boolean
}[] = [
  { id: 'verify', label: 'Verify', description: 'Start a new evidence review', icon: ScanSearch },
  { id: 'results', label: 'Results', description: 'Open the latest verification', icon: FileCheck2, requiresReport: true },
  { id: 'history', label: 'History', description: 'Browse saved reports', icon: History },
  { id: 'benchmark', label: 'Evaluation', description: 'Inspect workspace analytics', icon: ChartNoAxesCombined },
  { id: 'developer', label: 'API & tools', description: 'Developer documentation', icon: Code2 },
  { id: 'about', label: 'About', description: 'Learn about ClaimTrace', icon: BookOpen },
]

export function Sidebar({
  activeTab,
  onTabChange,
  hasReport,
}: {
  activeTab: NavTab
  onTabChange: (tab: NavTab) => void
  hasReport: boolean
}) {
  return (
    <aside className="ct-sidebar sticky top-0 hidden h-screen w-[76px] shrink-0 flex-col justify-between border-r border-[var(--ct-line)] bg-[var(--ct-sidebar)] px-3 py-5 md:flex xl:w-[232px] xl:px-4">
      <div>
        <button
          type="button"
          onClick={() => onTabChange('verify')}
          className="group flex w-full items-center justify-center gap-3 rounded-xl px-2 py-2.5 text-left transition-colors hover:bg-[var(--ct-hover)] xl:justify-start"
          aria-label="ClaimTrace home"
        >
          <BrandLogo size={31} />
          <span className="hidden min-w-0 xl:block">
            <span className="block text-[15px] font-bold tracking-[-0.04em] text-[var(--ct-ink)]">ClaimTrace</span>
            <span className="mt-0.5 block text-[10px] font-medium tracking-[0.12em] text-[var(--ct-muted)]">RESEARCH WORKSPACE</span>
          </span>
        </button>

        <div className="mb-3 mt-10 hidden px-3 text-[10px] font-semibold uppercase tracking-[0.16em] text-[var(--ct-muted)] xl:block">
          Workspace
        </div>
        <nav aria-label="Primary navigation" className="mt-8 flex flex-col gap-1 xl:mt-0">
          {NAV_ITEMS.map((item) => {
            const active = activeTab === item.id
            const disabled = item.requiresReport && !hasReport
            const Icon = item.icon
            return (
              <button
                key={item.id}
                type="button"
                disabled={disabled}
                title={item.label}
                aria-current={active ? 'page' : undefined}
                aria-label={item.label}
                onClick={() => onTabChange(item.id)}
                className={`group relative flex min-h-11 w-full items-center justify-center gap-3 rounded-xl px-2.5 text-left text-[13px] transition-all xl:justify-start xl:px-3 ${
                  active
                    ? 'bg-[var(--ct-active)] font-semibold text-[var(--ct-ink)]'
                    : disabled
                      ? 'cursor-not-allowed text-[var(--ct-disabled)]'
                      : 'font-medium text-[var(--ct-muted-strong)] hover:bg-[var(--ct-hover)] hover:text-[var(--ct-ink)]'
                }`}
              >
                {active && <span className="absolute bottom-2 left-0 top-2 hidden w-[3px] rounded-r-full bg-[var(--ct-accent)] xl:block" />}
                <Icon className={`h-[17px] w-[17px] shrink-0 ${active ? 'text-[var(--ct-accent)]' : ''}`} strokeWidth={1.8} />
                <span className="hidden flex-1 xl:block">{item.label}</span>
                {active && <span className="hidden h-1.5 w-1.5 rounded-full bg-[var(--ct-accent)] xl:block" />}
              </button>
            )
          })}
        </nav>
      </div>

      <div className="space-y-3">
        <div className="hidden rounded-xl border border-[var(--ct-line)] bg-[var(--ct-panel)] p-3 xl:block">
          <div className="flex items-center gap-2 text-[11px] font-semibold text-[var(--ct-ink)]">
            <Activity className="h-3.5 w-3.5 text-[var(--ct-accent)]" />
            Local workspace
          </div>
          <p className="mt-1.5 text-[10px] leading-relaxed text-[var(--ct-muted)]">
            Reports are stored in this workspace.
          </p>
        </div>
        <div className="flex items-center justify-center gap-2 border-t border-[var(--ct-line)] pt-4 text-[10px] text-[var(--ct-muted)] xl:justify-start xl:px-2">
          <Settings2 className="h-3.5 w-3.5" />
          <span className="hidden xl:block">ClaimTrace · 0.1</span>
        </div>
      </div>
    </aside>
  )
}

export function TopHeader({
  activeTab,
  onTabChange,
  hasReport,
  title,
  subtitle,
  searchQuery,
  onSearchChange,
}: NavbarProps) {
  return (
    <header className="sticky top-0 z-20 -mx-5 border-b border-[var(--ct-line)] bg-[var(--ct-bg)]/95 px-5 pb-4 pt-4 backdrop-blur-xl sm:-mx-8 sm:px-8 xl:-mx-12 xl:px-12">
      <div className="flex flex-col gap-4 lg:flex-row lg:items-center lg:justify-between">
        <div className="min-w-0">
          <div className="mb-1.5 flex items-center gap-2 text-[10px] font-semibold uppercase tracking-[0.16em] text-[var(--ct-muted)]">
            <span>ClaimTrace</span>
            <span className="text-[var(--ct-line-strong)]">/</span>
            <span className="text-[var(--ct-accent)]">{activeTab === 'benchmark' ? 'Evaluation' : activeTab}</span>
          </div>
          <h1 className="truncate text-[21px] font-semibold tracking-[-0.045em] text-[var(--ct-ink)] sm:text-[25px]">
            {title}
          </h1>
          <p className="mt-1 max-w-2xl text-[12px] leading-relaxed text-[var(--ct-muted-strong)]">{subtitle}</p>
        </div>

        <div className="flex w-full items-center gap-3 lg:w-auto">
          <div className="flex min-w-0 flex-1 items-center gap-2.5 rounded-xl border border-[var(--ct-line)] bg-[var(--ct-panel)] px-3 py-2.5 transition-colors focus-within:border-[var(--ct-accent)] lg:w-[260px] lg:flex-none">
            <Search className="h-4 w-4 shrink-0 text-[var(--ct-muted)]" />
            <input
              type="search"
              aria-label="Filter claims or papers"
              value={searchQuery}
              onChange={(e) => {
                onSearchChange(e.target.value)
                if (hasReport && activeTab !== 'results') onTabChange('results')
              }}
              placeholder="Find a claim or paper"
              onKeyDown={(e) => {
                if (e.key === 'Enter' && hasReport) onTabChange('results')
              }}
              className="w-full min-w-0 bg-transparent text-xs text-[var(--ct-ink)] outline-none placeholder:text-[var(--ct-muted)]"
            />
            <kbd className="hidden rounded-md border border-[var(--ct-line)] px-1.5 py-0.5 font-mono text-[9px] text-[var(--ct-muted)] sm:block">⌘ K</kbd>
          </div>
          <a
            href="https://github.com/nimrawani04/claimTree"
            target="_blank"
            rel="noreferrer"
            className="hidden shrink-0 items-center gap-1.5 text-[11px] font-semibold text-[var(--ct-muted-strong)] transition-colors hover:text-[var(--ct-ink)] lg:inline-flex"
          >
            Repository <ArrowUpRight className="h-3.5 w-3.5" />
          </a>
        </div>
      </div>

      <nav aria-label="Mobile navigation" className="mt-4 flex gap-1 overflow-x-auto pb-0.5 md:hidden">
        {NAV_ITEMS.map((item) => {
          const active = activeTab === item.id
          const disabled = item.requiresReport && !hasReport
          const Icon = item.icon
          return (
            <button
              key={item.id}
              type="button"
              disabled={disabled}
              onClick={() => onTabChange(item.id)}
              aria-current={active ? 'page' : undefined}
              className={`inline-flex shrink-0 items-center gap-1.5 rounded-lg px-3 py-2 text-[11px] font-semibold transition-colors ${
                active
                  ? 'bg-[var(--ct-active)] text-[var(--ct-ink)]'
                  : disabled
                    ? 'text-[var(--ct-disabled)]'
                    : 'text-[var(--ct-muted-strong)] hover:bg-[var(--ct-hover)]'
              }`}
            >
              <Icon className="h-3.5 w-3.5" />
              {item.label}
            </button>
          )
        })}
      </nav>
    </header>
  )
}
