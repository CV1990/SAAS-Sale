import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { inventoryApi } from '@/api/inventory'
import { PageHeader } from '@/shared/components/PageHeader'
import { Product, ProductCategory } from '@/api/types'
import { Search, Plus, Grid, List, Package, Tag } from 'lucide-react'
import { clsx } from 'clsx'

const mockCategories: ProductCategory[] = [
  { id: 1, name: 'Electronics', products_count: 24 },
  { id: 2, name: 'Software', products_count: 18 },
  { id: 3, name: 'Hardware', products_count: 31 },
  { id: 4, name: 'Services', products_count: 12 },
  { id: 5, name: 'Accessories', products_count: 45 },
]

const mockProducts: Product[] = [
  { id: 1, name: 'ERP Pro License', sku: 'SW-001', price: 2500, currency: 'USD', unit_of_measure: 'license', category_id: 2, category_name: 'Software', stock_quantity: 999, is_active: true, track_inventory: false, created_at: '2024-01-01' },
  { id: 2, name: 'Server Rack Unit', sku: 'HW-001', price: 8500, currency: 'USD', unit_of_measure: 'unit', category_id: 3, category_name: 'Hardware', stock_quantity: 12, is_active: true, track_inventory: true, created_at: '2024-01-01' },
  { id: 3, name: 'Laptop Pro 15"', sku: 'EL-001', price: 1299, currency: 'USD', unit_of_measure: 'unit', category_id: 1, category_name: 'Electronics', stock_quantity: 45, is_active: true, track_inventory: true, created_at: '2024-01-01' },
  { id: 4, name: 'USB-C Hub 7-Port', sku: 'AC-001', price: 49.99, currency: 'USD', unit_of_measure: 'unit', category_id: 5, category_name: 'Accessories', stock_quantity: 230, is_active: true, track_inventory: true, created_at: '2024-01-01' },
  { id: 5, name: 'Cloud Hosting (Monthly)', sku: 'SV-001', price: 299, currency: 'USD', unit_of_measure: 'month', category_id: 4, category_name: 'Services', stock_quantity: 999, is_active: true, track_inventory: false, created_at: '2024-01-01' },
  { id: 6, name: 'Wireless Mouse', sku: 'AC-002', price: 29.99, currency: 'USD', unit_of_measure: 'unit', category_id: 5, category_name: 'Accessories', stock_quantity: 178, is_active: true, track_inventory: true, created_at: '2024-01-01' },
  { id: 7, name: '4K Monitor 32"', sku: 'EL-002', price: 699, currency: 'USD', unit_of_measure: 'unit', category_id: 1, category_name: 'Electronics', stock_quantity: 23, is_active: true, track_inventory: true, created_at: '2024-01-01' },
  { id: 8, name: 'CRM Module License', sku: 'SW-002', price: 800, currency: 'USD', unit_of_measure: 'license', category_id: 2, category_name: 'Software', stock_quantity: 999, is_active: false, track_inventory: false, created_at: '2024-01-01' },
]

function StockLevel({ qty }: { qty?: number }) {
  if (qty === undefined || qty === 999) return <span className="badge bg-blue-100 text-blue-700">Digital</span>
  if (qty === 0) return <span className="badge bg-red-100 text-red-700">Out of stock</span>
  if (qty <= 10) return <span className="badge bg-amber-100 text-amber-700">Low: {qty}</span>
  return <span className="badge bg-emerald-100 text-emerald-700">In stock: {qty}</span>
}

function ProductCard({ product }: { product: Product }) {
  return (
    <div className="card p-4 hover:shadow-md transition-all cursor-pointer group">
      <div className="aspect-square bg-slate-100 rounded-lg mb-3 flex items-center justify-center group-hover:bg-brand-50 transition-colors">
        <Package size={32} className="text-slate-400 group-hover:text-brand-400 transition-colors" />
      </div>
      <div className="space-y-1">
        <div className="flex items-start justify-between gap-2">
          <span className="font-medium text-slate-900 text-sm leading-snug">{product.name}</span>
          {!product.is_active && <span className="badge bg-slate-100 text-slate-500 shrink-0">Inactive</span>}
        </div>
        <div className="flex items-center gap-1 text-xs text-slate-500">
          <Tag size={11} />
          {product.sku}
        </div>
        {product.category_name && (
          <span className="badge bg-violet-100 text-violet-700 text-xs">{product.category_name}</span>
        )}
        <div className="flex items-center justify-between pt-2">
          <span className="font-bold text-slate-900">${product.price.toLocaleString()}</span>
          <StockLevel qty={product.stock_quantity} />
        </div>
      </div>
    </div>
  )
}

function ProductRow({ product }: { product: Product }) {
  return (
    <tr className="hover:bg-slate-50 transition-colors cursor-pointer border-b border-slate-100">
      <td className="px-4 py-3">
        <div className="flex items-center gap-3">
          <div className="w-9 h-9 bg-slate-100 rounded-lg flex items-center justify-center shrink-0">
            <Package size={16} className="text-slate-400" />
          </div>
          <div>
            <div className="font-medium text-slate-900">{product.name}</div>
            <div className="text-xs text-slate-500 font-mono">{product.sku}</div>
          </div>
        </div>
      </td>
      <td className="px-4 py-3 text-slate-500 text-sm">{product.category_name || '—'}</td>
      <td className="px-4 py-3 font-semibold text-slate-900">${product.price.toLocaleString()}</td>
      <td className="px-4 py-3 text-slate-500 text-sm">{product.unit_of_measure}</td>
      <td className="px-4 py-3"><StockLevel qty={product.stock_quantity} /></td>
      <td className="px-4 py-3">
        <span className={`badge ${product.is_active ? 'bg-emerald-100 text-emerald-700' : 'bg-slate-100 text-slate-500'}`}>
          {product.is_active ? 'Active' : 'Inactive'}
        </span>
      </td>
      <td className="px-4 py-3">
        <div className="flex items-center gap-2">
          <button className="btn-ghost btn-sm px-2 py-1 text-xs">Edit</button>
        </div>
      </td>
    </tr>
  )
}

