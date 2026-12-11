<template>
  <div>
    <div class="page-head">
      <h2>系统管理</h2>
      <div class="actions">
        <button class="btn primary" @click="saveSettings">保存参数</button>
      </div>
    </div>

    <div class="grid g2">
      <div class="card">
        <h3>用户管理 <span class="more" @click="userVisible = true">＋ 新增用户</span></h3>
        <table class="table">
          <thead><tr><th>账号</th><th>姓名</th><th>角色</th><th>状态</th><th>操作</th></tr></thead>
          <tbody>
            <tr v-for="u in usersPg" :key="u.id">
              <td>{{ u.username }}</td>
              <td>{{ u.name || '—' }}</td>
              <td><span class="badge b-blue">{{ u.role }}</span></td>
              <td><span class="badge" :class="u.status === 'ACTIVE' ? 'b-green' : 'b-red'">{{ u.status === 'ACTIVE' ? '启用' : '停用' }}</span></td>
              <td>
                <span style="color: var(--blue); cursor: pointer" @click="resetPwd(u)">重置密码</span>
                ·
                <span style="color: var(--blue); cursor: pointer" @click="toggle(u)">{{ u.status === 'ACTIVE' ? '停用' : '启用' }}</span>
              </td>
            </tr>
          </tbody>
        </table>
          <Pager :total="users.length" :page="pgU" :size="10" @update:page="pgU = $event" />
        <div class="hint">角色：业务员 / 采购 / 财务 / 跟单 / 管理员 · 权限细化（数据隔离/字段脱敏）随 CRM 批次启用</div>
      </div>

      <div class="card">
        <h3>系统参数</h3>
        <div class="field" style="margin-bottom: 10px">
          <label>提成比例（按最终回款计提）</label>
          <input v-model="settings.commission_rate" type="number" step="0.001" />
        </div>
        <div class="field" style="margin-bottom: 10px">
          <label>付款审批额度（超过此金额需审批）</label>
          <input v-model="settings.approve_limit" type="number" />
        </div>
        <div class="field" style="margin-bottom: 10px">
          <label>公司抬头（单据 SELLER 区）</label>
          <input v-model="settings.company_name" />
        </div>
        <div class="form-row">
          <div class="field"><label>电话</label><input v-model="settings.company_tel" /></div>
          <div class="field"><label>邮箱</label><input v-model="settings.company_email" /></div>
        </div>
        <div class="form-row" style="margin-top: 10px">
          <div class="field"><label>折扣审批阈值 %（超过进审批）</label><input v-model="settings.discount_approve_pct" type="number" /></div>
          <div class="field"><label>催定金（下单 N 天）</label><input v-model="settings.remind_days_deposit" type="number" /></div>
          <div class="field"><label>催代收（出运 N 天）</label><input v-model="settings.remind_days_collection" type="number" /></div>
          <div class="field"><label>报价回访（发出 N 天）</label><input v-model="settings.remind_days_quote" type="number" /></div>
        </div>
        <div style="display: flex; gap: var(--space-2); margin-top: 10px; align-items: center">
          <button class="btn" @click="runReminders">⏰ 立即执行催办检查</button>
          <div class="hint" style="margin: 0">催办任务每小时自动运行（站内 + 飞书），同一天同一提醒只发一次</div>
        </div>
        <div class="field" style="margin-bottom: 10px">
          <label>公司抬头（阿语，阿拉伯语报价单用）</label>
          <input v-model="settings.company_name_ar" placeholder="بكين هانبي للتجارة الدولية" />
        </div>

        <div class="field" style="margin-bottom: 10px">
          <label>OCR 服务（图片询价单识别用，可选；PDF 询价单无需 OCR）</label>
          <div class="form-row">
            <input v-model="settings.ocr_api_url" placeholder="OCR API 地址" />
            <input v-model="settings.ocr_api_key" placeholder="API Key" />
          </div>
        </div>

        <!-- 电子签章 -->
        <div style="display: flex; gap: 14px; align-items: center; margin: 12px 0">
          <div>
            <div style="font-size: var(--fs-sm); color: var(--muted); margin-bottom: 6px">电子签章（自动盖在报价单/PI/装箱单右下角）</div>
            <div style="display: flex; gap: 10px; align-items: center">
              <img v-if="sealUrl" :src="sealUrl" style="width: 72px; height: 72px; object-fit: contain; border: 1px solid var(--line); border-radius: var(--radius-md)" />
              <div v-else style="width: 72px; height: 72px; border: 1px dashed var(--line); border-radius: var(--radius-md); display: flex; align-items: center; justify-content: center; color: var(--muted); font-size: var(--fs-sm)">未上传</div>
              <button class="btn sm" @click="$refs.sealInput.click()">上传签章图</button>
              <input ref="sealInput" type="file" accept="image/png,image/jpeg" style="display: none" @change="uploadSeal" />
              <label style="font-size: var(--fs-sm); color: var(--muted); display: flex; align-items: center; gap: var(--space-1)">
                <input type="checkbox" v-model="settings.seal_enabled" true-value="1" false-value="0" /> 启用盖章
              </label>
            </div>
          </div>
        </div>

        <div class="field" style="margin-bottom: 10px">
          <label>飞书推送 Webhook（机器人地址，配置后关键事件自动推送）</label>
          <input v-model="settings.feishu_webhook_url" placeholder="https://open.feishu.cn/open-apis/bot/v2/hook/…" />
        </div>
        <div style="margin-top: 14px; padding-top: 12px; border-top: 1px solid var(--line)">
          <div style="font-size: var(--fs-md); margin-bottom: 10px">单证模板配置（留空＝沿用出厂版式）</div>
          <div class="form-row">
            <div class="field"><label>公司地址（单据抬头第二行）</label><input v-model="settings.company_address" /></div>
            <div class="field"><label>公司网址</label><input v-model="settings.company_website" /></div>
            <div class="field"><label>报价单标题</label><input v-model="settings.doc_quote_title" /></div>
            <div class="field"><label>报价单副标题</label><input v-model="settings.doc_quote_subtitle" /></div>
          </div>
          <div class="form-row" style="margin-top: 8px">
            <div class="field"><label>默认付款条款（无分期时）</label><input v-model="settings.doc_payment_default" /></div>
            <div class="field"><label>阿语报价单默认条款</label><input v-model="settings.doc_terms_default" /></div>
          </div>
          <div class="field" style="margin-top: 8px"><label>报价单页脚（可用 {valid_until} 占位有效期）</label><input v-model="settings.doc_footer_note_en" /></div>
          <div class="field" style="margin-top: 8px"><label>阿语报价单页脚</label><input v-model="settings.doc_footer_note_ar" /></div>
          <div class="field" style="margin-top: 8px"><label>装箱单页脚</label><input v-model="settings.doc_pl_footer_note" /></div>
          <div class="hint">修改后点「保存参数」立即生效；商业发票 / 门户 PI 的标题由调用方指定，不受此处影响。</div>
        </div>
        <div class="hint">参数即时生效：提成比例进入提成报表、审批额度进入付款审批流、公司抬头与单证文案进入报价单/PI/装箱单、飞书 Webhook 用于审批/收款/新订单提醒</div>
      </div>
    </div>

    <div class="card" style="margin-top: 12px">
      <h3>
        <svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M4 4h16v12H4z M4 16v5h16v-5 M8 8h8 M8 12h8"/></svg> 邮箱配置（邮件收发归档）
        <span class="more">
          <button class="btn sm" @click="testMail"><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M9 3v6 M15 3v6 M7 9h10v3a5 5 0 0 1-10 0z M12 17v4"/></svg> 测试连接</button>
          <button class="btn sm" @click="syncMail"><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3v12 M7 10l5 5 5-5 M4 20h16"/></svg> 同步收件箱</button>
          <button class="btn sm primary" @click="saveMail">保存邮箱配置</button>
        </span>
      </h3>
      <div class="form-row">
        <div class="field"><label>发件地址（From）</label><input v-model="mailCfg.mail_from" placeholder="sales@hanpei.com" /></div>
        <div class="field"><label>SMTP 服务器</label><input v-model="mailCfg.smtp_host" placeholder="smtp.example.com" /></div>
        <div class="field"><label>端口</label><input v-model="mailCfg.smtp_port" placeholder="465" /></div>
        <div class="field">
          <label>加密</label>
          <select v-model="mailCfg.smtp_ssl"><option value="1">SSL</option><option value="0">STARTTLS</option></select>
        </div>
      </div>
      <div class="form-row" style="margin-top: 10px">
        <div class="field"><label>账号</label><input v-model="mailCfg.smtp_user" /></div>
        <div class="field"><label>密码/授权码</label><input v-model="mailCfg.smtp_password" type="password" placeholder="留空不修改" /></div>
        <div class="field"><label>IMAP 服务器</label><input v-model="mailCfg.imap_host" placeholder="imap.example.com" /></div>
        <div class="field"><label>IMAP 端口</label><input v-model="mailCfg.imap_port" placeholder="993" /></div>
      </div>
      <div class="field" style="margin-top: 10px"><label>邮件签名（自动附在发出的邮件后）</label><input v-model="mailCfg.mail_signature" placeholder="Best Regards, Hanpei Auto Parts · WhatsApp +86 13522862025" /></div>
      <div class="hint">发邮件在 CRM 客户详情里；收件箱同步后按发件人自动挂到对应客户，陌生询盘可在 CRM 转线索</div>
    </div>

    <div class="grid g2" style="margin-top: 12px; align-items: start">
      <div class="card">
        <h3><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3a9 9 0 1 0 0 18h1.5a2 2 0 0 0 1.5-3.3 2 2 0 0 1 1.5-3.2H19a2 2 0 0 0 2-2 9 9 0 0 0-9-6.5 M7.5 11h.01 M10 7.5h.01 M14.5 7.5h.01 M17 11h.01"/></svg> 品牌设置（左上角） <span class="more"><button class="btn sm primary" @click="saveBrand">保存</button></span></h3>
        <div class="form-row">
          <div class="field"><label>系统名称</label><input v-model="brandForm.brand_name" placeholder="Hanpei ERP" /></div>
          <div class="field"><label>副标题</label><input v-model="brandForm.brand_sub" placeholder="汽配外贸管理系统" /></div>
        </div>
        <div style="display: flex; gap: var(--space-3); align-items: center; margin-top: 10px">
          <img v-if="brandPreview" :src="brandPreview" style="width: 52px; height: 52px; border-radius: var(--radius-lg); object-fit: contain; border: 1px solid var(--line)" />
          <div v-else style="width: 52px; height: 52px; border: 1px dashed var(--line); border-radius: var(--radius-lg); display: flex; align-items: center; justify-content: center; color: var(--muted); font-size: var(--fs-sm)">LOGO</div>
          <button class="btn sm" @click="$refs.logoInput.click()">上传 LOGO</button>
          <input ref="logoInput" type="file" accept="image/*" style="display: none" @change="pickLogo" />
          <div class="hint" style="margin: 0">名称与 LOGO 实时应用于左上角品牌区与登录页</div>
        </div>
      </div>

      <div class="card">
        <h3><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18 M12 8v5 M12 16h.01"/></svg> 角色权限 <span class="more"><button class="btn sm primary" @click="savePerms">保存权限</button></span></h3>
        <table class="table">
          <thead><tr><th>角色</th><th>查看成本/利润</th><th>查看全部数据</th></tr></thead>
          <tbody>
            <tr v-for="role in ['管理员', '财务', '业务员', '跟单']" :key="role">
              <td><b>{{ role }}</b></td>
              <td><input type="checkbox" v-model="permForm[role].see_cost" :disabled="role === '管理员'" /></td>
              <td><input type="checkbox" v-model="permForm[role].see_all" :disabled="role === '管理员'" /></td>
            </tr>
          </tbody>
        </table>
        <div class="hint">默认：业务员两项关闭（只见自己且脱敏），财务/跟单两项开启；保存即生效（管理员始终全权限）</div>
      </div>
    </div>

    <div class="card" style="margin-top: 12px">
      <h3>
        操作日志与通知
        <span class="more"><button class="btn sm" @click="testNotify"><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M18 8a6 6 0 1 0-12 0c0 7-3 7-3 9h18c0-2-3-2-3-9 M10 21h4"/></svg> 测试推送</button></span>
      </h3>
      <div class="grid g2">
        <div>
          <div class="table-scroll-sm">
          <table class="table">
            <thead><tr><th>时间</th><th>操作人</th><th>动作</th><th>对象</th><th>详情</th></tr></thead>
            <tbody>
              <tr v-for="a in auditsPg" :key="a.id">
                <td>{{ a.created_at.slice(5, 16).replace('T', ' ') }}</td>
                <td>{{ a.user_name }}</td>
                <td><span class="badge b-blue">{{ a.action }}</span></td>
                <td>{{ a.ref_type }} {{ a.ref_id }}</td>
                <td>{{ a.detail || '—' }}</td>
              </tr>
            </tbody>
          </table>
          </div>
          <Pager :total="audits.length" :page="pgA" :size="10" @update:page="pgA = $event" />
          <div class="hint">关键操作全留痕：改价/审批/删除/参数/状态变更（可查可导出）</div>
        </div>
        <div>
          <div class="table-scroll-sm">
          <div v-if="!notes.length" class="hint" style="margin: 0">暂无通知</div>
          <div v-for="n in notesPg" :key="n.id" class="todo">
            <div class="ic" :style="n.channel === 'FEISHU' ? 'background:var(--green-bg);color:var(--green)' : 'background:var(--blue-light);color:var(--blue)'"><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M18 8a6 6 0 1 0-12 0c0 7-3 7-3 9h18c0-2-3-2-3-9 M10 21h4"/></svg></div>
            <div class="txt"><b>{{ n.title }}</b><div class="s">{{ n.content }} · {{ n.created_at.slice(5, 16).replace('T', ' ') }}</div></div>
          </div>
          </div>
          <Pager :total="notes.length" :page="pgN" :size="10" @update:page="pgN = $event" />
          <div class="hint">站内消息 + 飞书推送双通道；配置 Webhook 后测试推送可验证连通性</div>
        </div>
      </div>
    </div>

    <div class="card" style="margin-top: 12px">
      <h3>
        <svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M5 3h12l2 2v16H5z M8 3v6h8V3 M8 21v-7h8v7"/></svg> 数据备份
        <span class="more">
          <button class="btn sm primary" @click="doBackup">立即备份</button>
        </span>
      </h3>
      <table class="table" v-if="backups.length">
        <thead><tr><th>备份文件</th><th>大小</th><th>时间</th><th>操作</th></tr></thead>
        <tbody>
          <tr v-for="b in backups" :key="b.file">
            <td style="font-family: Consolas, monospace">{{ b.file }}</td>
            <td>{{ (b.size / 1024 / 1024).toFixed(2) }} MB</td>
            <td>{{ b.time }}</td>
            <td><span style="color: var(--blue); cursor: pointer" @click="downloadBackup(b.file)">⤓ 下载</span></td>
          </tr>
        </tbody>
      </table>
      <div v-else class="hint" style="margin: 0">暂无备份记录，点「立即备份」生成</div>
      <div class="hint">生产环境（PostgreSQL）使用 deploy/backup.sh 计划任务；此处备份 SQLite 数据文件，建议每周下载存档</div>
    </div>

    <div class="foot-note">汽配外贸 ERP</div>

    <!-- 新增用户 -->
    <div v-if="userVisible" class="modal-mask" @click.self="userVisible = false">
      <div class="modal-box" style="width: 420px">
        <div style="display: flex; align-items: center; margin-bottom: 12px">
          <h3 style="margin: 0; font-size: var(--fs-lg)">新增用户</h3>
          <button class="btn sm" style="margin-left: auto" @click="userVisible = false"><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M18 6 6 18 M6 6l12 12"/></svg> 关闭</button>
        </div>
        <div class="form-row">
          <div class="field"><label>账号</label><input v-model="uForm.username" /></div>
          <div class="field"><label>姓名</label><input v-model="uForm.name" /></div>
        </div>
        <div class="form-row" style="margin-top: 10px">
          <div class="field">
            <label>角色</label>
            <select v-model="uForm.role"><option>业务员</option><option>采购</option><option>财务</option><option>跟单</option><option>管理员</option></select>
          </div>
          <div class="field"><label>初始密码</label><input v-model="uForm.password" placeholder="默认 123456" /></div>
        </div>
        <div style="display: flex; gap: var(--space-2); margin-top: 14px; justify-content: flex-end">
          <button class="btn" @click="userVisible = false">取消</button>
          <button class="btn primary" @click="saveUser">创建</button>
        </div>
      </div>
    </div>

    <div class="card" style="margin-top: 12px">
      <h3><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M3 7a2 2 0 0 1 2-2h13v14H5a2 2 0 0 1-2-2z M16 11h4v4h-4a2 2 0 0 1 0-4"/></svg> 客户规则价 <span class="more">报价取价：规则价 &gt; 历史价 &gt; 标准价</span></h3>
      <div class="form-row">
        <div class="field"><label>规则名称</label><input v-model="ruleForm.name" placeholder="如：Alnoor 水泵协议价" /></div>
        <div class="field"><label>客户（留空＝所有客户）</label>
          <select v-model="ruleForm.customer_id">
            <option value="">所有客户</option>
            <option v-for="c in customers" :key="c.id" :value="c.id">{{ c.name }}</option>
          </select>
        </div>
        <div class="field"><label>OE 号（留空＝不限）</label><input v-model="ruleForm.oe" placeholder="25100-03011" /></div>
      </div>
      <div class="form-row" style="margin-top: 8px">
        <div class="field"><label>数量下限</label><input v-model.number="ruleForm.min_qty" type="number" /></div>
        <div class="field"><label>数量上限（0＝不限）</label><input v-model.number="ruleForm.max_qty" type="number" /></div>
        <div class="field"><label>币种（留空＝不限）</label><input v-model="ruleForm.currency" placeholder="USD / SAR" /></div>
        <div class="field"><label>协议单价</label><input v-model.number="ruleForm.price" type="number" step="0.01" /></div>
        <div class="field"><label>优先级</label><input v-model.number="ruleForm.priority" type="number" /></div>
      </div>
      <div class="form-row" style="margin-top: 8px">
        <div class="field"><label>生效日（可选）</label><input v-model="ruleForm.valid_from" type="date" /></div>
        <div class="field"><label>失效日（可选）</label><input v-model="ruleForm.valid_to" type="date" /></div>
        <div class="field"><label>备注</label><input v-model="ruleForm.note" /></div>
        <div class="field" style="display: flex; align-items: flex-end"><button class="btn primary" @click="addPriceRule">＋ 新增规则</button></div>
      </div>
      <table class="table" style="margin-top: 12px">
        <thead><tr><th>名称</th><th>客户</th><th>OE</th><th>数量区间</th><th>币种</th><th class="num">单价</th><th class="num">优先级</th><th>状态</th><th></th></tr></thead>
        <tbody>
          <tr v-for="r in priceRules" :key="r.id">
            <td>{{ r.name }}</td>
            <td>{{ customerName(r.customer_id) }}</td>
            <td style="font-family: Consolas, monospace">{{ r.oe_norm || '不限' }}</td>
            <td>{{ r.min_qty || 0 }} ~ {{ r.max_qty || '不限' }}</td>
            <td>{{ r.currency || '不限' }}</td>
            <td class="num">{{ Number(r.price).toFixed(2) }}</td>
            <td class="num">{{ r.priority }}</td>
            <td><span class="badge" :class="r.status === 'ACTIVE' ? 'b-blue' : ''">{{ r.status === 'ACTIVE' ? '启用' : '停用' }}</span></td>
            <td>
              <span style="cursor: pointer" @click="togglePriceRule(r)">切换</span> ·
              <span style="cursor: pointer" @click="deletePriceRule(r)">删除</span>
            </td>
          </tr>
        </tbody>
      </table>
      <div class="hint">客户专属规则优先于全局规则，同层级按优先级倒序；跨币种规则只展示、不自动套用到报价。</div>
    </div>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import api from '../api'
