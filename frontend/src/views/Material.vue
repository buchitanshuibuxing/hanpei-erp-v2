<template>
  <div>
    <div class="page-head">
      <h2>素材管理 <span class="badge b-blue" style="vertical-align: middle">对接素材库 API</span> <span class="tag-pill" style="margin-left: 8px">演示数据</span></h2>
      <div class="actions">
        <button class="btn"><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 15.5a3.5 3.5 0 1 0 0-7 3.5 3.5 0 0 0 0 7 M12 2v2 M12 20v2 M2 12h2 M20 12h2 M4.9 4.9l1.4 1.4 M17.7 17.7l1.4 1.4 M19.1 4.9l-1.4 1.4 M6.3 17.7l-1.4 1.4"/></svg> 同步配置</button>
        <button class="btn"><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M20 11a8 8 0 1 0-2.3 6.3 M20 4v7h-7"/></svg> 立即同步</button>
        <button class="btn primary">⤓ 批量下载原图</button>
      </div>
    </div>

    <div class="card" style="margin-bottom: 12px">
      <div class="qp-input">
        <input placeholder="模糊搜索：OE 号 / 品名 / 关键字（支持批量，空格/逗号分隔）…" />
        <button class="btn primary" style="height: 44px; padding: 0 22px">检 索</button>
      </div>
      <div class="hint">接口：GET /api/v1/images/search?q=… · OE 号忽略横杠空格差异，关键字模糊匹配品名/标签 · 缩略图秒开，点开看原图 · 最后同步：今天 08:00（每晚增量同步到本地缓存）</div>
    </div>

    <div class="card fill">
      <h3>检索结果：2 个型号 · 5 张图片 <span class="more">切换：按型号分组 / 平铺</span></h3>
      <div style="display: flex; align-items: center; gap: var(--space-2); flex-wrap: wrap; background: #f8fafc; border: 1px solid var(--line); border-radius: var(--radius-lg); padding: 9px 12px; margin-bottom: 14px">
        <label style="font-size: var(--fs-sm); color: var(--gray); display: flex; align-items: center; gap: 6px"><input type="checkbox" checked /> 全选</label>
        <span class="badge b-blue">已选 3 张</span>
        <span style="width: 1px; height: 18px; background: var(--line)"></span>
        <span style="font-size: var(--fs-sm); color: var(--gray)">水印模板</span>
        <select style="height: 28px; border: 1px solid var(--line); border-radius: var(--radius-md); font-size: var(--fs-sm); padding: 0 8px">
          <option>Facebook 通用（Logo + WhatsApp）</option><option>仅 Logo</option><option>无水印</option>
        </select>
        <button class="btn sm">预览水印</button>
        <span style="flex: 1"></span>
        <button class="btn sm" @click="wmVisible = true"><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 15.5a3.5 3.5 0 1 0 0-7 3.5 3.5 0 0 0 0 7 M12 2v2 M12 20v2 M2 12h2 M20 12h2 M4.9 4.9l1.4 1.4 M17.7 17.7l1.4 1.4 M19.1 4.9l-1.4 1.4 M6.3 17.7l-1.4 1.4"/></svg> 水印模板管理</button>
        <button class="btn sm"><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M8 4h8a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2z M9 4V2h6v2 M9 10h6 M9 14h6"/></svg> 复制选中图片</button>
        <button class="btn sm"><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M4 20h16 M5 16l10-10 4 4L9 20H5z M13 4l2-2 5 5-2 2"/></svg> 复制英文文案</button>
        <button class="btn sm primary">⤓ 批量下载（zip）</button>
      </div>

      <div class="hint" style="margin: 0 0 8px"><b style="color: var(--dark)">25100-03011</b> · 冷却水泵总成 / Water pump · 3 张</div>
      <div style="display: flex; gap: 14px; flex-wrap: wrap; margin-bottom: 18px">
        <div style="width: 148px">
          <div style="width: 148px; height: 148px; border-radius: var(--radius-lg); background: linear-gradient(135deg, #dbeafe, #93c5fd); display: flex; align-items: center; justify-content: center; font-size: 34px; position: relative; overflow: hidden">
            <svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M3 8h4l2-3h6l2 3h4v12H3z M12 17a4 4 0 1 0 0-8 4 4 0 0 0 0 8"/></svg>
            <div style="position: absolute; right: 6px; top: 6px; width: 18px; height: 18px; border-radius: var(--radius-sm); background: var(--blue); color: #fff; font-size: var(--fs-sm); display: flex; align-items: center; justify-content: center"><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M20 6 9 17l-5-5"/></svg></div>
            <div style="position: absolute; left: 0; right: 0; top: 52px; text-align: center; transform: rotate(-22deg); color: rgba(255, 255, 255, 0.88); font-size: var(--fs-sm); font-weight: 700; text-shadow: 0 1px 2px rgba(15, 23, 42, 0.35)">Hanpei Auto Parts<br />WhatsApp +86 13522862025</div>
          </div>
          <div class="hint" style="margin: 6px 0 0">主图 · <span style="color: var(--yellow)">水印预览</span> · <span style="color: var(--blue); cursor: pointer"><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M8 4h8a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2z M9 4V2h6v2 M9 10h6 M9 14h6"/></svg> 复制</span> · <span style="color: var(--blue); cursor: pointer">原图</span></div>
        </div>
        <div style="width: 148px">
          <div style="width: 148px; height: 148px; border-radius: var(--radius-lg); background: linear-gradient(135deg, #d1fae5, #6ee7b7); display: flex; align-items: center; justify-content: center; font-size: 34px; position: relative; overflow: hidden">
            <svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M3 8h4l2-3h6l2 3h4v12H3z M12 17a4 4 0 1 0 0-8 4 4 0 0 0 0 8"/></svg>
            <div style="position: absolute; right: 6px; top: 6px; width: 18px; height: 18px; border-radius: var(--radius-sm); background: var(--blue); color: #fff; font-size: var(--fs-sm); display: flex; align-items: center; justify-content: center"><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M20 6 9 17l-5-5"/></svg></div>
          </div>
          <div class="hint" style="margin: 6px 0 0">细节图 · <span style="color: var(--blue); cursor: pointer"><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M8 4h8a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2z M9 4V2h6v2 M9 10h6 M9 14h6"/></svg> 复制</span> · <span style="color: var(--blue); cursor: pointer">原图</span></div>
        </div>
        <div style="width: 148px">
          <div style="width: 148px; height: 148px; border-radius: var(--radius-lg); background: linear-gradient(135deg, #fef3c7, #fcd34d); display: flex; align-items: center; justify-content: center; font-size: 34px; position: relative; overflow: hidden">
            <svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M3 8h4l2-3h6l2 3h4v12H3z M12 17a4 4 0 1 0 0-8 4 4 0 0 0 0 8"/></svg>
            <div style="position: absolute; right: 6px; top: 6px; width: 18px; height: 18px; border-radius: var(--radius-sm); background: #fff; border: 1.5px solid var(--line)"></div>
          </div>
          <div class="hint" style="margin: 6px 0 0">包装图 · <span style="color: var(--blue); cursor: pointer"><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M8 4h8a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2z M9 4V2h6v2 M9 10h6 M9 14h6"/></svg> 复制</span> · <span style="color: var(--blue); cursor: pointer">原图</span></div>
        </div>
      </div>

      <div class="hint" style="margin: 0 0 8px"><b style="color: var(--dark)">25212-03980</b> · 发电机皮带 / Generator belt · 2 张 <span class="badge b-gray">本地缓存</span></div>
      <div style="display: flex; gap: 14px; flex-wrap: wrap">
        <div style="width: 148px">
          <div style="width: 148px; height: 148px; border-radius: var(--radius-lg); background: linear-gradient(135deg, #ede9fe, #c4b5fd); display: flex; align-items: center; justify-content: center; font-size: 34px"><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M3 8h4l2-3h6l2 3h4v12H3z M12 17a4 4 0 1 0 0-8 4 4 0 0 0 0 8"/></svg></div>
          <div class="hint" style="margin: 6px 0 0">主图 · 2800×1900 · 1.1MB · <span style="color: var(--blue); cursor: pointer">查看原图</span></div>
        </div>
        <div style="width: 148px">
          <div style="width: 148px; height: 148px; border-radius: var(--radius-lg); background: linear-gradient(135deg, #fce7f3, #f9a8d4); display: flex; align-items: center; justify-content: center; font-size: 34px"><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M3 8h4l2-3h6l2 3h4v12H3z M12 17a4 4 0 1 0 0-8 4 4 0 0 0 0 8"/></svg></div>
          <div class="hint" style="margin: 6px 0 0">细节图 · 2200×1500 · 0.8MB · <span style="color: var(--blue); cursor: pointer">查看原图</span></div>
        </div>
      </div>

      <div class="hint" style="margin-top: 14px">
        水印为<b style="color: var(--dark)">非破坏性</b>：只在预览/复制/导出的副本上实时合成，素材库原图永不修改 · "<svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M8 4h8a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2z M9 4V2h6v2 M9 10h6 M9 14h6"/></svg> 复制"把带水印图片写入剪贴板，直接粘贴进 Facebook 发帖框/聊天软件（系统剪贴板一次一张，多图发帖建议逐张复制粘贴，或批量下载 zip 后上传）· "复制英文文案"一键复制<b style="color: var(--dark)">全英文</b>发帖文案（例：25100-03011 Water pump · SAR 30.25 · MOQ 20 pcs · WhatsApp +86 13522862025）· 导出尺寸预设：FB 方图 1080×1080 / 横图 1200×630 · zip 命名 {OE号}_{序号}.jpg
      </div>
    </div>
    <div class="foot-note">汽配外贸 ERP</div>

    <!-- 水印模板管理（真实数据） -->
    <div v-if="wmVisible" class="modal-mask" @click.self="wmVisible = false">
      <div class="modal-box">
        <div style="display: flex; align-items: center; margin-bottom: 12px">
          <h3 style="margin: 0; font-size: var(--fs-lg)">水印模板管理</h3>
          <button class="btn sm" style="margin-left: auto" @click="wmVisible = false"><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M18 6 6 18 M6 6l12 12"/></svg> 关闭</button>
        </div>
        <table class="table">
          <thead><tr><th>模板名称</th><th>水印内容</th><th>位置</th><th>透明度</th><th>范围</th><th>操作</th></tr></thead>
          <tbody>
            <tr v-for="t in wmTemplates" :key="t.id">
              <td>{{ t.name }}</td>
              <td>{{ t.content_text || 'Logo' }}</td>
              <td>{{ posText(t.position) }}</td>
              <td>{{ t.opacity }}%</td>
              <td><span class="badge" :class="t.owner_name ? 'b-gray' : 'b-blue'">{{ t.owner_name ? '个人模板' : '公司模板' }}</span></td>
              <td>
                <span style="color: var(--blue); cursor: pointer" @click="editWm(t)">编辑</span> ·
                <span style="color: var(--red); cursor: pointer" @click="delWm(t)">删除</span>
              </td>
            </tr>
          </tbody>
        </table>
        <div class="form-row" style="margin-top: 10px">
          <div class="field"><label>模板名称</label><input v-model="wmForm.name" placeholder="如 Facebook 通用" /></div>
          <div class="field" style="flex: 2"><label>水印文字</label><input v-model="wmForm.content_text" placeholder="Hanpei Auto Parts · WhatsApp +86 …" /></div>
        </div>
        <div class="form-row" style="margin-top: 8px">
          <div class="field">
            <label>位置</label>
            <select v-model="wmForm.position">
              <option value="TILED">平铺斜排</option><option value="BOTTOM_RIGHT">右下角</option>
              <option value="CENTER">居中</option><option value="BAR">底部横条</option>
            </select>
          </div>
          <div class="field"><label>透明度 %</label><input v-model.number="wmForm.opacity" type="number" min="10" max="100" /></div>
          <div class="field"><label>字号</label><input v-model.number="wmForm.font_size" type="number" /></div>
          <div class="field">
            <label>范围</label>
            <select v-model="wmForm.owner_name"><option value="">公司模板（全员）</option><option value="我">个人模板</option></select>
          </div>
        </div>
        <div style="display: flex; gap: var(--space-2); margin-top: 12px; align-items: center;">
          <button class="btn primary" @click="saveWm">{{ wmForm.id ? '保存修改' : '＋ 新建模板' }}</button>
          <button class="btn" @click="resetWm">清空表单</button>
          <div class="hint" style="margin: 0; flex: 1; min-width: 220px;">模板只影响预览/复制/导出的副本（非破坏性），素材库原图永不修改；公司模板仅管理员可改</div>
        </div>
      </div>
    </div>

    <!-- 发帖记录 -->
    <div class="card" style="margin-top: 12px">
      <h3><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M4 20h16 M5 16l10-10 4 4L9 20H5z M13 4l2-2 5 5-2 2"/></svg> 发帖记录 <span class="more" @click="postVisible = true">＋ 登记发帖</span></h3>
      <table class="table" v-if="posts.length">
        <thead><tr><th>渠道</th><th>内容</th><th>帖子链接</th><th>图片/型号</th><th>发布人</th><th>时间</th></tr></thead>
        <tbody>
          <tr v-for="p in paged(posts, 'pg.posts')" :key="p.id">
            <td><span class="badge b-blue">{{ p.channel }}</span></td>
            <td>{{ p.content }}</td>
            <td><a v-if="p.post_url" :href="p.post_url" target="_blank" style="color: var(--blue)">{{ p.post_url.slice(0, 30) }}…</a><span v-else>—</span></td>
            <td>{{ p.image_refs || '—' }}</td>
            <td>{{ p.user_name }}</td>
            <td>{{ (p.posted_at || '').slice(5, 10) }}</td>
          </tr>
        </tbody>
      </table>
      <div v-else class="hint" style="margin: 0">暂无发帖记录</div>
      <Pager :total="posts.length" :page="pg.posts" :size="10" @update:page="pg.posts = $event" />
      <div class="hint">发帖登记后，线索/询盘按帖子标识归因（渠道分析报表数据源）——素材出图 <svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12h14 M13 6l6 6-6 6"/></svg> 发帖 <svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12h14 M13 6l6 6-6 6"/></svg> 线索 <svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12h14 M13 6l6 6-6 6"/></svg> 成单全链路闭环</div>
    </div>

    <!-- 登记发帖 -->
    <div v-if="postVisible" class="modal-mask" @click.self="postVisible = false">
      <div class="modal-box" style="width: 480px">
        <div style="display: flex; align-items: center; margin-bottom: 12px">
          <h3 style="margin: 0; font-size: var(--fs-lg)">登记发帖</h3>
          <button class="btn sm" style="margin-left: auto" @click="postVisible = false"><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M18 6 6 18 M6 6l12 12"/></svg> 关闭</button>
        </div>
        <div class="form-row">
          <div class="field">
            <label>渠道</label>
            <select v-model="postForm.channel"><option>FACEBOOK</option><option>WHATSAPP_STATUS</option><option>INSTAGRAM</option></select>
          </div>
          <div class="field"><label>帖子链接</label><input v-model="postForm.post_url" placeholder="https://facebook.com/…" /></div>
        </div>
        <div class="field" style="margin-top: 10px"><label>内容（可用复制的英文文案）</label><input v-model="postForm.content" /></div>
        <div class="field" style="margin-top: 10px"><label>图片/型号（逗号分隔）</label><input v-model="postForm.image_refs" placeholder="25100-03011, 22441-03050" /></div>
        <div style="display: flex; gap: var(--space-2); margin-top: 14px; justify-content: flex-end">
          <button class="btn" @click="postVisible = false">取消</button>
          <button class="btn primary" @click="savePost">登记</button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { onMounted, reactive, ref } from 'vue'

