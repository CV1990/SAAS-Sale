import { useState } from 'react'
import { NavLink, useLocation } from 'react-router-dom'
import { useUIStore } from '@/store/ui'
import { clsx } from 'clsx'
import {
  LayoutDashboard,
  Users,
  Building2,
  Package,
  ShoppingCart,
  Tag,
  Database,
  Settings,
  ChevronDown,
  ChevronRight,
  UserSquare,
  TrendingUp,
  GitBranch,
  DollarSign,
  UserCog,
  ClipboardList,
  Boxes,
  MapPin,
  ArrowLeftRight,
  Receipt,
  BarChart3,
  Zap,
} from 'lucide-react'

interface NavItem {
  label: string
  icon: React.ReactNode
  href?: string
  children?: NavItem[]
  badge?: string
  badgeColor?: string
}

const navItems: NavItem[] = [
  {
    label: 'Dashboard',
    icon: <LayoutDashboard size={18} />,
    href: '/',
  },
  {
    label: 'CRM',
    icon: <Users size={18} />,
    children: [
      { label: 'Contacts', icon: <UserSquare size={16} />, href: '/crm/contacts' },
      { label: 'Leads', icon: <TrendingUp size={16} />, href: '/crm/leads' },
      { label: 'Pipeline', icon: <GitBranch size={16} />, href: '/crm/pipeline' },
    ],
  },
  {
    label: 'ERP',
    icon: <Building2 size={18} />,
    children: [
      { label: 'Accounts', icon: <DollarSign size={16} />, href: '/erp/accounting/accounts' },
      { label: 'Invoices', icon: <Receipt size={16} />, href: '/erp/accounting/invoices' },
      { label: 'Employees', icon: <UserCog size={16} />, href: '/erp/hr/employees' },
      { label: 'Purchase Orders', icon: <ClipboardList size={16} />, href: '/erp/purchase/orders' },
    ],
  },
  {
    label: 'Inventory',
    icon: <Package size={18} />,
    children: [
      { label: 'Products', icon: <Boxes size={16} />, href: '/inventory/products' },
      { label: 'Warehouses', icon: <MapPin size={16} />, href: '/inventory/warehouses' },
      { label: 'Stock Moves', icon: <ArrowLeftRight size={16} />, href: '/inventory/stock-moves' },
    ],
  },
  {
    label: 'Sales',
    icon: <ShoppingCart size={18} />,
    children: [
      { label: 'Orders', icon: <ClipboardList size={16} />, href: '/sales/orders' },
      { label: 'Customers', icon: <Users size={16} />, href: '/sales/customers' },
      { label: 'Price Lists', icon: <BarChart3 size={16} />, href: '/sales/price-lists' },
    ],
  },
  {
    label: 'Promotions',
    icon: <Tag size={18} />,
    href: '/promotions',
    badge: 'New',
    badgeColor: 'bg-emerald-500',
  },
  {
    label: 'SAP Integration',
    icon: <Database size={18} />,
    href: '/sap',
  },
  {
    label: 'Settings',
    icon: <Settings size={18} />,
    href: '/settings',
  },
]

function NavItemComponent({ item, collapsed }: { item: NavItem; collapsed: boolean }) {
  const location = useLocation()
  const [expanded, setExpanded] = useState(() => {
    if (item.children) {
      return item.children.some((c) => c.href && location.pathname.startsWith(c.href))
    }
    return false
  })

  const isActive = item.href
    ? item.href === '/'
      ? location.pathname === '/'
      : location.pathname.startsWith(item.href)
    : false

  if (item.children) {
    return (
      <div>
        <button
          onClick={() => setExpanded(!expanded)}
          className={clsx(
            'sidebar-item w-full justify-between',
            expanded ? 'text-brand-700 bg-brand-50' : 'sidebar-item-inactive'
          )}
        >
          <div className="flex items-center gap-3">
            <span className="shrink-0">{item.icon}</span>
            {!collapsed && <span>{item.label}</span>}
          </div>
          {!collapsed && (
            <span className="ml-auto">
              {expanded ? <ChevronDown size={14} /> : <ChevronRight size={14} />}
            </span>
          )}
        </button>
        {expanded && !collapsed && (
          <div className="ml-4 mt-1 space-y-0.5 border-l border-slate-200 pl-3">
            {item.children.map((child) => (
              <NavLink
                key={child.href}
                to={child.href!}
                className={({ isActive }) =>
                  clsx(
                    'sidebar-item text-xs',
                    isActive ? 'sidebar-item-active' : 'sidebar-item-inactive'
                  )
                }
              >
                <span className="shrink-0">{child.icon}</span>
                <span>{child.label}</span>
              </NavLink>
            ))}
          </div>
        )}
      </div>
    )
  }

  return (
    <NavLink
      to={item.href!}
      end={item.href === '/'}
      className={clsx(
        'sidebar-item',
        isActive ? 'sidebar-item-active' : 'sidebar-item-inactive',
        item.label === 'Promotions' && !isActive && 'text-emerald-700 hover:bg-emerald-50'
      )}
      title={collapsed ? item.label : undefined}
    >
      <span className="shrink-0">{item.icon}</span>
      {!collapsed && (
        <>
          <span className="flex-1">{item.label}</span>
          {item.badge && (
            <span
              className={clsx(
                'text-white text-xs px-1.5 py-0.5 rounded-full font-medium',
                item.badgeColor || 'bg-brand-500'
              )}
            >
              {item.badge}
            </span>
          )}
        </>
      )}
    </NavLink>
  )
}

export function Sidebar() {
  const sidebarCollapsed = useUIStore((s) => s.sidebarCollapsed)

  return (
    <aside
      className={clsx(
        'fixed left-0 top-0 h-full bg-white border-r border-slate-200 flex flex-col z-30 transition-all duration-300',
        sidebarCollapsed ? 'w-16' : 'w-64'
      )}
    >
      {/* Logo */}
      <div className={clsx('flex items-center h-16 px-4 border-b border-slate-200', sidebarCollapsed && 'justify-center')}>
        <div className="flex items-center gap-2">
          <div className="w-8 h-8 bg-brand-600 rounded-lg flex items-center justify-center shrink-0">
            <Zap size={16} className="text-white" />
          </div>
          {!sidebarCollapsed && (
            <div>
              <div className="font-bold text-slate-900 text-sm leading-tight">SaaS ERP</div>
              <div className="text-xs text-slate-500">Enterprise Suite</div>
            </div>
          )}
        </div>
      </div>

      {/* Nav */}
      <nav className="flex-1 overflow-y-auto py-4 px-2 space-y-1 scrollbar-hide">
        {navItems.map((item) => (
          <NavItemComponent key={item.label} item={item} collapsed={sidebarCollapsed} />
        ))}
      </nav>

      {/* Footer */}
      {!sidebarCollapsed && (
        <div className="p-4 border-t border-slate-200">
          <div className="text-xs text-slate-400 text-center">v1.0.0 &bull; SaaS ERP</div>
        </div>
      )}
    </aside>
  )
}