import { confirmBox, toast } from '../ui'

const users = ref([])
const audits = ref([])
const notes = ref([])
const backups = ref([])
const pgU = ref(1)
const pgA = ref(1)
const pgN = ref(1)
const usersPg = computed(() => users.value.slice((pgU.value - 1) * 10, pgU.value * 10))
const auditsPg = computed(() => audits.value.slice((pgA.value - 1) * 10, pgA.value * 10))
const notesPg = computed(() => notes.value.slice((pgN.value - 1) * 10, pgN.value * 10))

// 品牌设置
const brandForm = reactive({ brand_name: 'Hanpei ERP', brand_sub: '汽配外贸管理系统' })
const brandPreview = ref('')
let brandFile = null
function pickLogo(e) {
  brandFile = e.target.files?.[0] || null
  if (brandFile) brandPreview.value = URL.createObjectURL(brandFile)
}
async function saveBrand() {
  try {
    const form = new FormData()
    form.append('brand_name', brandForm.brand_name)
    form.append('brand_sub', brandForm.brand_sub)
    if (brandFile) form.append('file', brandFile)
    await api.sysSetBrand(form)
    toast('品牌已保存，左上角即时生效')
  } catch (e) {
    toast(e.message)
  }
}

// 角色权限
const ROLES = ['管理员', '财务', '业务员', '跟单']
const permForm = reactive({
  管理员: { see_cost: true, see_all: true },
  财务: { see_cost: true, see_all: true },
  业务员: { see_cost: false, see_all: false },
  跟单: { see_cost: true, see_all: true }
})
async function savePerms() {
  try {
    const data = {}
    for (const r of ROLES) data[r] = { ...permForm[r] }
    await api.sysSaveSettings({ role_permissions: JSON.stringify(data) })
    toast('角色权限已保存（即时生效）')
  } catch (e) {
    toast(e.message)
  }
}
const sealUrl = ref('')
const mailCfg = ref({ mail_from: '', smtp_host: '', smtp_port: '465', smtp_ssl: '1', smtp_user: '', smtp_password: '', imap_host: '', imap_port: '993', mail_signature: '' })