const pg = reactive({})
function paged(list, key, size = 10) {
  const arr = Array.isArray(list) ? list : []
  if (!pg[key]) pg[key] = 1
  return arr.slice((pg[key] - 1) * size, pg[key] * size)
}

import api from '../api'
import { confirmBox, toast } from '../ui'

const wmVisible = ref(false)
const postVisible = ref(false)
const wmTemplates = ref([])
const posts = ref([])
const wmForm = reactive({ id: null, name: '', content_text: '', position: 'TILED', opacity: 85, font_size: 12, owner_name: '' })
const postForm = reactive({ channel: 'FACEBOOK', post_url: '', content: '', image_refs: '' })

const posText = (p) => ({ TILED: '平铺斜排', BOTTOM_RIGHT: '右下角', CENTER: '居中', BAR: '底部横条' }[p] || p)

async function loadAssets() {
  try {
    const [tpls, ps] = await Promise.all([api.assetTemplates(), api.assetPosts()])
    wmTemplates.value = tpls
    posts.value = ps
  } catch (e) {
    toast(e.message)
  }
}
function editWm(t) {
  Object.assign(wmForm, t)
}
function resetWm() {
  Object.assign(wmForm, { id: null, name: '', content_text: '', position: 'TILED', opacity: 85, font_size: 12, owner_name: '' })
}
async function saveWm() {
  if (!wmForm.name) return toast('请填写模板名称')
  try {
    if (wmForm.id) await api.assetUpdateTemplate(wmForm.id, { ...wmForm })
    else await api.assetCreateTemplate({ ...wmForm })
    toast('模板已保存')
    resetWm()
    loadAssets()
  } catch (e) {
    toast(e.message)
  }
}
async function delWm(t) {
  if (!(await confirmBox(`删除模板「${t.name}」？`))) return
  await api.assetDeleteTemplate(t.id)
  toast('已删除')
  loadAssets()
}
async function savePost() {
  if (!postForm.content && !postForm.post_url) return toast('请填写内容或链接')
  try {
    await api.assetCreatePost({ ...postForm })
    toast('发帖已登记')
    postVisible.value = false
    loadAssets()
  } catch (e) {
    toast(e.message)
  }
}
onMounted(loadAssets)
</script>
