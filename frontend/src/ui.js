/* 轻量提示（原型风格） */
import api from './api'

export function toast(msg) {
  const el = document.createElement('div')
  el.className = 'toast'
  el.textContent = msg
  document.body.appendChild(el)
  setTimeout(() => el.remove(), 2600)
}

export async function confirmBox(msg) {
  return window.confirm(msg)
}

/* PDF 在线预览弹窗（内嵌 iframe，附下载按钮；不改动原文件） */
export function previewPdf(blob, filename = 'preview.pdf') {
  const url = URL.createObjectURL(blob)
  const mask = document.createElement('div')
  mask.className = 'modal-mask'
  mask.style.zIndex = 999
  const box = document.createElement('div')
  box.style.cssText = 'width:86vw;height:86vh;background:#fff;border-radius:14px;display:flex;flex-direction:column;overflow:hidden;box-shadow:0 20px 50px rgba(15,23,42,.3)'
  const head = document.createElement('div')
  head.style.cssText = 'display:flex;align-items:center;gap:10px;padding:10px 16px;border-bottom:1px solid var(--line)'
  head.innerHTML = `<b style="font-size:13px">${filename}</b>`
  const dl = document.createElement('button')
  dl.className = 'btn sm'
  dl.textContent = '⤓ 下载'
  dl.onclick = () => {
    const a = document.createElement('a')
    a.href = url
    a.download = filename
    a.click()
  }
  const close = document.createElement('button')
  close.className = 'btn sm'
  close.textContent = '✕ 关闭'
  close.style.marginLeft = 'auto'
  close.onclick = () => {
    mask.remove()
    URL.revokeObjectURL(url)
  }
  head.appendChild(dl)
  head.appendChild(close)
  const frame = document.createElement('iframe')
  frame.src = url
  frame.style.cssText = 'flex:1;border:none;width:100%'
  box.appendChild(head)
  box.appendChild(frame)
  mask.appendChild(box)
  mask.onclick = (e) => {
    if (e.target === mask) {
      mask.remove()
      URL.revokeObjectURL(url)
    }
  }
  document.body.appendChild(mask)
}

/* 国内装箱单导入流程：选文件 → 预览内容 → 确认导入 → 状态反馈 */
export function plImportFlow(shipmentId, onDone) {
  const input = document.createElement('input')
  input.type = 'file'
  input.accept = '.xlsx,.xlsm'
  input.onchange = async () => {
    const f = input.files?.[0]
    if (!f) return
    toast('正在解析装箱单…')
    let parsed
    try {
      parsed = await api.plParse(shipmentId, f)
    } catch (e) {
      toast('解析失败：' + e.message)
      return
    }
    showPlConfirm(shipmentId, f, parsed, onDone)
  }
  input.click()
}

function showPlConfirm(shipmentId, file, parsed, onDone) {
  const filename = file.name
  const mask = document.createElement('div')
  mask.className = 'modal-mask'
  mask.style.zIndex = 999
  const box = document.createElement('div')
  box.style.cssText = 'width:680px;max-width:92vw;max-height:86vh;overflow:auto;background:#fff;border-radius:14px;padding:18px;box-shadow:0 20px 50px rgba(15,23,42,.25)'
  const unmatched = parsed.items.filter((i) => !i.matched).length
  const rows = parsed.items
    .map(
      (i) => `<tr>
        <td style="padding:5px 8px;border-bottom:1px solid #E5EAF2">${i.no}</td>
        <td style="padding:5px 8px;border-bottom:1px solid #E5EAF2">${i.name_cn}</td>
        <td style="padding:5px 8px;border-bottom:1px solid #E5EAF2;font-family:Consolas,monospace;color:#2563EB">${i.oe_no}</td>
        <td style="padding:5px 8px;border-bottom:1px solid #E5EAF2;text-align:right">${i.qty}</td>
        <td style="padding:5px 8px;border-bottom:1px solid #E5EAF2">${i.matched ? i.name_en : '<span style="color:#DC2626">未匹配（将保留中文名）</span>'}</td>
      </tr>`
    )
    .join('')
  box.innerHTML = `
    <div style="display:flex;align-items:center;margin-bottom:10px">
      <b style="font-size:15px">导入国内装箱单 · 预览确认</b>
      <span style="margin-left:auto;font-size:11px;color:#64748B">${filename}</span>
    </div>
    <div style="display:flex;gap:8px;flex-wrap:wrap;margin-bottom:10px">
      <span class="badge b-blue">共 ${parsed.items.length} 行</span>
      <span class="badge b-blue">总数量 ${parsed.total_qty}</span>
      <span class="badge b-gray">箱数 ${parsed.ctn || '—'}</span>
      <span class="badge b-gray">尺寸 ${parsed.length || '—'}×${parsed.width || '—'}×${parsed.height || '—'} M</span>
      <span class="badge b-gray">重量 ${parsed.weight || '—'} KG</span>
      <span class="badge ${unmatched ? 'b-red' : 'b-green'}">英文名匹配 ${parsed.items.length - unmatched}/${parsed.items.length}</span>
    </div>
    <table class="table" style="font-size:12px">
      <thead><tr><th style="padding:6px 8px">#</th><th style="padding:6px 8px">中文名</th><th style="padding:6px 8px">OE 号</th><th class="num" style="padding:6px 8px">数量</th><th style="padding:6px 8px">产品库英文名（导入后显示）</th></tr></thead>
      <tbody>${rows}</tbody>
    </table>
    <div class="hint" id="plConfirmHint">导入后将覆盖当前装箱单（预览/下载显示本版本），并把箱规回写批次</div>
    <div style="display:flex;gap:8px;margin-top:12px;justify-content:flex-end">
      <button class="btn" id="plCancel">取消</button>
      <button class="btn primary" id="plConfirm">确认导入</button>
    </div>`
  mask.appendChild(box)
  document.body.appendChild(mask)
  const close = () => mask.remove()
  box.querySelector('#plCancel').onclick = close
  box.querySelector('#plConfirm').onclick = async () => {
    const btn = box.querySelector('#plConfirm')
    btn.disabled = true
    btn.textContent = '导入中…'
    try {
      const blob = await api.plImport(shipmentId, file)
      // success view
      box.innerHTML = `
        <div style="text-align:center;padding:24px">
          <div style="font-size:40px">✅</div>
          <h2 style="margin:12px 0 6px">导入成功</h2>
          <p style="color:#64748B;font-size:12.5px">
            共 ${parsed.items.length} 行 · 总数量 ${parsed.total_qty} ·
            箱规已回写批次 · 客户版装箱单已生成并覆盖为当前版本
          </p>
          <div style="display:flex;gap:8px;justify-content:center;margin-top:14px">
            <button class="btn primary" id="plView">👁 预览装箱单</button>
            <button class="btn" id="plClose">关闭</button>
          </div>
        </div>`
      box.querySelector('#plClose').onclick = close
      box.querySelector('#plView').onclick = () => previewPdf(blob, '装箱单.pdf')
      toast(`导入成功：${parsed.items.length} 行`)
      if (onDone) onDone()
    } catch (e) {
      btn.disabled = false
      btn.textContent = '确认导入'
      toast('导入失败：' + e.message)
    }
  }
}
