import Link from 'next/link';

const navItems = [
  { name: 'Dashboard', href: '/dashboard', icon: '◆' },
  { name: 'Briefings', href: '/dashboard/briefings', icon: '◈' },
  { name: 'Decisions', href: '/dashboard/decisions', icon: '◇' },
  { name: 'Content', href: '/dashboard/content', icon: '▣' },
  { name: 'Agents', href: '/dashboard/agents', icon: '⬡' },
  { name: 'Brain', href: '/dashboard/brain', icon: '◉' },
  { name: 'Settings', href: '/dashboard/settings', icon: '⚙' },
];

export function Sidebar() {
  return (
    <aside className="flex h-screen w-64 flex-col border-r border-[var(--border)] bg-[var(--card)]">
      <div className="flex h-14 items-center border-b border-[var(--border)] px-6">
        <span className="text-xl font-bold">
          <span className="text-[var(--primary)]">V</span>elora
        </span>
      </div>

      <nav className="flex-1 space-y-1 p-3">
        {navItems.map((item) => (
          <Link
            key={item.name}
            href={item.href}
            className="flex items-center gap-3 rounded-md px-3 py-2 text-sm text-[var(--muted-foreground)] transition-colors hover:bg-[var(--muted)] hover:text-[var(--foreground)]"
          >
            <span className="text-base">{item.icon}</span>
            {item.name}
          </Link>
        ))}
      </nav>

      <div className="border-t border-[var(--border)] p-4">
        <div className="flex items-center gap-3">
          <div className="h-8 w-8 rounded-full bg-[var(--primary)]" />
          <div>
            <p className="text-sm font-medium">My Company</p>
            <p className="text-xs text-[var(--muted-foreground)]">Starter Plan</p>
          </div>
        </div>
      </div>
    </aside>
  );
}
