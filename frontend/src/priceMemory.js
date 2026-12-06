/** 报价阶段取价：客户规则价 > 客户历史价 > 产品标准价。 */
import api from './api'

function describe(last) {
  const price = `${last.currency} ${Number(last.price).toFixed(2)}`
  const base = `上次报价 ${price}（${last.date} ${last.quote_no}）`
  return last.same_currency ? base : `${base} · 币种不同，未自动套用`
}

function describeRule(rule, currency) {
  const price = `${rule.currency || currency} ${Number(rule.price).toFixed(2)}`
  const base = `${rule.scope}协议价 ${price}（${rule.name}）`
  return rule.same_currency ? base : `${base} · 币种不同，未自动套用`
}

export function memoryLines(history) {
  return (history || []).map(
    (h) => `${h.date} ${h.quote_no} · ${h.currency} ${Number(h.price).toFixed(2)} × ${h.qty || 0}${h.unit ? ' ' + h.unit : ''}`
  )
}

export async function fetchPriceMemory(customerId, oe, productId, currency, qty) {
  if (!customerId || (!oe && !productId)) return null
  try {
    return await api.quotePriceMemory({
      customer_id: customerId,
      oe: oe || '',
      product_id: productId || undefined,
      currency: currency || '',
      qty: Number(qty || 0)
    })
  } catch {
    return null
  }
}

function decorate(item, form, m, { autoFill }) {
  if (!m || !item) return
  item._history = m.history || []
  item._memoryLines = memoryLines(m.history)
  const rule = m.rule
  if (rule) {
    item._memory = describeRule(rule, form.value.currency)
    item._priceSource = 'rule'
    if (autoFill && rule.same_currency && rule.price) item.unit_price = rule.price
    return
  }
  if (m.last) {
    item._memory = describe(m.last)
    item._priceSource = 'history'
    if (autoFill && m.last.same_currency && m.last.price) item.unit_price = m.last.price
  }
}

/** 新增报价行：规则价优先，同币种才自动套用；不同币种只展示提示。 */
export async function applyPriceMemory(item, form) {
  const m = await fetchPriceMemory(form.value.customer_id, item.oe_no, item.product_id,
    form.value.currency, item.qty)
  decorate(item, form, m, { autoFill: true })
  return m
}

/** 打开已有草稿 / 询价导入 / 快速片段转入：批量展示历史价与规则价，不覆盖已填单价。 */
export async function hydrateQuoteItems(items, form) {
  if (!form.value.customer_id || !items || !items.length) return
  const lines = items.map((it) => ({
    oe: it.oe_no || '', product_id: it.product_id || null, qty: Number(it.qty || 0)
  }))
  try {
    const res = await api.quotePriceMemoryBatch({
      customer_id: form.value.customer_id,
      currency: form.value.currency,
      lines
    })
    const list = res.items || []
    list.forEach((m, i) => decorate(items[i], form, m, { autoFill: false }))
  } catch {
    /* 历史价只是辅助信息，失败不影响报价 */
  }
}