async function loadSeal() {
  try {
    const blob = await api.sealFile()
    sealUrl.value = URL.createObjectURL(blob)
  } catch {
    sealUrl.value = ''
  }
}
async function uploadSeal(e) {
  const f = e.target.files?.[0]
  if (!f) return
  try {
    await api.sealUpload(f)
    toast('签章已上传并启用')
    loadSeal()
  } catch (err) {
    toast(err.message)
  } finally {
    e.target.value = ''
  }
}
const settings = ref({ commission_rate: '0.015', approve_limit: '5000', company_name: '', company_tel: '', company_email: '', feishu_webhook_url: '' })
const priceRules = ref([])
const customers = ref([])
const ruleForm = reactive({ name: '', customer_id: '', oe: '', min_qty: 0, max_qty: 0, currency: '', price: 0, priority: 0, valid_from: '', valid_to: '', note: '' })
const userVisible = ref(false)
const uForm = reactive({ username: '', name: '', role: '业务员', password: '' })

async function load() {
  try {
    const [us, st, au, nt, mc] = await Promise.all([api.sysUsers(), api.sysSettings(), api.sysAudit(), api.sysNotifications(), api.mailConfig()])
    users.value = us
    settings.value = st
    audits.value = au
    notes.value = nt
    mailCfg.value = mc
    loadSeal()
    loadPriceRules()
    api.listCustomers().then((r) => (customers.value = r || [])).catch(() => {})
    api.sysBackups().then((r) => (backups.value = r)).catch(() => {})
    // 品牌与权限回填
    try {
      const b = await api.sysBrand()
      brandForm.brand_name = b.brand_name
      brandForm.brand_sub = b.brand_sub
      if (b.has_logo) brandPreview.value = URL.createObjectURL(await api.sysBrandLogo())
    } catch { /* 默认 */ }
    try {
      const perms = JSON.parse(settings.value.role_permissions || '{}')
      for (const r of ROLES) if (perms[r]) Object.assign(permForm[r], perms[r])
    } catch { /* 默认 */ }
  } catch (e) {
    toast(e.message)
  }
}
async function doBackup() {
  try {
    const r = await api.sysBackup()
    toast(`备份完成：${r.file}`)
    backups.value = await api.sysBackups()
  } catch (e) {
    toast(e.message)
  }
}
async function downloadBackup(name) {
  try {
    const blob = await api.sysBackupDownload(name)
    const a = document.createElement('a')
    a.href = URL.createObjectURL(blob)
    a.download = name
    a.click()
  } catch (e) {
    toast(e.message)
  }
}
async function saveMail() {
  try {
    mailCfg.value = await api.mailSaveConfig({ ...mailCfg.value })
    toast('邮箱配置已保存')
  } catch (e) {
    toast(e.message)
  }
}
async function testMail() {
  try {
    const r = await api.mailTest()
    toast(`SMTP：${r.smtp} ｜ IMAP：${r.imap}`)
  } catch (e) {
    toast(e.message)
  }
}
async function syncMail() {
  try {
    const r = await api.mailSync()
    toast(r.synced ? `同步完成：新收 ${r.synced} 封` : '同步完成：没有新邮件')
  } catch (e) {
    toast(e.message)
  }
}
async function testNotify() {
  try {
    const r = await api.sysTestNotify()
    toast(r.feishu_configured ? '已发送：站内 + 飞书均推送' : '已发送站内消息（尚未配置飞书 Webhook）')
    load()
  } catch (e) {
    toast(e.message)
  }
}
async function runReminders() {
  try {
    const r = await api.sysRunReminders()
    toast(r.sent.length ? `催办完成：发出 ${r.sent.length} 条提醒` : '催办检查完成：暂无需要提醒的单据')
    load()
  } catch (e) {
    toast(e.message)
  }
}
async function saveUser() {
  if (!uForm.username) return toast('请填写账号')
  try {
    await api.sysCreateUser({ ...uForm })
    toast('用户已创建')
    userVisible.value = false
    load()
  } catch (e) {
    toast(e.message)
  }
}
async function resetPwd(u) {
  const pwd = window.prompt(`重置 ${u.username} 的密码为：`, '123456')
  if (!pwd) return
  await api.sysResetPassword(u.id, { password: pwd })
  toast('密码已重置')
}
async function toggle(u) {
  if (!(await confirmBox(`确认${u.status === 'ACTIVE' ? '停用' : '启用'}用户 ${u.username}？`))) return
  await api.sysToggleUser(u.id)
  load()
}
async function saveSettings() {
  try {
    await api.sysSaveSettings(settings.value)
    toast('参数已保存并生效')
  } catch (e) {
    toast(e.message)
  }
}
function customerName(id) {
  if (!id) return '所有客户'
  const c = customers.value.find((x) => x.id === id)
  return c ? c.name : `#${id}`
}
async function loadPriceRules() {
  try { priceRules.value = await api.listPriceRules() } catch { /* 静默 */ }
}
async function addPriceRule() {
  if (!ruleForm.name || !ruleForm.price) { toast('请填写规则名称与协议单价'); return }
  try {
    await api.createPriceRule({ ...ruleForm })
    Object.assign(ruleForm, { name: '', oe: '', price: 0, priority: 0, note: '' })
    await loadPriceRules()
    toast('客户规则价已新增')
  } catch (e) { toast(e.message) }
}
async function togglePriceRule(r) {
  try { await api.togglePriceRule(r.id); await loadPriceRules() } catch (e) { toast(e.message) }
}
async function deletePriceRule(r) {
  if (!(await confirmBox(`删除规则「${r.name}」？`))) return
  try { await api.deletePriceRule(r.id); await loadPriceRules() } catch (e) { toast(e.message) }
}
onMounted(load)
</script>
