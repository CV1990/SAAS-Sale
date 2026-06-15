# Promotions Engine — Technical Documentation

## Overview

The Promotions Engine is the **key differentiator** of this platform. It allows business users to create highly targeted promotional campaigns using combinations of conditions that go far beyond what standard ERP/CRM systems offer.

Unlike Odoo's basic discount pricelist system, this engine supports:
- 19 different condition types
- Complex AND/OR boolean logic
- 7 discount types with 5 application scopes
- Priority-based conflict resolution
- Per-customer usage limits
- Real-time simulation without order commitment

---

## Condition Types Reference

| Type | Description | Operators | Value Format |
|---|---|---|---|
| `region` | Customer's country or sales region | `equals`, `in`, `not_in`, `not_equals` | `"MX"` or `["MX","CO","PE"]` |
| `customer_segment` | CRM segment classification | `equals`, `in`, `not_in` | `"vip"`, `"new"`, `"regular"`, `"at_risk"` |
| `customer_tag` | Custom tags on the customer record | `in`, `not_in`, `contains` | `["premium", "wholesale"]` |
| `customer_type` | B2B or B2C | `equals`, `in` | `"b2b"` or `"b2c"` |
| `product` | Specific products in the order | `in`, `not_in`, `contains` | `[101, 205, 300]` (product IDs) |
| `product_category` | Product category in the order | `in`, `not_in`, `contains` | `[5, 12]` (category IDs) |
| `product_tag` | Tags on order products | `in`, `not_in`, `contains` | `["electronics", "seasonal"]` |
| `min_order_value` | Minimum total order amount | `greater_than`, `less_than`, `equals` | `500.00` |
| `min_order_qty` | Minimum total item quantity | `greater_than`, `less_than` | `10` |
| `min_product_qty` | Minimum qty of a specific product | — | `{"product_id": 101, "min_qty": 5}` |
| `date_range` | Order must fall within a date range | — | `{"from": "2025-12-01", "to": "2025-12-31"}` |
| `day_of_week` | Day of the week (0=Mon, 6=Sun) | — | `[4, 5]` (Friday and Saturday) |
| `time_of_day` | Time window for the order | — | `{"from": "14:00", "to": "18:00"}` |
| `payment_method` | How the customer is paying | `in`, `equals` | `"credit_card"` or `["wire", "credit_card"]` |
| `channel` | Sales channel of the order | `in`, `equals` | `"online"`, `"phone"`, `"field"`, `"pos"` |
| `first_order` | Is this the customer's first order? | — | `true` or `false` |
| `loyalty_points_min` | Minimum loyalty points balance | `greater_than`, `less_than` | `1000` |
| `warehouse` | Fulfillment warehouse | `in`, `equals` | `[3, 7]` (warehouse IDs) |
| `sales_rep` | Assigned sales representative | — | Handled at service layer |

---

## Discount Types Reference

| Type | Description | Key Fields |
|---|---|---|
| `percentage` | % off the applicable base | `discount_value` (e.g., 20 = 20%), `max_discount_amount` (cap) |
| `fixed_amount` | Flat currency amount off | `discount_value` (e.g., 50 = $50 off) |
| `fixed_price` | Set a fixed total price on the scope | `discount_value` (new price, e.g., 99.99) |
| `buy_x_get_y` | Buy X items, get Y free/discounted | `buy_quantity`, `get_quantity`, `get_product_id`, `get_discount_percent` |
| `tiered` | Quantity-based stepped discounts | `tiers`: `[{"min_qty": 10, "discount": 5}, {"min_qty": 25, "discount": 10}]` |
| `free_product` | Add a free product to the order | `free_product_id`, `free_quantity` |
| `free_shipping` | Mark shipping as free (integration point) | (no extra fields) |

### Discount Scopes

| Scope | Description |
|---|---|
| `order` | Apply discount to the entire order total |
| `specific_products` | Apply only to listed `applies_to_product_ids` |
| `specific_categories` | Apply only to products in `applies_to_category_ids` |
| `cheapest_item` | Apply to the lowest-priced item in the order |
| `most_expensive_item` | Apply to the highest-priced item in the order |

---

## AND/OR Condition Logic

Conditions are organized into **condition groups** (integer). The logic is:

- **Within the same group** → conditions are combined with **AND**
- **Between different groups** → groups are combined with **OR**

### Example

You want to match: *"(Customer in LATAM AND Customer is VIP) OR (Order > $500)"*

```json
[
  {"condition_group": 0, "condition_type": "region", "operator": "in", "value": ["MX","CO","AR","PE","CL"]},
  {"condition_group": 0, "condition_type": "customer_segment", "operator": "equals", "value": "vip"},
  {"condition_group": 1, "condition_type": "min_order_value", "operator": "greater_than", "value": 500}
]
```

Group 0: `region IN LATAM AND segment = vip`
Group 1: `order_total > 500`
Result: `(Group 0) OR (Group 1)` → matches either condition

### Negation

