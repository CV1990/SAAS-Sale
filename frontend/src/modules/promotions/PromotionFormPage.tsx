import { useState } from 'react'
import { useNavigate, useParams } from 'react-router-dom'
import { useForm, useFieldArray, Controller } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import { useMutation, useQuery } from '@tanstack/react-query'
import { promotionsApi } from '@/api/promotions'
import { PageHeader } from '@/shared/components/PageHeader'
import {
  ArrowLeft, ArrowRight, Check, Percent, DollarSign, Gift, Package,
  Truck, BarChart2, Layers, Plus, Trash2, RefreshCw, Globe, MapPin,
  ChevronDown, Info, Save, Zap
} from 'lucide-react'
import { clsx } from 'clsx'
import { PromotionType } from '@/api/types'

// ─── Schema ────────────────────────────────────────────────────────────────
const conditionSchema = z.object({
  condition_type: z.string().min(1, 'Select type'),
  operator: z.string().min(1, 'Select operator'),
  value: z.union([z.string(), z.number(), z.array(z.string())]),
  negate: z.boolean().default(false),
  group_id: z.number().optional(),
})

const discountTierSchema = z.object({
  min_quantity: z.number().min(1),
  discount_percent: z.number().min(0).max(100),
})

const regionSchema = z.object({
  region_type: z.enum(['country', 'state', 'city', 'territory']),
  region_code: z.string().min(1),
  region_name: z.string().min(1),
})

const formSchema = z.object({
  // Step 1
  name: z.string().min(1, 'Name is required'),
  description: z.string().optional(),
  promo_code: z.string().optional(),
  promotion_type: z.enum(['percentage', 'fixed_amount', 'buy_x_get_y', 'bundle', 'free_shipping', 'tiered', 'free_product']),
  priority: z.number().min(1).max(100).default(50),
  is_combinable: z.boolean().default(false),
  valid_from: z.string().optional(),
  valid_to: z.string().optional(),
  max_uses_total: z.number().optional(),
  max_uses_per_customer: z.number().optional(),

  // Step 2 - conditions
  conditions: z.array(conditionSchema).default([]),

  // Step 3 - discount
  discount_value: z.number().optional(),
  max_discount_cap: z.number().optional(),
  buy_quantity: z.number().optional(),
  get_quantity: z.number().optional(),
  get_discount_percent: z.number().optional(),
  applies_to: z.enum(['entire_order', 'specific_products', 'specific_categories', 'cheapest_item', 'most_expensive_item']).default('entire_order'),
  tiers: z.array(discountTierSchema).default([]),

  // Step 4 - regions
  regions: z.array(regionSchema).default([]),
})

type FormData = z.infer<typeof formSchema>

// ─── Config ────────────────────────────────────────────────────────────────
const PROMO_TYPES: { type: PromotionType; label: string; description: string; icon: React.ReactNode; color: string }[] = [
  { type: 'percentage', label: 'Percentage Off', description: 'Give X% off the order or specific products', icon: <Percent size={22} />, color: 'brand' },
  { type: 'fixed_amount', label: 'Fixed Amount', description: 'Deduct a fixed currency amount', icon: <DollarSign size={22} />, color: 'green' },
  { type: 'buy_x_get_y', label: 'Buy X Get Y', description: 'Buy X items and get Y items free or discounted', icon: <Gift size={22} />, color: 'purple' },
  { type: 'bundle', label: 'Bundle', description: 'Special pricing when buying a set of products together', icon: <Package size={22} />, color: 'orange' },
  { type: 'free_shipping', label: 'Free Shipping', description: 'Remove shipping costs for qualifying orders', icon: <Truck size={22} />, color: 'teal' },
  { type: 'tiered', label: 'Tiered Discount', description: 'Variable discounts based on quantity or amount', icon: <BarChart2 size={22} />, color: 'indigo' },
  { type: 'free_product', label: 'Free Product', description: 'Add a free product to qualifying orders', icon: <Layers size={22} />, color: 'rose' },
]

const CONDITION_TYPES = [
  { value: 'order_total', label: 'Order Total', operators: ['>=', '<=', '=', '>', '<'], valueType: 'number' },
  { value: 'customer_type', label: 'Customer Type', operators: ['=', '!='], valueType: 'select', options: ['B2B', 'B2C'] },
  { value: 'customer_segment', label: 'Customer Segment', operators: ['=', '!=', 'in'], valueType: 'select', options: ['VIP', 'Premium', 'Standard', 'New'] },
  { value: 'customer_region', label: 'Customer Region', operators: ['=', '!=', 'in'], valueType: 'select', options: ['LATAM', 'EMEA', 'APAC', 'North America', 'US', 'MX', 'BR'] },
  { value: 'is_first_order', label: 'First Order', operators: ['='], valueType: 'boolean' },
  { value: 'loyalty_points', label: 'Loyalty Points', operators: ['>=', '<=', '>', '<'], valueType: 'number' },
  { value: 'product_category', label: 'Product Category', operators: ['in', 'not_in'], valueType: 'select', options: ['Electronics', 'Software', 'Hardware', 'Services', 'Accessories'] },
  { value: 'order_quantity', label: 'Order Quantity', operators: ['>=', '<=', '>', '<', '='], valueType: 'number' },
  { value: 'payment_method', label: 'Payment Method', operators: ['=', 'in'], valueType: 'select', options: ['credit_card', 'bank_transfer', 'paypal', 'cash'] },
]

