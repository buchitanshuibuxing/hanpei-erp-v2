/** 报价阶段的客户历史价：查询、展示与（同币种时）自动带出。 */
import api from './api'

function describe(last) {
  const price = `${last.currency} ${Number(last.price).toFixed(2)}`
  const base = `上次报价 ${price}（${last.date} ${last.quote_no}）`
  return last.same_currency ? base : `${base} · 币种不同，未自动套用`
}

export function memoryLines(history) {
  return (history || []).map(
    (h) => `${h.date} ${h.quote_no} · ${h.currency} ${Number(h.price).toFixed(2)} × ${h.qty || 0}${h.unit ? ' ' + h.unit : ''}`
  )
}

export async function fetchPriceMemory(customerId, oe, productId, currency) {
  if (!customerId || (!oe && !productId)) return null
  try {
    return await api.quotePriceMemory({
      customer_id: customerId,
      oe: oe || '',
      product_id: productId || undefined,
      currency: currency || ''
    })
  } catch {
    return null
  }
}

/** 新增报价行：同币种才自动套用上次价；不同币种只展示提示。 */
export async function applyPriceMemory(item, form) {
  const m = await fetchPriceMemory(form.value.customer_id, item.oe_no, item.product_id, form.value.currency)
  if (!m) return null
  item._history = m.history || []
  item._memoryLines = memoryLines(m.history)
  if (m.last) {
    item._memory = describe(m.last)
    if (m.last.same_currency && m.last.price) item.unit_price = m.last.price
  }
  return m
}

/** 打开已有草稿 / 从询价导入或快速片段转入：批量补齐每行的历史价，只展示不覆盖已填单价。 */
export async function hydrateQuoteItems(items, form) {
  if (!form.value.customer_id || !items || !items.length) return
  const lines = items.map((it) => ({ oe: it.oe_no || '', product_id: it.product_id || null }))
  try {
    const res = await api.quotePriceMemoryBatch({
      customer_id: form.value.customer_id,
      currency: form.value.currency,
      lines
    })
    const list = res.items || []
    list.forEach((m, i) => {
      const it = items[i]
      if (!it || !m) return
      it._history = m.history || []
      it._memoryLines = memoryLines(m.history)
      if (m.last) it._memory = describe(m.last)
    })
  } catch {
    /* 历史价只是辅助信息，失败不影响报价 */
  }
}