export function ProductsPage() {
  const [search, setSearch] = useState('')
  const [selectedCategory, setSelectedCategory] = useState<number | null>(null)
  const [viewMode, setViewMode] = useState<'grid' | 'list'>('grid')

  const { data: categories } = useQuery({
    queryKey: ['product-categories'],
    queryFn: () => inventoryApi.categories.list(),
    retry: false,
  })

  const { data, isLoading } = useQuery({
    queryKey: ['products', { search, selectedCategory }],
    queryFn: () => inventoryApi.products.list({
      search: search || '',
      category_id: selectedCategory ?? '',
      size: 50,
    }),
    retry: false,
  })

  const cats = categories ?? mockCategories
  const allProducts = data?.items ?? mockProducts

  const displayProducts = allProducts.filter(p => {
    const matchesSearch = !search || p.name.toLowerCase().includes(search.toLowerCase()) || p.sku.toLowerCase().includes(search.toLowerCase())
    const matchesCat = !selectedCategory || p.category_id === selectedCategory
    return matchesSearch && matchesCat
  })

  return (
    <div className="space-y-6">
      <PageHeader
        title="Products"
        subtitle="Manage your product catalog and inventory"
        actions={
          <button className="btn-primary btn-sm">
            <Plus size={16} />
            Add Product
          </button>
        }
      />

      <div className="flex gap-6">
        {/* Category Sidebar */}
        <div className="w-48 shrink-0">
          <div className="card p-3">
            <h3 className="text-xs font-semibold text-slate-500 uppercase tracking-wider mb-2 px-2">Categories</h3>
            <button
              onClick={() => setSelectedCategory(null)}
              className={clsx(
                'w-full flex items-center justify-between px-2 py-1.5 rounded-lg text-sm transition-colors',
                !selectedCategory ? 'bg-brand-50 text-brand-700 font-medium' : 'text-slate-600 hover:bg-slate-100'
              )}
            >
              <span>All Products</span>
              <span className="text-xs bg-slate-100 text-slate-600 px-1.5 py-0.5 rounded-full">{allProducts.length}</span>
            </button>
            {cats.map(cat => (
              <button
                key={cat.id}
                onClick={() => setSelectedCategory(cat.id)}
                className={clsx(
                  'w-full flex items-center justify-between px-2 py-1.5 rounded-lg text-sm transition-colors',
                  selectedCategory === cat.id ? 'bg-brand-50 text-brand-700 font-medium' : 'text-slate-600 hover:bg-slate-100'
                )}
              >
                <span>{cat.name}</span>
                <span className="text-xs bg-slate-100 text-slate-600 px-1.5 py-0.5 rounded-full">{cat.products_count}</span>
              </button>
            ))}
          </div>
        </div>

        {/* Main content */}
        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-3 mb-4">
            <div className="relative flex-1 max-w-sm">
              <Search size={16} className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400" />
              <input
                type="text"
                placeholder="Search products..."
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                className="input pl-9"
              />
            </div>
            <div className="flex bg-slate-100 rounded-lg p-1 gap-1 ml-auto">
              <button
                onClick={() => setViewMode('grid')}
                className={clsx('p-1.5 rounded-md transition-colors', viewMode === 'grid' ? 'bg-white shadow-sm text-slate-900' : 'text-slate-500 hover:text-slate-700')}
              >
                <Grid size={16} />
              </button>
              <button
                onClick={() => setViewMode('list')}
                className={clsx('p-1.5 rounded-md transition-colors', viewMode === 'list' ? 'bg-white shadow-sm text-slate-900' : 'text-slate-500 hover:text-slate-700')}
              >
                <List size={16} />
              </button>
            </div>
          </div>

          {isLoading ? (
            <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-4 gap-4">
              {Array.from({ length: 8 }).map((_, i) => (
                <div key={i} className="card p-4 animate-pulse">
                  <div className="aspect-square bg-slate-200 rounded-lg mb-3" />
                  <div className="h-4 bg-slate-200 rounded mb-2" />
                  <div className="h-3 bg-slate-200 rounded w-2/3" />
                </div>
              ))}
            </div>
          ) : viewMode === 'grid' ? (
            <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-4 gap-4">
              {displayProducts.map(p => <ProductCard key={p.id} product={p} />)}
            </div>
          ) : (
            <div className="card overflow-hidden">
              <table className="w-full text-sm">
                <thead>
                  <tr className="border-b border-slate-200 bg-slate-50">
                    {['Product', 'Category', 'Price', 'Unit', 'Stock', 'Status', 'Actions'].map(h => (
                      <th key={h} className="px-4 py-3 text-left text-xs font-semibold text-slate-500 uppercase tracking-wider">{h}</th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {displayProducts.map(p => <ProductRow key={p.id} product={p} />)}
                </tbody>
              </table>
            </div>
          )}

          {displayProducts.length === 0 && (
            <div className="text-center py-16 text-slate-400">
              <Package size={40} className="mx-auto mb-3 opacity-40" />
              <p>No products found</p>
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
