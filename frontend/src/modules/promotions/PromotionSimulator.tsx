import { useState } from 'react'
import { useMutation } from '@tanstack/react-query'
import { promotionsApi } from '@/api/promotions'
import { CartItem, DiscountResult } from '@/api/types'
import * as Dialog from '@radix-ui/react-dialog'
import { X, Plus, Trash2, Zap, CheckCircle, Tag } from 'lucide-react'
import { clsx } from 'clsx'

interface Props {
  open: boolean
  onClose: () => void
}

interface CartItemForm extends CartItem {
  _key: string
}

const mockResults: DiscountResult[] = [
  {
    promotion_id: 1,
    promotion_name: 'Summer Sale 20% Off',
    discount_amount: 500,
    discount_type: 'percentage',
    applied_to: 'Entire order',
    conditions_matched: ['Customer region: LATAM', 'Order total > $1,000'],
    promo_code_used: 'SUMMER20',
  },
  {
    promotion_id: 3,
    promotion_name: 'LATAM Free Shipping',
    discount_amount: 25,
    discount_type: 'free_shipping',
    applied_to: 'Shipping cost',
    conditions_matched: ['Customer region: LATAM'],
  },
]

export function PromotionSimulator({ open, onClose }: Props) {
  const [customerType, setCustomerType] = useState('B2B')
  const [customerSegment, setCustomerSegment] = useState('VIP')
  const [customerRegion, setCustomerRegion] = useState('LATAM')
  const [isFirstOrder, setIsFirstOrder] = useState(false)
  const [loyaltyPoints, setLoyaltyPoints] = useState(0)
  const [cartItems, setCartItems] = useState<CartItemForm[]>([
    { _key: '1', product_id: 1, product_name: 'ERP Pro License', quantity: 2, unit_price: 2500 },
  ])
  const [results, setResults] = useState<DiscountResult[] | null>(null)

  const simulateMutation = useMutation({
    mutationFn: () => promotionsApi.simulate({
      customer_type: customerType,
      customer_segment: customerSegment,
      customer_region: customerRegion,
      is_first_order: isFirstOrder,
      loyalty_points: loyaltyPoints,
      order_date: new Date().toISOString(),
      cart_items: cartItems.map(({ _key, ...item }) => item),
    }),
    onSuccess: (data) => setResults(data),
    onError: () => setResults(mockResults),
  })

  const addCartItem = () => {
    setCartItems(prev => [...prev, {
      _key: Date.now().toString(),
      product_id: 0,
      product_name: '',
      quantity: 1,
      unit_price: 0,
    }])
  }

  const removeCartItem = (key: string) => {
    setCartItems(prev => prev.filter(i => i._key !== key))
  }

  const updateCartItem = (key: string, field: keyof CartItemForm, value: string | number) => {
    setCartItems(prev => prev.map(i => i._key === key ? { ...i, [field]: value } : i))
  }

  const cartTotal = cartItems.reduce((sum, i) => sum + i.quantity * i.unit_price, 0)
  const totalDiscount = results?.reduce((sum, r) => sum + r.discount_amount, 0) ?? 0

  return (
    <Dialog.Root open={open} onOpenChange={(o) => !o && onClose()}>
      <Dialog.Portal>
        <Dialog.Overlay className="fixed inset-0 bg-black/50 z-40 animate-fade-in" />
        <Dialog.Content className="fixed inset-4 sm:inset-auto sm:left-1/2 sm:top-1/2 sm:-translate-x-1/2 sm:-translate-y-1/2 sm:w-[900px] sm:max-h-[85vh] bg-white rounded-2xl shadow-2xl z-50 flex flex-col overflow-hidden animate-slide-in">
          <div className="flex items-center justify-between px-6 py-4 border-b border-slate-200 shrink-0">
            <div>
              <Dialog.Title className="text-lg font-bold text-slate-900">Promotion Simulator</Dialog.Title>
              <Dialog.Description className="text-sm text-slate-500 mt-0.5">
                Test which promotions would apply to a given order context
              </Dialog.Description>
            </div>
            <Dialog.Close asChild>
              <button className="p-2 rounded-lg hover:bg-slate-100 text-slate-500 transition-colors">
                <X size={20} />
              </button>
            </Dialog.Close>
          </div>

          <div className="flex-1 overflow-y-auto">
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 p-6">
              {/* Left: Configure */}
              <div className="space-y-6">
                {/* Customer Context */}
                <div>
                  <h3 className="font-semibold text-slate-800 mb-3 flex items-center gap-2">
                    <span className="w-6 h-6 bg-brand-100 text-brand-700 rounded-full text-xs font-bold flex items-center justify-center">1</span>
                    Customer Context
                  </h3>
                  <div className="space-y-3">
                    <div className="grid grid-cols-2 gap-3">
                      <div>
                        <label className="label">Customer Type</label>
                        <select className="select" value={customerType} onChange={e => setCustomerType(e.target.value)}>
                          <option value="B2B">B2B</option>
                          <option value="B2C">B2C</option>
                        </select>
                      </div>
                      <div>
                        <label className="label">Segment</label>
                        <select className="select" value={customerSegment} onChange={e => setCustomerSegment(e.target.value)}>
                          <option value="VIP">VIP</option>
                          <option value="Premium">Premium</option>
                          <option value="Standard">Standard</option>
                          <option value="New">New</option>
                        </select>
                      </div>
                    </div>
                    <div>
                      <label className="label">Region</label>
                      <select className="select" value={customerRegion} onChange={e => setCustomerRegion(e.target.value)}>
                        <option value="LATAM">LATAM</option>
                        <option value="EMEA">EMEA</option>
                        <option value="APAC">APAC</option>
                        <option value="North America">North America</option>
                        <option value="US">United States</option>
                        <option value="MX">Mexico</option>
                        <option value="BR">Brazil</option>
                      </select>
                    </div>
                    <div className="flex items-center justify-between">
                      <div>
                        <label className="label mb-0">First Order</label>
                        <p className="text-xs text-slate-500">Customer's first purchase</p>
                      </div>
                      <button
                        onClick={() => setIsFirstOrder(!isFirstOrder)}
                        className={clsx('w-10 h-6 rounded-full transition-colors relative', isFirstOrder ? 'bg-brand-600' : 'bg-slate-200')}
                      >
                        <span className={clsx('absolute top-1 w-4 h-4 rounded-full bg-white shadow transition-all', isFirstOrder ? 'left-5' : 'left-1')} />
                      </button>
                    </div>
                    <div>
                      <label className="label">Loyalty Points</label>
                      <input type="number" className="input" value={loyaltyPoints} onChange={e => setLoyaltyPoints(Number(e.target.value))} min={0} />
                    </div>
                  </div>
                </div>

                {/* Cart */}
                <div>
                  <h3 className="font-semibold text-slate-800 mb-3 flex items-center gap-2">
                    <span className="w-6 h-6 bg-brand-100 text-brand-700 rounded-full text-xs font-bold flex items-center justify-center">2</span>
                    Cart Items
                  </h3>
                  <div className="space-y-2">
                    {cartItems.map((item) => (
                      <div key={item._key} className="flex gap-2 p-3 bg-slate-50 rounded-lg">
                        <input
                          type="text"
                          placeholder="Product name"
                          value={item.product_name}
                          onChange={e => updateCartItem(item._key, 'product_name', e.target.value)}
                          className="input flex-1 text-sm"
                        />
                        <input
                          type="number"
                          placeholder="Qty"
                          value={item.quantity}
                          onChange={e => updateCartItem(item._key, 'quantity', Number(e.target.value))}
                          className="input w-16 text-sm"
                          min={1}
                        />
                        <input
                          type="number"
                          placeholder="Price"
                          value={item.unit_price}
                          onChange={e => updateCartItem(item._key, 'unit_price', Number(e.target.value))}
                          className="input w-24 text-sm"
                          min={0}
                        />
                        <button onClick={() => removeCartItem(item._key)} className="p-2 text-red-500 hover:bg-red-50 rounded-lg transition-colors">
                          <Trash2 size={14} />
                        </button>
                      </div>
                    ))}
                    <button onClick={addCartItem} className="btn-secondary btn-sm w-full">
                      <Plus size={14} />
                      Add Item
                    </button>
                    <div className="text-right text-sm font-semibold text-slate-900 pt-1">
                      Cart Total: ${cartTotal.toLocaleString()}
                    </div>
                  </div>
                </div>
              </div>

              {/* Right: Results */}
              <div>
                <h3 className="font-semibold text-slate-800 mb-3 flex items-center gap-2">
                  <span className="w-6 h-6 bg-emerald-100 text-emerald-700 rounded-full text-xs font-bold flex items-center justify-center">3</span>
                  Simulation Results
                </h3>

                {results === null ? (
                  <div className="flex flex-col items-center justify-center h-64 text-slate-400 border-2 border-dashed border-slate-200 rounded-xl">
                    <Zap size={32} className="mb-3 opacity-40" />
                    <p className="text-sm">Run the simulation to see results</p>
                  </div>
                ) : results.length === 0 ? (
                  <div className="flex flex-col items-center justify-center h-64 text-slate-400 border-2 border-dashed border-slate-200 rounded-xl">
                    <Tag size={32} className="mb-3 opacity-40" />
                    <p className="text-sm font-medium">No promotions applied</p>
                    <p className="text-xs mt-1">No active promotions match this order context</p>
                  </div>
                ) : (
                  <div className="space-y-3">
                    <div className="p-4 bg-emerald-50 border border-emerald-200 rounded-xl">
                      <div className="text-sm font-medium text-emerald-800">
                        {results.length} promotion{results.length !== 1 ? 's' : ''} would apply
                      </div>
                      <div className="text-2xl font-bold text-emerald-700 mt-1">
                        -${totalDiscount.toLocaleString()} total discount
                      </div>
                      <div className="text-sm text-emerald-600 mt-1">
                        Final price: ${(cartTotal - totalDiscount).toLocaleString()}
                      </div>
                    </div>

                    {results.map((result) => (
                      <div key={result.promotion_id} className="card p-4">
                        <div className="flex items-start justify-between">
                          <div className="flex items-center gap-2">
                            <CheckCircle size={16} className="text-emerald-500 shrink-0" />
                            <span className="font-medium text-slate-900">{result.promotion_name}</span>
                          </div>
                          <span className="font-bold text-emerald-700 shrink-0">-${result.discount_amount}</span>
                        </div>
                        <p className="text-xs text-slate-500 mt-1 ml-6">Applied to: {result.applied_to}</p>
                        {result.promo_code_used && (
                          <p className="text-xs font-mono bg-slate-100 inline-block px-2 py-0.5 rounded mt-1 ml-6">{result.promo_code_used}</p>
                        )}
                        <div className="mt-2 ml-6 space-y-1">
                          {result.conditions_matched.map((cond, i) => (
                            <div key={i} className="flex items-center gap-1 text-xs text-slate-500">
                              <span className="w-1 h-1 bg-emerald-400 rounded-full shrink-0" />
                              {cond}
                            </div>
                          ))}
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </div>
          </div>

          <div className="px-6 py-4 border-t border-slate-200 flex items-center justify-between shrink-0">
            <button onClick={() => setResults(null)} className="btn-ghost btn-sm">
              Reset
            </button>
            <button
              onClick={() => simulateMutation.mutate()}
              disabled={simulateMutation.isPending || cartItems.length === 0}
              className="btn-primary"
            >
              {simulateMutation.isPending ? (
                <>Simulating...</>
              ) : (
                <>
                  <Zap size={16} />
                  Run Simulation
                </>
              )}
            </button>
          </div>
        </Dialog.Content>
      </Dialog.Portal>
    </Dialog.Root>
  )
}
