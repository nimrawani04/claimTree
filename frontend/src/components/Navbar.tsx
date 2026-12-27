import { Search } from 'lucide-react'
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

const NAV_ITEMS: { id: NavTab; label: string; requiresReport?: boolean }[] = [
  { id: 'verify', label: 'Verify' },
  { id: 'results', label: 'Results', requiresReport: true },
  { id: 'history', label: 'History' },
  { id: 'benchmark', label: 'Analytics' },
  { id: 'developer', label: 'API' },
  { id: 'about', label: 'About' },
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
    <aside className="hidden md:flex flex-col justify-between w-52 shrink-0 hairline-r px-5 py-7 sticky top-0 h-screen bg-[#F4F4F0]">
      <div className="space-y-10">
        <button
          type="button"
          onClick={() => onTabChange('verify')}
          className="flex items-center gap-2.5 text-left"
        >
          <BrandLogo size={24} />
          <span className="text-[15px] font-bold tracking-tight text-[#141514]">ClaimTrace</span>
        </button>

        <nav className="flex flex-col gap-0.5">
          {NAV_ITEMS.map((item) => {
            const active = activeTab === item.id
            const disabled = item.requiresReport && !hasReport
            return (
              <button
                key={item.id}
                type="button"
                disabled={disabled}
                onClick={() => onTabChange(item.id)}
                className={`flex items-center justify-between px-2.5 py-2 rounded-md text-[13px] transition-colors text-left ${
                  active
                    ? 'text-[#141514] font-bold bg-[#E6E6E0]'
                    : disabled
                      ? 'text-[#B5B8B2] cursor-not-allowed font-medium'
                      : 'text-[#5A5E5B] font-medium hover:text-[#141514] hover:bg-[#ECECE7]'
                }`}
              >
                <span>{item.label}</span>
                {active && <span className="w-1.5 h-1.5 rounded-full bg-[#3F584C]" />}
              </button>
            )
          })}
        </nav>
      </div>

      <div className="text-[11px] text-[#7A7E7B] leading-relaxed hairline-t pt-4">
        <div className="font-semibold text-[#141514]">Local Workspace</div>
        <div>Evidence-grounded verification</div>
      </div>
    </aside>
  )
}

export function TopHeader({ activeTab, onTabChange, hasReport, title, subtitle, searchQuery, onSearchChange }: NavbarProps) {
  return (
    <header className="hairline-b pb-5 space-y-4">
      <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-4">
        <div className="space-y-1 min-w-0">
          <div className="flex md:hidden items-center gap-2 mb-3">
            <BrandLogo size={22} />
            <span className="text-sm font-bold text-[#141514]">ClaimTrace</span>
          </div>
          <h1 className="text-2xl sm:text-[32px] font-bold text-[#141514] leading-[1.15] tracking-[-0.03em] truncate">
            {title}
          </h1>
          <p className="text-[13px] text-[#5F6460]">{subtitle}</p>
        </div>

        <div className="flex items-center gap-2 border-b border-[#C8CBC4] focus-within:border-[#141514] pb-1.5 w-full sm:w-64 shrink-0 transition-colors">
          <Search className="w-3.5 h-3.5 text-[#7A7E7B] shrink-0" />
          <input
            type="text"
            value={searchQuery}
            onChange={(e) => {
              onSearchChange(e.target.value)
              if (hasReport && activeTab !== 'results') onTabChange('results')
            }}
            placeholder="Filter claims or papers"
            onKeyDown={(e) => {
              if (e.key === 'Enter' && hasReport) onTabChange('results')
            }}
            className="bg-transparent text-xs text-[#141514] placeholder:text-[#8E928E] outline-none flex-1 min-w-0"
          />
        </div>
      </div>

      {/* Mobile nav strip */}
      <div className="flex md:hidden items-center gap-4 overflow-x-auto text-xs">
        {NAV_ITEMS.map((item) => {
          const active = activeTab === item.id
          const disabled = item.requiresReport && !hasReport
          return (
            <button
              key={item.id}
              type="button"
              disabled={disabled}
              onClick={() => onTabChange(item.id)}
              className={`pb-1 whitespace-nowrap border-b-2 transition-colors ${
                active
                  ? 'border-[#141514] text-[#141514] font-bold'
                  : disabled
                    ? 'border-transparent text-[#B5B8B2]'
                    : 'border-transparent text-[#5A5E5B] font-medium'
              }`}
            >
              {item.label}
            </button>
          )
        })}
      </div>
    </header>
  )
}
