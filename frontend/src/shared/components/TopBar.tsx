import { useUIStore } from '@/store/ui'
import { useAuthStore } from '@/store/auth'
import { useNavigate, useLocation } from 'react-router-dom'
import { Menu, Bell, Search, ChevronRight, LogOut, User, Settings } from 'lucide-react'
import * as DropdownMenu from '@radix-ui/react-dropdown-menu'
import * as Avatar from '@radix-ui/react-avatar'
import { clsx } from 'clsx'

function useBreadcrumbs() {
  const location = useLocation()
  const parts = location.pathname.split('/').filter(Boolean)
  const crumbs: { label: string; href: string }[] = [{ label: 'Home', href: '/' }]

  const labels: Record<string, string> = {
    crm: 'CRM',
    erp: 'ERP',
    inventory: 'Inventory',
    sales: 'Sales',
    promotions: 'Promotions',
    sap: 'SAP Integration',
    settings: 'Settings',
    contacts: 'Contacts',
    leads: 'Leads',
    pipeline: 'Pipeline',
    accounting: 'Accounting',
    accounts: 'Accounts',
    invoices: 'Invoices',
    hr: 'HR',
    employees: 'Employees',
    purchase: 'Purchase',
    orders: 'Orders',
    products: 'Products',
    warehouses: 'Warehouses',
    customers: 'Customers',
    create: 'Create',
    analytics: 'Analytics',
    edit: 'Edit',
  }

  let path = ''
  for (const part of parts) {
    path += `/${part}`
    crumbs.push({ label: labels[part] || part, href: path })
  }

  return crumbs
}

export function TopBar() {
  const toggleSidebar = useUIStore((s) => s.toggleSidebar)
  const notifications = useUIStore((s) => s.notifications)
  const { user, logout } = useAuthStore()
  const navigate = useNavigate()
  const breadcrumbs = useBreadcrumbs()
  const unreadCount = notifications.filter((n) => !n.read).length

  const handleLogout = () => {
    logout()
    navigate('/login')
  }

  const initials = user?.full_name
    ? user.full_name.split(' ').map((n) => n[0]).join('').toUpperCase().slice(0, 2)
    : 'U'

  return (
    <header className="h-16 bg-white border-b border-slate-200 flex items-center px-4 gap-4 shrink-0 z-20">
      <button
        onClick={toggleSidebar}
        className="btn-ghost p-2 rounded-lg"
        aria-label="Toggle sidebar"
      >
        <Menu size={20} />
      </button>

      {/* Breadcrumbs */}
      <nav className="flex items-center gap-1 text-sm text-slate-500 flex-1 min-w-0">
        {breadcrumbs.map((crumb, i) => (
          <span key={crumb.href} className="flex items-center gap-1 min-w-0">
            {i > 0 && <ChevronRight size={14} className="shrink-0 text-slate-400" />}
            <button
              onClick={() => navigate(crumb.href)}
              className={clsx(
                'hover:text-slate-900 transition-colors truncate',
                i === breadcrumbs.length - 1 ? 'font-medium text-slate-900' : 'hover:underline'
              )}
            >
              {crumb.label}
            </button>
          </span>
        ))}
      </nav>

      {/* Search */}
      <div className="relative hidden md:block">
        <Search size={16} className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400" />
        <input
          type="text"
          placeholder="Search..."
          className="pl-9 pr-4 py-1.5 text-sm bg-slate-100 rounded-lg border border-transparent focus:border-brand-300 focus:bg-white focus:outline-none w-56 transition-all"
        />
      </div>

      {/* Notifications */}
      <button className="relative p-2 btn-ghost rounded-lg">
        <Bell size={20} />
        {unreadCount > 0 && (
          <span className="absolute top-1 right-1 bg-red-500 text-white text-xs rounded-full w-4 h-4 flex items-center justify-center font-medium leading-none">
            {unreadCount > 9 ? '9+' : unreadCount}
          </span>
        )}
      </button>

      {/* User menu */}
      <DropdownMenu.Root>
        <DropdownMenu.Trigger asChild>
          <button className="flex items-center gap-2 pl-2 rounded-lg hover:bg-slate-100 transition-colors py-1 pr-2">
            <Avatar.Root className="w-8 h-8 rounded-full bg-brand-100 flex items-center justify-center">
              <Avatar.Fallback className="text-brand-700 text-sm font-semibold">
                {initials}
              </Avatar.Fallback>
            </Avatar.Root>
            <div className="hidden md:block text-left">
              <div className="text-sm font-medium text-slate-900 leading-tight">{user?.full_name || 'User'}</div>
              <div className="text-xs text-slate-500">{user?.role || 'Admin'}</div>
            </div>
          </button>
        </DropdownMenu.Trigger>
        <DropdownMenu.Portal>
          <DropdownMenu.Content
            className="bg-white rounded-xl shadow-lg border border-slate-200 p-1 min-w-[180px] z-50 animate-fade-in"
            align="end"
            sideOffset={8}
          >
            <DropdownMenu.Item
              className="flex items-center gap-2 px-3 py-2 text-sm text-slate-700 rounded-lg hover:bg-slate-100 cursor-pointer outline-none"
              onSelect={() => navigate('/settings')}
            >
              <User size={15} />
              Profile
            </DropdownMenu.Item>
            <DropdownMenu.Item
              className="flex items-center gap-2 px-3 py-2 text-sm text-slate-700 rounded-lg hover:bg-slate-100 cursor-pointer outline-none"
              onSelect={() => navigate('/settings')}
            >
              <Settings size={15} />
              Settings
            </DropdownMenu.Item>
            <DropdownMenu.Separator className="my-1 border-t border-slate-200" />
            <DropdownMenu.Item
              className="flex items-center gap-2 px-3 py-2 text-sm text-red-600 rounded-lg hover:bg-red-50 cursor-pointer outline-none"
              onSelect={handleLogout}
            >
              <LogOut size={15} />
              Sign out
            </DropdownMenu.Item>
          </DropdownMenu.Content>
        </DropdownMenu.Portal>
      </DropdownMenu.Root>
    </header>
  )
}
