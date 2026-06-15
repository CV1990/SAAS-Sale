import { createBrowserRouter, Navigate } from 'react-router-dom'
import { Layout } from '@/shared/components/Layout'
import { useAuthStore } from '@/store/auth'
import { LoginPage } from '@/modules/auth/LoginPage'
import { DashboardPage } from '@/modules/dashboard/DashboardPage'
import { ContactsPage } from '@/modules/crm/ContactsPage'
import { LeadsPage } from '@/modules/crm/LeadsPage'
import { PipelinePage } from '@/modules/crm/PipelinePage'
import { ProductsPage } from '@/modules/inventory/ProductsPage'
import { OrdersPage } from '@/modules/sales/OrdersPage'
import { CustomersPage } from '@/modules/sales/CustomersPage'
import { PromotionsPage } from '@/modules/promotions/PromotionsPage'
import { PromotionFormPage } from '@/modules/promotions/PromotionFormPage'
import { PromotionAnalyticsPage } from '@/modules/promotions/PromotionAnalyticsPage'
import { SAPSyncPage } from '@/modules/sap/SAPSyncPage'

function StubPage({ title }: { title: string }) {
  return (
    <div className="flex flex-col items-center justify-center h-64 text-slate-400">
      <div className="text-4xl mb-4">🚧</div>
      <h2 className="text-xl font-semibold text-slate-600">{title}</h2>
      <p className="text-sm mt-2">This module is under construction</p>
    </div>
  )
}

function ProtectedRoute({ children }: { children: React.ReactNode }) {
  const isAuthenticated = useAuthStore((s) => s.isAuthenticated())
  if (!isAuthenticated) return <Navigate to="/login" replace />
  return <>{children}</>
}

export const router = createBrowserRouter([
  {
    path: '/login',
    element: <LoginPage />,
  },
  {
    path: '/',
    element: (
      <ProtectedRoute>
        <Layout />
      </ProtectedRoute>
    ),
    children: [
      { index: true, element: <DashboardPage /> },
      { path: 'crm/contacts', element: <ContactsPage /> },
      { path: 'crm/leads', element: <LeadsPage /> },
      { path: 'crm/pipeline', element: <PipelinePage /> },
      { path: 'erp/accounting/accounts', element: <StubPage title="Chart of Accounts" /> },
      { path: 'erp/accounting/invoices', element: <StubPage title="Invoices" /> },
      { path: 'erp/hr/employees', element: <StubPage title="Employees" /> },
      { path: 'erp/purchase/orders', element: <StubPage title="Purchase Orders" /> },
      { path: 'inventory/products', element: <ProductsPage /> },
      { path: 'inventory/warehouses', element: <StubPage title="Warehouses" /> },
      { path: 'inventory/stock-moves', element: <StubPage title="Stock Moves" /> },
      { path: 'sales/orders', element: <OrdersPage /> },
      { path: 'sales/customers', element: <CustomersPage /> },
      { path: 'sales/price-lists', element: <StubPage title="Price Lists" /> },
      { path: 'promotions', element: <PromotionsPage /> },
      { path: 'promotions/create', element: <PromotionFormPage /> },
      { path: 'promotions/:id/edit', element: <PromotionFormPage /> },
      { path: 'promotions/:id/analytics', element: <PromotionAnalyticsPage /> },
      { path: 'sap', element: <SAPSyncPage /> },
      { path: 'settings', element: <StubPage title="Settings" /> },
    ],
  },
])