Any condition can have `"negate": true` to invert it:
- `region IN ["US"]` with `negate: true` → applies to **non-US** customers

---

## Priority and Conflict Resolution

When multiple promotions match an order:

1. **Combinable promotions** (`is_combinable: true`) are **all applied** and stacked.
2. **Non-combinable promotions** — only the one with the **highest discount amount** wins.
3. The final list is sorted by discount amount descending for display.

This means:
- A "10% off all orders" (combinable) + "Free shipping" (combinable) both apply
- A "20% off VIP" (non-combinable) vs "15% off LATAM" (non-combinable) → only the 20% applies

---

## Real-World Use Case Examples

### Example 1: VIP LATAM Discount
*20% off for VIP customers in LATAM on orders > $500*

```json
{
  "name": "VIP LATAM Q4 2025",
  "type": "percentage",
  "status": "active",
  "priority": 20,
  "is_combinable": false,
  "valid_from": "2025-10-01T00:00:00Z",
  "valid_to": "2025-12-31T23:59:59Z",
  "conditions": [
    {"condition_group": 0, "condition_type": "customer_segment", "operator": "equals", "value": "vip"},
    {"condition_group": 0, "condition_type": "region", "operator": "in", "value": ["MX","CO","AR","PE","CL","BR"]},
    {"condition_group": 0, "condition_type": "min_order_value", "operator": "greater_than", "value": 500}
  ],
  "discounts": [
    {"discount_type": "percentage", "discount_value": 20, "applies_to": "order"}
  ]
}
```

### Example 2: Buy 3 Get 1 Free on Electronics
*B2B customers buying Electronics get 1 free unit for every 3 purchased*

```json
{
  "name": "Buy 3 Get 1 - Electronics B2B",
  "type": "buy_x_get_y",
  "conditions": [
    {"condition_group": 0, "condition_type": "customer_type", "operator": "equals", "value": "b2b"},
    {"condition_group": 0, "condition_type": "product_category", "operator": "in", "value": [5]}
  ],
  "discounts": [
    {
      "discount_type": "buy_x_get_y",
      "buy_quantity": 3,
      "get_quantity": 1,
      "get_discount_percent": 100,
      "applies_to": "order"
    }
  ]
}
```

### Example 3: Tiered Volume Discounts
*5% for 10+ units, 10% for 25+ units, 15% for 50+ units*

```json
{
  "name": "Volume Tiered Discount",
  "type": "tiered",
  "conditions": [],
  "discounts": [
    {
      "discount_type": "tiered",
      "tiers": [
        {"min_qty": 10, "discount": 5},
        {"min_qty": 25, "discount": 10},
        {"min_qty": 50, "discount": 15}
      ],
      "applies_to": "order"
    }
  ]
}
```

### Example 4: Flash Sale — Friday Afternoons
*30% off specific products on Fridays between 2pm-6pm*

```json
{
  "name": "Flash Sale Fridays",
  "type": "percentage",
  "conditions": [
    {"condition_group": 0, "condition_type": "day_of_week", "operator": "in", "value": [4]},
    {"condition_group": 0, "condition_type": "time_of_day", "operator": "between", "value": {"from": "14:00", "to": "18:00"}}
  ],
  "discounts": [
    {
      "discount_type": "percentage",
      "discount_value": 30,
      "applies_to": "specific_products",
      "applies_to_product_ids": [101, 102, 103]
    }
  ]
}
```

### Example 5: New Customer First Order
*15% off any first order for new B2C customers*

```json
{
  "name": "Welcome 15% - New Customers",
  "type": "percentage",
  "max_uses_per_customer": 1,
  "conditions": [
    {"condition_group": 0, "condition_type": "first_order", "operator": "equals", "value": true},
    {"condition_group": 0, "condition_type": "customer_type", "operator": "equals", "value": "b2c"}
  ],
  "discounts": [
    {"discount_type": "percentage", "discount_value": 15, "applies_to": "order"}
  ]
}
```

---

## API Usage

### Evaluate promotions for a cart (preview)

```bash
curl -X POST http://localhost/api/v1/promotions/evaluate \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{
    "customer_id": 42,
    "customer_type": "b2b",
    "customer_segment": "vip",
    "customer_region": "LATAM",
    "customer_country": "MX",
    "customer_tags": ["wholesale"],
    "loyalty_points": 500,
    "is_first_order": false,
    "order_channel": "online",
    "payment_method": "credit_card",
    "order_lines": [
      {"product_id": 101, "product_category_id": 5, "product_tags": ["electronics"], "qty": 3, "unit_price": 200.00, "subtotal": 600.00}
    ],
    "promo_code": null
  }'
```

### Simulate a specific promotion

```bash
curl -X POST http://localhost/api/v1/promotions/simulate \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{
    "promotion_id": 7,
    "test_contexts": [
      {"customer_type": "b2b", "customer_segment": "vip", "customer_country": "MX", "order_total": 600, ...}
    ]
  }'
```