const QUICK_REGIONS = [
  { type: 'territory' as const, code: 'LATAM', name: 'Latin America' },
  { type: 'territory' as const, code: 'EMEA', name: 'Europe, Middle East & Africa' },
  { type: 'territory' as const, code: 'APAC', name: 'Asia Pacific' },
  { type: 'territory' as const, code: 'AMER', name: 'Americas' },
  { type: 'country' as const, code: 'US', name: 'United States' },
  { type: 'country' as const, code: 'MX', name: 'Mexico' },
  { type: 'country' as const, code: 'BR', name: 'Brazil' },
  { type: 'country' as const, code: 'AR', name: 'Argentina' },
]

const STEPS = [
  { id: 1, label: 'Basic Info' },
  { id: 2, label: 'Conditions' },
  { id: 3, label: 'Discount' },
  { id: 4, label: 'Regions' },
  { id: 5, label: 'Review' },
]

// ─── Step components ────────────────────────────────────────────────────────
function Step1BasicInfo({ control, watch, setValue, errors }: { control: ReturnType<typeof useForm<FormData>>['control']; watch: ReturnType<typeof useForm<FormData>>['watch']; setValue: ReturnType<typeof useForm<FormData>>['setValue']; errors: ReturnType<typeof useForm<FormData>>['formState']['errors'] }) {
  const selectedType = watch('promotion_type')
  const isCombinableValue = watch('is_combinable')
  const priority = watch('priority')

  const generateCode = () => {
    const chars = 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789'
    const code = Array.from({ length: 8 }, () => chars[Math.floor(Math.random() * chars.length)]).join('')
    setValue('promo_code', code)
  }

  return (
    <div className="space-y-6">
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        <div className="md:col-span-2">
          <label className="label">Promotion Name <span className="text-red-500">*</span></label>
          <Controller
            name="name"
            control={control}
            render={({ field }) => (
              <input {...field} className={clsx('input', errors.name && 'border-red-400')} placeholder="e.g. Summer Sale 20% Off" />
            )}
          />
          {errors.name && <p className="mt-1 text-xs text-red-600">{errors.name.message}</p>}
        </div>
        <div className="md:col-span-2">
          <label className="label">Description</label>
          <Controller
            name="description"
            control={control}
            render={({ field }) => (
              <textarea {...field} className="input min-h-[80px] resize-none" placeholder="Optional description of this promotion..." />
            )}
          />
        </div>
        <div>
          <label className="label">Promo Code (optional)</label>
          <div className="flex gap-2">
            <Controller
              name="promo_code"
              control={control}
              render={({ field }) => (
                <input {...field} className="input font-mono uppercase" placeholder="e.g. SUMMER20" onChange={e => field.onChange(e.target.value.toUpperCase())} />
              )}
            />
            <button type="button" onClick={generateCode} className="btn-secondary btn-sm px-3 shrink-0" title="Generate random code">
              <RefreshCw size={14} />
            </button>
          </div>
        </div>
      </div>

      {/* Type selector */}
      <div>
        <label className="label">Promotion Type <span className="text-red-500">*</span></label>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-3">
          {PROMO_TYPES.map(pt => (
            <button
              key={pt.type}
              type="button"
              onClick={() => setValue('promotion_type', pt.type)}
              className={clsx(
                'flex flex-col items-start gap-2 p-4 rounded-xl border-2 text-left transition-all',
                selectedType === pt.type
                  ? 'border-brand-500 bg-brand-50 shadow-sm'
                  : 'border-slate-200 hover:border-slate-300 hover:bg-slate-50'
              )}
            >
              <div className={clsx(
                'w-10 h-10 rounded-lg flex items-center justify-center',
                selectedType === pt.type ? 'bg-brand-100 text-brand-700' : 'bg-slate-100 text-slate-500'
              )}>
                {pt.icon}
              </div>
              <div>
                <div className={clsx('font-semibold text-sm', selectedType === pt.type ? 'text-brand-900' : 'text-slate-900')}>{pt.label}</div>
                <div className="text-xs text-slate-500 mt-0.5 leading-snug">{pt.description}</div>
              </div>
              {selectedType === pt.type && (
                <div className="ml-auto absolute top-3 right-3">
                  <Check size={16} className="text-brand-600" />
                </div>
              )}
            </button>
          ))}
        </div>
        {errors.promotion_type && <p className="mt-1 text-xs text-red-600">Please select a promotion type</p>}
      </div>

      {/* Priority, dates, limits */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        <div>
          <label className="label">Priority: <span className="font-bold text-brand-600">{priority}</span></label>
          <p className="text-xs text-slate-500 mb-2">Higher priority promotions are applied first (1-100)</p>
          <Controller
            name="priority"
            control={control}
            render={({ field }) => (
              <input
                type="range"
                min={1}
                max={100}
                value={field.value}
                onChange={e => field.onChange(Number(e.target.value))}
                className="w-full accent-brand-600"
              />
            )}
          />
          <div className="flex justify-between text-xs text-slate-400 mt-1">
            <span>Low (1)</span>
            <span>High (100)</span>
          </div>
        </div>
        <div className="flex items-center justify-between p-4 bg-slate-50 rounded-xl border border-slate-200">
          <div>
            <p className="font-medium text-slate-900 text-sm">Combinable with other promotions</p>
            <p className="text-xs text-slate-500 mt-0.5">Allow this promo to stack with others</p>
          </div>
          <Controller
            name="is_combinable"
            control={control}
            render={({ field }) => (
              <button
                type="button"
                onClick={() => field.onChange(!field.value)}
                className={clsx('w-11 h-6 rounded-full transition-colors relative', field.value ? 'bg-brand-600' : 'bg-slate-300')}
              >
                <span className={clsx('absolute top-1 w-4 h-4 rounded-full bg-white shadow transition-all', field.value ? 'left-6' : 'left-1')} />
              </button>
            )}
          />
        </div>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <div>
          <label className="label">Valid From</label>
          <Controller name="valid_from" control={control} render={({ field }) => <input {...field} type="date" className="input" />} />
        </div>
        <div>
          <label className="label">Valid To</label>
          <Controller name="valid_to" control={control} render={({ field }) => <input {...field} type="date" className="input" />} />
        </div>
        <div>
          <label className="label">Max Total Uses</label>
          <Controller name="max_uses_total" control={control} render={({ field }) => (
            <input {...field} type="number" className="input" placeholder="Unlimited" min={1} onChange={e => field.onChange(e.target.value ? Number(e.target.value) : undefined)} value={field.value ?? ''} />
          )} />
        </div>
        <div>
          <label className="label">Max Per Customer</label>
          <Controller name="max_uses_per_customer" control={control} render={({ field }) => (
            <input {...field} type="number" className="input" placeholder="Unlimited" min={1} onChange={e => field.onChange(e.target.value ? Number(e.target.value) : undefined)} value={field.value ?? ''} />
          )} />
        </div>
      </div>
    </div>
  )
}

function Step2Conditions({ control }: { control: ReturnType<typeof useForm<FormData>>['control'] }) {
  const { fields, append, remove } = useFieldArray({ control, name: 'conditions' })

  return (
    <div className="space-y-4">
      <div className="p-4 bg-blue-50 border border-blue-200 rounded-xl flex gap-3">
        <Info size={16} className="text-blue-600 shrink-0 mt-0.5" />
        <div className="text-sm text-blue-800">
          <strong>Condition Builder:</strong> Add conditions that must be met for this promotion to apply.
          Multiple conditions are combined with AND logic.
        </div>
      </div>

      <div className="space-y-3">
        {fields.map((field, index) => {
          const condType = CONDITION_TYPES.find(ct => ct.value === (field as unknown as { condition_type: string }).condition_type)
          return (
            <div key={field.id} className="flex gap-3 p-4 bg-slate-50 rounded-xl border border-slate-200">
              <div className="flex-1 grid grid-cols-1 sm:grid-cols-3 gap-3">
                <Controller
                  name={`conditions.${index}.condition_type`}
                  control={control}
                  render={({ field: f }) => (
                    <select {...f} className="select text-sm">
                      <option value="">Select condition type</option>
                      {CONDITION_TYPES.map(ct => <option key={ct.value} value={ct.value}>{ct.label}</option>)}
                    </select>
                  )}
                />
                <Controller
                  name={`conditions.${index}.operator`}
                  control={control}
                  render={({ field: f }) => (
                    <select {...f} className="select text-sm">
                      <option value="">Operator</option>
                      {(condType?.operators || []).map(op => <option key={op} value={op}>{op}</option>)}
                    </select>
                  )}
                />
                <Controller
                  name={`conditions.${index}.value`}
                  control={control}
                  render={({ field: f }) => {
                    if (condType?.valueType === 'boolean') {
                      return (
                        <select className="select text-sm" value={String(f.value)} onChange={e => f.onChange(e.target.value)}>
                          <option value="true">Yes</option>
                          <option value="false">No</option>
                        </select>
                      )
                    }
                    if (condType?.valueType === 'select') {
                      return (
                        <select className="select text-sm" value={String(f.value || '')} onChange={e => f.onChange(e.target.value)}>
                          <option value="">Select value</option>
                          {(condType.options || []).map(o => <option key={o} value={o}>{o}</option>)}
                        </select>
                      )
                    }
                    return <input {...f} type="number" className="input text-sm" placeholder="Value" onChange={e => f.onChange(Number(e.target.value))} value={typeof f.value === 'number' ? f.value : ''} />
                  }}
                />
              </div>
              <div className="flex flex-col gap-2">
                <Controller
                  name={`conditions.${index}.negate`}
                  control={control}
                  render={({ field: f }) => (
                    <button
                      type="button"
                      onClick={() => f.onChange(!f.value)}
                      className={clsx('text-xs px-2 py-1 rounded-lg border font-medium transition-colors', f.value ? 'bg-red-50 text-red-600 border-red-200' : 'bg-white text-slate-500 border-slate-200 hover:border-slate-300')}
                    >
                      NOT
                    </button>
                  )}
                />
                <button type="button" onClick={() => remove(index)} className="p-1.5 text-red-400 hover:text-red-600 hover:bg-red-50 rounded-lg transition-colors">
                  <Trash2 size={14} />
                </button>
              </div>
            </div>
          )
        })}
      </div>

      <button
        type="button"
        onClick={() => append({ condition_type: '', operator: '', value: '', negate: false })}
        className="btn-secondary w-full border-dashed"
      >
        <Plus size={16} />
        Add Condition
      </button>

      {fields.length > 0 && (
        <div className="p-4 bg-violet-50 border border-violet-200 rounded-xl">
          <p className="text-xs font-semibold text-violet-700 uppercase tracking-wider mb-2">Logic Preview</p>
          <p className="text-sm text-violet-900 font-mono">
            {fields.map((f, i) => {
              const item = f as unknown as { condition_type: string; operator: string; value: string; negate: boolean }
              return (
                <span key={f.id}>
                  {i > 0 && <span className="text-violet-500 mx-2">AND</span>}
                  {item.negate && <span className="text-red-500">NOT </span>}
                  <span className="bg-violet-100 px-1.5 py-0.5 rounded">
                    {item.condition_type || '?'} {item.operator || '?'} {String(item.value || '?')}
                  </span>
                </span>
              )
            })}
          </p>
        </div>
      )}
    </div>
  )
}

function Step3Discount({ control, watch }: { control: ReturnType<typeof useForm<FormData>>['control']; watch: ReturnType<typeof useForm<FormData>>['watch'] }) {
  const promoType = watch('promotion_type')
  const appliesTo = watch('applies_to')
  const { fields: tierFields, append: appendTier, remove: removeTier } = useFieldArray({ control, name: 'tiers' })

  return (
    <div className="space-y-6">
      {/* Type-specific discount config */}
      {promoType === 'percentage' && (
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div>
            <label className="label">Discount Percentage <span className="text-red-500">*</span></label>
            <div className="relative">
              <Controller name="discount_value" control={control} render={({ field }) => (
                <input {...field} type="number" className="input pr-8" placeholder="20" min={0} max={100} onChange={e => field.onChange(Number(e.target.value))} value={field.value ?? ''} />
              )} />
              <span className="absolute right-3 top-1/2 -translate-y-1/2 text-slate-400 font-medium">%</span>
            </div>
          </div>
          <div>
            <label className="label">Max Discount Cap (optional)</label>
            <div className="relative">
              <span className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400 font-medium">$</span>
              <Controller name="max_discount_cap" control={control} render={({ field }) => (
                <input {...field} type="number" className="input pl-7" placeholder="No cap" min={0} onChange={e => field.onChange(e.target.value ? Number(e.target.value) : undefined)} value={field.value ?? ''} />
              )} />
            </div>
          </div>
        </div>
      )}

      {promoType === 'fixed_amount' && (
        <div>
          <label className="label">Discount Amount <span className="text-red-500">*</span></label>
          <div className="relative max-w-xs">
            <span className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400 font-medium">$</span>
            <Controller name="discount_value" control={control} render={({ field }) => (
              <input {...field} type="number" className="input pl-7" placeholder="50.00" min={0} onChange={e => field.onChange(Number(e.target.value))} value={field.value ?? ''} />
            )} />
          </div>
        </div>
      )}

      {promoType === 'buy_x_get_y' && (
        <div className="grid grid-cols-2 gap-4">
          <div>
            <label className="label">Buy Quantity <span className="text-red-500">*</span></label>
            <Controller name="buy_quantity" control={control} render={({ field }) => (
              <input {...field} type="number" className="input" placeholder="2" min={1} onChange={e => field.onChange(Number(e.target.value))} value={field.value ?? ''} />
            )} />
          </div>
          <div>
            <label className="label">Get Quantity <span className="text-red-500">*</span></label>
            <Controller name="get_quantity" control={control} render={({ field }) => (
              <input {...field} type="number" className="input" placeholder="1" min={1} onChange={e => field.onChange(Number(e.target.value))} value={field.value ?? ''} />
            )} />
          </div>
          <div className="col-span-2">
            <label className="label">Discount on "Get" Items (%)</label>
            <div className="relative max-w-xs">
              <Controller name="get_discount_percent" control={control} render={({ field }) => (
                <input {...field} type="number" className="input pr-8" placeholder="100 (free)" min={0} max={100} onChange={e => field.onChange(Number(e.target.value))} value={field.value ?? ''} />
              )} />
              <span className="absolute right-3 top-1/2 -translate-y-1/2 text-slate-400">%</span>
            </div>
          </div>
        </div>
      )}

      {promoType === 'tiered' && (
        <div>
          <div className="flex items-center justify-between mb-3">
            <label className="label mb-0">Discount Tiers</label>
            <button
              type="button"
              onClick={() => appendTier({ min_quantity: 1, discount_percent: 0 })}
              className="btn-secondary btn-sm"
            >
              <Plus size={14} />
              Add Tier
            </button>
          </div>
          <div className="space-y-2">
            {tierFields.length === 0 && (
              <p className="text-sm text-slate-400 py-4 text-center border-2 border-dashed border-slate-200 rounded-lg">
                Add tiers to define volume-based discounts
              </p>
            )}
            {tierFields.map((tier, i) => (
              <div key={tier.id} className="flex gap-3 items-center p-3 bg-slate-50 rounded-lg border border-slate-200">
                <span className="text-sm text-slate-500 shrink-0 w-16">Tier {i + 1}</span>
                <div className="flex items-center gap-2 flex-1">
                  <span className="text-sm text-slate-600">Min qty:</span>
                  <Controller name={`tiers.${i}.min_quantity`} control={control} render={({ field }) => (
                    <input {...field} type="number" className="input w-20 text-sm" min={1} onChange={e => field.onChange(Number(e.target.value))} />
                  )} />
                </div>
                <div className="flex items-center gap-2">
                  <span className="text-sm text-slate-600">Discount:</span>
                  <Controller name={`tiers.${i}.discount_percent`} control={control} render={({ field }) => (
                    <input {...field} type="number" className="input w-20 text-sm" min={0} max={100} onChange={e => field.onChange(Number(e.target.value))} />
                  )} />
                  <span className="text-sm text-slate-500">%</span>
                </div>
                <button type="button" onClick={() => removeTier(i)} className="p-1.5 text-red-400 hover:bg-red-50 rounded-lg">
                  <Trash2 size={14} />
                </button>
              </div>
            ))}
          </div>
        </div>
      )}

      {promoType === 'free_shipping' && (
        <div className="p-4 bg-teal-50 border border-teal-200 rounded-xl flex gap-3">
          <Truck size={20} className="text-teal-600 shrink-0" />
          <div>
            <p className="font-medium text-teal-800">Free Shipping Discount</p>
            <p className="text-sm text-teal-700 mt-0.5">This promotion will remove shipping costs for qualifying orders. Configure conditions in Step 2 (e.g., minimum order total).</p>
          </div>
        </div>
      )}

      {/* Applies To */}
      <div>
        <label className="label">Applies To</label>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
          {[
            { value: 'entire_order', label: 'Entire Order', desc: 'Discount applied to the whole order total' },
            { value: 'specific_products', label: 'Specific Products', desc: 'Choose which products get the discount' },
            { value: 'specific_categories', label: 'Specific Categories', desc: 'Discount on selected product categories' },
            { value: 'cheapest_item', label: 'Cheapest Item', desc: 'Discount applied to the lowest-priced item' },
            { value: 'most_expensive_item', label: 'Most Expensive Item', desc: 'Discount on the highest-priced item' },
          ].map(opt => (
            <Controller
              key={opt.value}
              name="applies_to"
              control={control}
              render={({ field }) => (
                <button
                  type="button"
                  onClick={() => field.onChange(opt.value)}
                  className={clsx(
                    'flex items-start gap-3 p-3 rounded-xl border-2 text-left transition-all',
                    field.value === opt.value ? 'border-brand-500 bg-brand-50' : 'border-slate-200 hover:border-slate-300'
                  )}
                >
                  <div className={clsx('w-4 h-4 rounded-full border-2 mt-0.5 shrink-0 flex items-center justify-center', field.value === opt.value ? 'border-brand-600 bg-brand-600' : 'border-slate-300')}>
                    {field.value === opt.value && <span className="w-1.5 h-1.5 bg-white rounded-full" />}
                  </div>
                  <div>
                    <div className="text-sm font-medium text-slate-900">{opt.label}</div>
                    <div className="text-xs text-slate-500 mt-0.5">{opt.desc}</div>
                  </div>
                </button>
              )}
            />
          ))}
        </div>
      </div>
    </div>
  )
}

function Step4Regions({ control, watch }: { control: ReturnType<typeof useForm<FormData>>['control']; watch: ReturnType<typeof useForm<FormData>>['watch'] }) {
  const { fields, append, remove } = useFieldArray({ control, name: 'regions' })
  const regions = watch('regions')
  const regionCodes = regions.map(r => r.region_code)

  const addQuickRegion = (r: typeof QUICK_REGIONS[0]) => {
    if (regionCodes.includes(r.code)) {
      remove(regions.findIndex(reg => reg.region_code === r.code))
    } else {
      append({ region_type: r.type, region_code: r.code, region_name: r.name })
    }
  }

  return (
    <div className="space-y-6">
      <div className="p-4 bg-blue-50 border border-blue-200 rounded-xl flex gap-3">
        <Globe size={16} className="text-blue-600 shrink-0 mt-0.5" />
        <div className="text-sm text-blue-800">
          Define the geographic regions where this promotion applies. Leave empty to make it global.
        </div>
      </div>

      {/* Quick add chips */}
      <div>
        <label className="label">Quick Add Regions</label>
        <div className="flex flex-wrap gap-2">
          {QUICK_REGIONS.map(r => {
            const isAdded = regionCodes.includes(r.code)
            return (
              <button
                key={r.code}
                type="button"
                onClick={() => addQuickRegion(r)}
                className={clsx(
                  'flex items-center gap-1.5 px-3 py-1.5 rounded-full text-sm font-medium border transition-all',
                  isAdded
                    ? 'bg-brand-600 text-white border-brand-600'
                    : 'bg-white text-slate-700 border-slate-300 hover:border-brand-400 hover:text-brand-700'
                )}
              >
                {isAdded ? <Check size={12} /> : <Plus size={12} />}
                {r.name}
              </button>
            )
          })}
        </div>
      </div>

      {/* Custom region input */}
      <div>
        <div className="flex items-center justify-between mb-3">
          <label className="label mb-0">Custom Regions</label>
          <button
            type="button"
            onClick={() => append({ region_type: 'country', region_code: '', region_name: '' })}
            className="btn-secondary btn-sm"
          >
            <Plus size={14} />
            Add Region
          </button>
        </div>

        <div className="space-y-2">
          {fields.map((field, index) => (
            <div key={field.id} className="flex gap-3 p-3 bg-slate-50 rounded-xl border border-slate-200">
              <Controller
                name={`regions.${index}.region_type`}
                control={control}
                render={({ field: f }) => (
                  <select {...f} className="select w-32 text-sm shrink-0">
                    <option value="country">Country</option>
                    <option value="state">State</option>
                    <option value="city">City</option>
                    <option value="territory">Territory</option>
                  </select>
                )}
              />
              <Controller
                name={`regions.${index}.region_code`}
                control={control}
                render={({ field: f }) => (
                  <input {...f} className="input w-24 text-sm font-mono uppercase" placeholder="Code" onChange={e => f.onChange(e.target.value.toUpperCase())} />
                )}
              />
              <Controller
                name={`regions.${index}.region_name`}
                control={control}
                render={({ field: f }) => (
                  <input {...f} className="input flex-1 text-sm" placeholder="Region name" />
                )}
              />
              <button type="button" onClick={() => remove(index)} className="p-1.5 text-red-400 hover:bg-red-50 rounded-lg transition-colors">
                <Trash2 size={14} />
              </button>
            </div>
          ))}
          {fields.length === 0 && (
            <div className="text-center py-8 text-slate-400 border-2 border-dashed border-slate-200 rounded-xl">
              <Globe size={28} className="mx-auto mb-2 opacity-40" />
              <p className="text-sm">No regions added — promotion applies globally</p>
            </div>
          )}
        </div>
      </div>
    </div>
  )
}

function Step5Review({ data }: { data: FormData }) {
  const promoType = PROMO_TYPES.find(pt => pt.type === data.promotion_type)

  const describeDiscount = (): string => {
    switch (data.promotion_type) {
      case 'percentage': return `${data.discount_value ?? 0}% off ${data.applies_to?.replace(/_/g, ' ')}`
      case 'fixed_amount': return `$${data.discount_value ?? 0} off ${data.applies_to?.replace(/_/g, ' ')}`
      case 'buy_x_get_y': return `Buy ${data.buy_quantity ?? 'X'} get ${data.get_quantity ?? 'Y'} at ${data.get_discount_percent ?? 100}% off`
      case 'free_shipping': return 'Free shipping'
      case 'tiered': return `Tiered discount (${data.tiers?.length ?? 0} tiers)`
      default: return data.promotion_type
    }
  }

  const describeConditions = (): string => {
    if (!data.conditions?.length) return 'No conditions (applies to all orders)'
    return data.conditions.map(c => `${c.negate ? 'NOT ' : ''}${c.condition_type} ${c.operator} ${c.value}`).join(' AND ')
  }

  return (
    <div className="space-y-6">
      <div className="p-5 bg-gradient-to-r from-brand-50 to-violet-50 border border-brand-200 rounded-xl">
        <p className="text-sm font-semibold text-slate-600 uppercase tracking-wider mb-2">Promotion Preview</p>
        <div className="text-slate-800 space-y-1">
          <p><strong>This promotion</strong> <span className="text-brand-700 font-semibold">"{data.name}"</span></p>
          <p>gives <span className="text-emerald-700 font-semibold">{describeDiscount()}</span></p>
          {data.conditions?.length ? (
            <p>when: <span className="font-mono text-sm bg-white px-2 py-0.5 rounded border border-slate-200">{describeConditions()}</span></p>
          ) : null}
          {data.regions?.length ? (
            <p>in regions: <span className="font-semibold">{data.regions.map(r => r.region_name).join(', ')}</span></p>
          ) : (
            <p>globally (all regions)</p>
          )}
        </div>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
        {[
          { label: 'Type', value: promoType?.label || data.promotion_type },
          { label: 'Priority', value: String(data.priority) },
          { label: 'Promo Code', value: data.promo_code || 'None (automatic)' },
          { label: 'Combinable', value: data.is_combinable ? 'Yes' : 'No' },
          { label: 'Valid From', value: data.valid_from || 'Immediately' },
          { label: 'Valid To', value: data.valid_to || 'No end date' },
          { label: 'Max Total Uses', value: data.max_uses_total ? String(data.max_uses_total) : 'Unlimited' },
          { label: 'Max Per Customer', value: data.max_uses_per_customer ? String(data.max_uses_per_customer) : 'Unlimited' },
        ].map(item => (
          <div key={item.label} className="flex justify-between items-center p-3 bg-slate-50 rounded-lg border border-slate-200">
            <span className="text-sm text-slate-500">{item.label}</span>
            <span className="text-sm font-medium text-slate-900">{item.value}</span>
          </div>
        ))}
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
        <div className="card p-4">
          <div className="text-xs text-slate-500 font-medium uppercase tracking-wider mb-1">Conditions</div>
          <div className="text-2xl font-bold text-slate-900">{data.conditions?.length ?? 0}</div>
          <div className="text-xs text-slate-500">rules configured</div>
        </div>
        <div className="card p-4">
          <div className="text-xs text-slate-500 font-medium uppercase tracking-wider mb-1">Regions</div>
          <div className="text-2xl font-bold text-slate-900">{data.regions?.length ?? 0}</div>
          <div className="text-xs text-slate-500">{data.regions?.length ? 'specific regions' : 'global'}</div>
        </div>
        <div className="card p-4">
          <div className="text-xs text-slate-500 font-medium uppercase tracking-wider mb-1">Discount Tiers</div>
          <div className="text-2xl font-bold text-slate-900">{data.tiers?.length ?? 0}</div>
          <div className="text-xs text-slate-500">pricing levels</div>
        </div>
      </div>
    </div>
  )
}

// ─── Main Page ──────────────────────────────────────────────────────────────
export function PromotionFormPage() {
  const navigate = useNavigate()
  const { id } = useParams<{ id?: string }>()
  const isEdit = Boolean(id)
  const [step, setStep] = useState(1)

  const { data: existing } = useQuery({
    queryKey: ['promotion', id],
    queryFn: () => promotionsApi.get(Number(id)),
    enabled: Boolean(id),
    retry: false,
  })

  const { control, watch, setValue, handleSubmit, formState: { errors } } = useForm<FormData>({
    resolver: zodResolver(formSchema),
    defaultValues: {
      name: existing?.name || '',
      description: existing?.description || '',
      promo_code: existing?.promo_code || '',
      promotion_type: (existing?.promotion_type as PromotionType) || 'percentage',
      priority: existing?.priority || 50,
      is_combinable: existing?.is_combinable || false,
      valid_from: existing?.valid_from || '',
      valid_to: existing?.valid_to || '',
      max_uses_total: existing?.max_uses_total,
      max_uses_per_customer: existing?.max_uses_per_customer,
      conditions: existing?.conditions || [],
      discount_value: existing?.discounts?.[0]?.discount_value,
      applies_to: existing?.discounts?.[0]?.applies_to || 'entire_order',
      tiers: existing?.discounts?.[0]?.tiers || [],
      regions: existing?.regions || [],
    },
  })

  const formData = watch()

  const saveMutation = useMutation({
    mutationFn: async (data: FormData & { activate?: boolean }) => {
      const payload = {
        name: data.name,
        description: data.description,
        promo_code: data.promo_code,
        promotion_type: data.promotion_type,
        priority: data.priority,
        is_combinable: data.is_combinable,
        valid_from: data.valid_from,
        valid_to: data.valid_to,
        max_uses_total: data.max_uses_total,
        max_uses_per_customer: data.max_uses_per_customer,
        status: data.activate ? 'active' : 'draft',
        conditions: data.conditions,
        discounts: [{
          discount_type: data.promotion_type,
          discount_value: data.discount_value,
          max_discount_cap: data.max_discount_cap,
          buy_quantity: data.buy_quantity,
          get_quantity: data.get_quantity,
          get_discount_percent: data.get_discount_percent,
          applies_to: data.applies_to,
          tiers: data.tiers,
        }],
        regions: data.regions,
      }
      if (isEdit) return promotionsApi.update(Number(id), payload)
      return promotionsApi.create(payload)
    },
    onSuccess: () => navigate('/promotions'),
  })

  const canProceed = (): boolean => {
    if (step === 1) return Boolean(formData.name && formData.promotion_type)
    return true
  }

  return (
    <div className="max-w-5xl">
      <div className="flex items-center gap-4 mb-6">
        <button onClick={() => navigate('/promotions')} className="btn-ghost p-2 rounded-lg">
          <ArrowLeft size={20} />
        </button>
        <PageHeader
          title={isEdit ? 'Edit Promotion' : 'Create Promotion'}
          subtitle="Configure your promotional campaign step by step"
        />
      </div>

      {/* Step indicators */}
      <div className="flex items-center mb-8">
        {STEPS.map((s, i) => (
          <div key={s.id} className="flex items-center flex-1 last:flex-none">
            <button
              onClick={() => s.id < step && setStep(s.id)}
              className={clsx(
                'flex items-center gap-2 shrink-0',
                s.id < step ? 'cursor-pointer' : 'cursor-default'
              )}
            >
              <div className={clsx(
                'w-8 h-8 rounded-full flex items-center justify-center text-sm font-bold transition-all',
                s.id === step ? 'bg-brand-600 text-white shadow-md shadow-brand-200' :
                  s.id < step ? 'bg-emerald-500 text-white' :
                    'bg-slate-200 text-slate-500'
              )}>
                {s.id < step ? <Check size={14} /> : s.id}
              </div>
              <span className={clsx('text-sm font-medium hidden sm:block', s.id === step ? 'text-brand-700' : s.id < step ? 'text-emerald-700' : 'text-slate-400')}>
                {s.label}
              </span>
            </button>
            {i < STEPS.length - 1 && (
              <div className={clsx('h-0.5 flex-1 mx-3 transition-colors', s.id < step ? 'bg-emerald-400' : 'bg-slate-200')} />
            )}
          </div>
        ))}
      </div>

      {/* Step content */}
      <div className="card p-6 mb-6">
        {step === 1 && <Step1BasicInfo control={control} watch={watch} setValue={setValue} errors={errors} />}
        {step === 2 && <Step2Conditions control={control} />}
        {step === 3 && <Step3Discount control={control} watch={watch} />}
        {step === 4 && <Step4Regions control={control} watch={watch} />}
        {step === 5 && <Step5Review data={formData} />}
      </div>

      {/* Navigation buttons */}
      <div className="flex items-center justify-between">
        <button
          onClick={() => step > 1 ? setStep(step - 1) : navigate('/promotions')}
          className="btn-secondary"
        >
          <ArrowLeft size={16} />
          {step === 1 ? 'Cancel' : 'Back'}
        </button>

        <div className="flex items-center gap-3">
          {step === STEPS.length ? (
            <>
              <button
                onClick={handleSubmit((data) => saveMutation.mutate({ ...data, activate: false }))}
                disabled={saveMutation.isPending}
                className="btn-secondary"
              >
                <Save size={16} />
                Save as Draft
              </button>
              <button
                onClick={handleSubmit((data) => saveMutation.mutate({ ...data, activate: true }))}
                disabled={saveMutation.isPending}
                className="btn-primary"
              >
                <Zap size={16} />
                {saveMutation.isPending ? 'Saving...' : 'Activate Promotion'}
              </button>
            </>
          ) : (
            <button
              onClick={() => canProceed() && setStep(step + 1)}
              disabled={!canProceed()}
              className="btn-primary"
            >
              Next
              <ArrowRight size={16} />
            </button>
          )}
        </div>
      </div>
    </div>
  )
}
