<template>
  <div>
    <div class="page-head">
      <h2>CRM 线索与客户</h2>
      <div class="actions">
        <button class="btn" :class="{ primary: tab === 'customers' }" @click="setTab('customers')">客户</button>
        <button class="btn" :class="{ primary: tab === 'leads' }" @click="setTab('leads')">线索</button>
        <button class="btn" :class="{ primary: tab === 'pipeline' }" @click="setTab('pipeline')">商机管道</button>
        <button class="btn" @click="$refs.aliInput.click()"><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3v12 M7 10l5 5 5-5 M4 20h16"/></svg> 阿里询盘导入</button>
        <button class="btn" @click="$refs.custInput.click()"><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3v12 M7 10l5 5 5-5 M4 20h16"/></svg> 导入客户</button>
        <button class="btn" @click="dlTemplate('customers')">模板</button>
        <button class="btn primary" @click="leadVisible = true">＋ 新建线索</button>
        <input ref="custInput" type="file" accept=".xlsx,.xlsm" style="display: none" @change="importCustomers" />
        <input ref="aliInput" type="file" accept=".xlsx,.xlsm" style="display: none" @change="importAli" />
      </div>
    </div>

    <!-- 客户 -->
    <div v-if="tab === 'customers'">
      <div class="card" style="margin-bottom: 12px">
        <div class="form-row">
          <div class="field" style="flex: 2">
            <label>搜索客户（名称 / 国家 / WhatsApp · 输入即搜）</label>
            <input v-model="kw" placeholder="输入即搜" @input="debounceCustomers" />
          </div>
        </div>
      </div>
      <div class="card fill">
        <table class="table">
          <thead>
            <tr><th>客户</th><th>国家/城市</th><th>WhatsApp/电话</th><th>归属业务员</th><th class="num">联系人</th><th class="num">跟进</th><th class="num">报价</th><th>最近跟进</th><th>操作</th></tr>
          </thead>
          <tbody>
            <tr v-for="c in customersPg" :key="c.id">
              <td>
                <b style="color: var(--blue); cursor: pointer" @click="openDetail(c.id)">{{ c.name }}</b>
                <div v-if="c.name_ar" style="font-size: var(--fs-sm); color: var(--gray)">{{ c.name_ar }}</div>
              </td>
              <td>{{ c.country }}{{ c.city ? ' · ' + c.city : '' }}</td>
              <td>{{ c.whatsapp || c.phone || '—' }}</td>
              <td><span class="badge" :class="c.owner_name ? 'b-blue' : 'b-gray'">{{ c.owner_name || '未分配' }}</span></td>
              <td class="num">{{ c.contact_count }}</td>
              <td class="num">{{ c.follow_count }}</td>
              <td class="num">{{ c.quote_count }}</td>
              <td>{{ c.last_follow || '—' }}</td>
              <td>
                <span style="color: var(--blue); cursor: pointer" @click="openDetail(c.id)">详情</span>
                · <span style="color: var(--blue); cursor: pointer" @click="transfer(c)">交接</span>
              </td>
            </tr>
          </tbody>
        </table>
        <Pager :total="customers.length" :page="cPage" :size="10" @update:page="cPage = $event" />
        <div class="hint">一键交接：客户转给其他业务员，跟进记录、报价历史全保留（人走资料留）</div>
      </div>
    </div>

    <!-- 线索 -->
    <div v-if="tab === 'leads'">
      <div class="card fill">
        <h3>
          线索池
          <span class="more">
            <span v-for="s in ['', 'NEW', 'CONTACTED', 'QUOTED']" :key="s" class="tag-pill" :style="leadStatus === s ? '' : 'opacity:.5;cursor:pointer'" @click="leadStatus = s; loadLeads()">
              {{ s || '全部' }}
            </span>
          </span>
        </h3>
        <table class="table">
          <thead>
            <tr><th>联系人</th><th>渠道</th><th>WhatsApp/电话</th><th>国家</th><th>意向产品</th><th>归属</th><th>状态</th><th>录入时间</th><th>操作</th></tr>
          </thead>
          <tbody>
            <tr v-for="l in leadsPg" :key="l.id">
              <td><b>{{ l.contact_name || '—' }}</b></td>
              <td><span class="badge b-gray">{{ channelText(l.channel) }}</span><div v-if="l.channel_ref" style="font-size:var(--fs-sm);color:var(--muted)">{{ l.channel_ref }}</div></td>
              <td>{{ l.whatsapp || l.phone || '—' }}</td>
              <td>{{ l.country || '—' }}</td>
              <td>{{ l.interest_products || '—' }}</td>
              <td>{{ l.owner_name || '—' }}</td>
              <td><span class="badge" :class="leadCls(l.status)">{{ leadText(l.status) }}</span></td>
              <td>{{ (l.created_at || '').slice(5, 10) }}</td>
              <td>
                <span v-if="l.status !== 'CONVERTED'" style="color: var(--blue); cursor: pointer" @click="convertLead(l)">转客户</span>
                <span v-else style="color: var(--muted)">已转化</span>
              </td>
            </tr>
          </tbody>
        </table>
        <Pager :total="leads.length" :page="lPage" :size="10" @update:page="lPage = $event" />
        <div class="hint">线索来源：Facebook 帖子/广告、WhatsApp、展会、阿里、转介绍 · 转客户后自动带出渠道来源（渠道分析报表数据源）</div>
      </div>
    </div>

    <!-- 商机管道 -->
    <div v-if="tab === 'pipeline'">
      <div class="grid g2">
        <div>
          <div class="card" style="margin-bottom: 12px">
            <h3><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M3 17l6-6 4 4 8-8 M15 7h6v6"/></svg> 商机漏斗</h3>
            <div class="funnel">
              <div class="fr"><div class="lbl">询价</div><div class="track"><div class="fill" :style="{ width: fw(1) }">{{ ov.funnel.inquiry }}</div></div></div>
              <div class="fr"><div class="lbl">已报价</div><div class="track"><div class="fill" :style="{ width: fw(2) }">{{ ov.funnel.quoted }}</div></div></div>
              <div class="fr"><div class="lbl">谈价中</div><div class="track"><div class="fill" :style="{ width: fw(3) }">{{ ov.funnel.talking }}</div></div></div>
              <div class="fr"><div class="lbl">成单</div><div class="track"><div class="fill" :style="{ width: fw(4), background: 'var(--green)' }">{{ ov.funnel.won }}</div></div></div>
            </div>
            <div class="hint">数据实时来自报价/订单</div>
          </div>
          <div class="card">
            <h3><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18 M12 17a5 5 0 1 0 0-10 5 5 0 0 0 0 10 M12 13a1 1 0 1 0 0-2 1 1 0 0 0 0 2"/></svg> 线索转化</h3>
            <div class="plan-item"><div class="pct">{{ leadTotal }}</div><div class="info"><div class="t">线索总数</div><div class="s">全部渠道累计</div></div></div>
            <div class="plan-item"><div class="pct" style="background:var(--green-bg);color:var(--green)">{{ ov.lead_stats.CONVERTED || 0 }}</div><div class="info"><div class="t">已转化客户</div><div class="s">线索 <svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12h14 M13 6l6 6-6 6"/></svg> 客户</div></div></div>
            <div class="plan-item"><div class="pct" style="background:var(--yellow-bg);color:var(--yellow)">{{ (ov.lead_stats.NEW || 0) + (ov.lead_stats.CONTACTED || 0) }}</div><div class="info"><div class="t">跟进中</div><div class="s">新线索 + 已联系</div></div></div>
          </div>
        </div>
        <div class="card">
          <h3><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M18 8a6 6 0 1 0-12 0c0 7-3 7-3 9h18c0-2-3-2-3-9 M10 21h4"/></svg> 跟进待办（到期）</h3>
          <div v-if="!ov.followup_todos.length" class="hint" style="margin:0">暂无到期跟进</div>
          <div v-for="t in ov.followup_todos" :key="t.id" class="todo">
            <div class="ic" style="background:var(--yellow-bg);color:var(--yellow)"><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M4 5h16v16H4z M4 9h16 M8 3v4 M16 3v4"/></svg></div>
            <div class="txt"><b>{{ t.content }}</b><div class="s">下次跟进：{{ t.next_follow_at }} · {{ t.user_name }}</div></div>
            <div class="go" @click="t.customer_id && openDetail(t.customer_id)">查看 <svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12h14 M13 6l6 6-6 6"/></svg></div>
          </div>
        </div>
      </div>
    </div>

    <div class="foot-note">汽配外贸 ERP</div>

    <!-- 客户详情 -->
    <div v-if="detailVisible && detail" class="modal-mask" @click.self="detailVisible = false">
      <div class="modal-box" style="width: 720px; max-height: 86vh; overflow: auto">
        <div style="display: flex; align-items: center; margin-bottom: 12px">
          <h3 style="margin: 0; font-size: var(--fs-lg)">{{ detail.customer.name }}</h3>
          <span v-if="detail.customer.name_ar" style="margin-left: 8px; color: var(--gray)">{{ detail.customer.name_ar }}</span>
          <button class="btn sm" style="margin-left: auto" @click="detailVisible = false"><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M18 6 6 18 M6 6l12 12"/></svg> 关闭</button>
        </div>
        <div class="qt-strip" style="margin-bottom: 12px">
          <b>资料</b>：{{ detail.customer.country }}{{ detail.customer.city ? ' · ' + detail.customer.city : '' }} ·
          {{ detail.customer.address || '—' }}<br />
          WhatsApp {{ detail.customer.whatsapp || '—' }} · Tel {{ detail.customer.phone || '—' }} ·
          {{ detail.customer.email || '—' }}<br />
          归属业务员：<b>{{ detail.customer.owner_name || '未分配' }}</b> ·
          币种 {{ detail.customer.currency }} · 付款政策 {{ detail.customer.payment_policy === 'NEW_DEPOSIT' ? '新客定金' : '老客代收' }} ·
          信用额度 <input v-model.number="detail.customer.credit_limit" type="number" style="width: 84px; border: 1px solid var(--line); border-radius: var(--radius-sm); padding: 2px 6px" />
          · 账期 <input v-model.number="detail.customer.credit_days" type="number" min="0" style="width: 56px; border: 1px solid var(--line); border-radius: var(--radius-sm); padding: 2px 6px" /> 天
          <button class="btn sm" @click="saveCustCredit">保存</button>
        </div>

        <h3 style="margin: 10px 0 8px; font-size: var(--fs-md)"><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18 M12 8v5 M12 16h.01"/></svg> 客户 360 时间线（跟进 / 邮件 / 订单 / 收款）</h3>
        <div v-if="timeline.length" style="max-height: 220px; overflow: auto; margin-bottom: 10px">
          <div v-for="(e, i) in timeline" :key="i" style="display: flex; gap: 10px; padding: 5px 0; border-bottom: 1px dashed #EEF2F7">
            <span class="badge" :class="tlCls(e.type)" style="flex: 0 0 auto">{{ tlText(e.type) }}</span>
            <div style="flex: 1">
              <div style="font-size: var(--fs-sm)"><b>{{ e.title }}</b><span v-if="e.user" style="color: var(--muted); font-size: var(--fs-sm)"> · {{ e.user }}</span></div>
              <div v-if="e.detail" style="font-size: var(--fs-sm); color: var(--muted)">{{ e.detail }}</div>
            </div>
            <div style="font-size: var(--fs-sm); color: var(--muted); flex: 0 0 auto">{{ (e.time || '').slice(5, 16).replace('T', ' ') }}</div>
          </div>
        </div>
        <div v-else class="hint" style="margin: 0 0 10px">暂无动态</div>

        <h3 style="margin: 10px 0 8px; font-size: var(--fs-md)">联系人（{{ detail.contacts.length }}）<span class="more" @click="contactVisible = true">＋ 添加</span></h3>
        <table class="table" v-if="detail.contacts.length">
          <thead><tr><th>姓名</th><th>职位</th><th>电话</th><th>WhatsApp</th><th>邮箱</th><th></th></tr></thead>
          <tbody>
            <tr v-for="x in detail.contacts" :key="x.id">
              <td>{{ x.name }} <span v-if="x.is_primary" class="badge b-blue">主</span></td>
              <td>{{ x.title || '—' }}</td>
              <td>{{ x.phone || '—' }}</td>
              <td>{{ x.whatsapp || '—' }}</td>
              <td>{{ x.email || '—' }}</td>
              <td><span style="color:var(--red);cursor:pointer" @click="delContact(x)">删除</span></td>
            </tr>
          </tbody>
        </table>
        <div v-else class="hint" style="margin: 0 0 10px">暂无联系人</div>

        <h3 style="margin: 10px 0 8px; font-size: var(--fs-md)"><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M4 4h16v12H4z M4 16v5h16v-5 M8 8h8 M8 12h8"/></svg> 邮件往来 <span class="more"><button class="btn sm" @click="openPortal('create')"><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M15 7a4 4 0 1 1-3.5 6L3 21v-3l2-2v-2l2-2h2l1.5-1.5A4 4 0 0 1 15 7"/></svg> 门户账号</button> <button class="btn sm" @click="openPortal('reset')"><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M20 11a8 8 0 1 0-2.3 6.3 M20 4v7h-7"/></svg> 重置密码</button> <button class="btn sm" @click="openMail"><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18 M12 8v5 M12 16h.01"/></svg> 发邮件</button></span></h3>
        <table class="table" v-if="detail.mails?.length" style="margin-bottom: 10px">
          <thead><tr><th>方向</th><th>主题</th><th>对方</th><th>时间</th></tr></thead>
          <tbody>
            <tr v-for="m in detail.mails" :key="m.id">
              <td><span class="badge" :class="m.direction === 'OUT' ? 'b-blue' : 'b-green'">{{ m.direction === 'OUT' ? '发出' : '收到' }}</span></td>
              <td>{{ m.subject }}</td>
              <td>{{ m.direction === 'OUT' ? m.to_addr : m.from_addr }}</td>
              <td>{{ (m.created_at || '').slice(5, 16).replace('T', ' ') }}</td>
            </tr>
          </tbody>
        </table>
        <div v-else class="hint" style="margin: 0 0 10px">暂无邮件（系统管理配置邮箱后可收发归档）</div>

        <h3 style="margin: 10px 0 8px; font-size: var(--fs-md)">跟进记录 <span class="more" @click="followVisible = true">＋ 记跟进</span></h3>
        <div v-if="!detail.followups.length" class="hint" style="margin: 0 0 10px">暂无跟进</div>
        <div v-for="f in detail.followups" :key="f.id" class="tl-item">
          <div class="when">{{ f.created_at.slice(5, 10) }}</div>
          <div class="what"><b>{{ ftypeText(f.ftype) }}</b> · {{ f.content }}<span v-if="f.next_follow_at" style="color:var(--yellow)">（下次跟进 {{ f.next_follow_at }}）</span></div>
        </div>

        <h3 style="margin: 12px 0 8px; font-size: var(--fs-md)">报价历史（{{ detail.quotes.length }}）</h3>
        <table class="table" v-if="detail.quotes.length">
          <thead><tr><th>报价单号</th><th class="num">金额</th><th>状态</th><th>日期</th><th></th></tr></thead>
          <tbody>
            <tr v-for="q in detail.quotes" :key="q.id">
              <td style="color:var(--blue);cursor:pointer" @click="$router.push('/quotes/' + q.id)">{{ q.quote_no }}</td>
              <td class="num">{{ q.currency }} {{ Number(q.total).toLocaleString() }}</td>
              <td>{{ q.status }}</td>
              <td>{{ q.created_at.slice(5, 10) }}</td>
              <td><span style="color:var(--blue);cursor:pointer" @click="$router.push('/quotes/' + q.id)">查看</span></td>
            </tr>
          </tbody>
        </table>
        <div v-else class="hint" style="margin: 0">暂无报价</div>
      </div>
    </div>

    <!-- 新建线索 -->
    <div v-if="leadVisible" class="modal-mask" @click.self="leadVisible = false">
      <div class="modal-box" style="width: 520px">
        <div style="display: flex; align-items: center; margin-bottom: 12px">
          <h3 style="margin: 0; font-size: var(--fs-lg)">新建线索</h3>
          <button class="btn sm" style="margin-left: auto" @click="leadVisible = false"><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M18 6 6 18 M6 6l12 12"/></svg> 关闭</button>
        </div>
        <div class="form-row">
          <div class="field"><label>联系人</label><input v-model="leadForm.contact_name" /></div>
          <div class="field"><label>国家</label><input v-model="leadForm.country" /></div>
          <div class="field"><label>Facebook</label><input v-model="leadForm.facebook" placeholder="facebook.com/…" /></div>
        </div>
        <div class="form-row" style="margin-top: 10px">
          <div class="field">
            <label>客户类型</label>
            <select v-model="leadForm.customer_type">
              <option value="WHOLESALE">批发商</option><option value="RETAIL">零售商</option>
              <option value="REPAIR">维修厂</option><option value="TRADE">贸易商</option>
              <option value="SHOP">门店</option><option value="UNKNOWN">未知</option>
            </select>
          </div>
          <div class="field"><label>WhatsApp</label><input v-model="leadForm.whatsapp" /></div>
          <div class="field"><label>电话</label><input v-model="leadForm.phone" /></div>
        </div>
        <div class="form-row" style="margin-top: 10px">
          <div class="field">
            <label>渠道</label>
            <select v-model="leadForm.channel">
              <option value="FB_POST">Facebook 帖子</option><option value="FB_AD">Facebook 广告</option>
              <option value="WHATSAPP">WhatsApp</option><option value="EXHIBITION">展会</option>
              <option value="ALIBABA">阿里</option><option value="REFERRAL">转介绍</option><option value="MANUAL">手工录入</option>
            </select>
          </div>
          <div class="field"><label>渠道标识（帖子/广告）</label><input v-model="leadForm.channel_ref" placeholder="如 Hyundai 发动机件促销" /></div>
        </div>
        <div class="field" style="margin-top: 10px"><label>意向产品</label><input v-model="leadForm.interest_products" placeholder="型号/品类，逗号分隔" /></div>
        <div class="field" style="margin-top: 10px"><label>备注</label><input v-model="leadForm.note" /></div>
        <div style="display: flex; gap: var(--space-2); margin-top: 14px; justify-content: flex-end">
          <button class="btn" @click="leadVisible = false">取消</button>
          <button class="btn primary" @click="saveLead">创建线索</button>
        </div>
      </div>
    </div>

    <!-- 发邮件 -->
    <div v-if="mailVisible" class="modal-mask" @click.self="mailVisible = false">
      <div class="modal-box" style="width: 520px">
        <div style="display: flex; align-items: center; margin-bottom: 12px">
          <h3 style="margin: 0; font-size: var(--fs-lg)">发邮件</h3>
          <button class="btn sm" style="margin-left: auto" @click="mailVisible = false"><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M18 6 6 18 M6 6l12 12"/></svg> 关闭</button>
        </div>
        <div class="form-row">
          <div class="field"><label>收件人</label><input v-model="mailForm.to" /></div>
          <div class="field"><label>抄送</label><input v-model="mailForm.cc" /></div>
        </div>
        <div class="field" style="margin-top: 10px"><label>主题</label><input v-model="mailForm.subject" /></div>
        <div class="field" style="margin-top: 10px"><label>正文</label><textarea v-model="mailForm.body" class="tpl" style="height: 140px"></textarea></div>
        <div style="display: flex; gap: var(--space-2); margin-top: 14px; justify-content: flex-end">
          <button class="btn" @click="mailVisible = false">取消</button>
          <button class="btn primary" @click="doSendMail">发送并归档</button>
        </div>
      </div>
    </div>

    <!-- 门户账号（开通/重置密码） -->
    <div v-if="portalVisible" class="modal-mask" @click.self="portalVisible = false">
      <div class="modal-box" style="width: 460px">
        <div style="display: flex; align-items: center; margin-bottom: 12px">
          <h3 style="margin: 0; font-size: var(--fs-lg)"><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M15 7a4 4 0 1 1-3.5 6L3 21v-3l2-2v-2l2-2h2l1.5-1.5A4 4 0 0 1 15 7"/></svg>{{ portalMode === 'create' ? '开通门户账号' : '重置门户密码' }}</h3>
          <button class="btn sm" style="margin-left: auto" @click="portalVisible = false"><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M18 6 6 18 M6 6l12 12"/></svg> 关闭</button>
        </div>
        <div class="field"><label>登录名</label><input v-model="portalForm.username" :placeholder="portalMode === 'create' ? '留空自动生成（cust + 编号）' : '留空保持原登录名不变'" /></div>
        <div class="form-row" style="margin-top: 10px">
          <div class="field"><label>密码</label><input v-model="portalForm.password" type="text" placeholder="直接设置（≥ 4 位）" /></div>
          <div class="field"><label>确认密码</label><input v-model="portalForm.password2" type="text" placeholder="再输一次" /></div>
        </div>
        <div class="hint" style="margin-top: 8px">客户登录 {{ location }}/portal 可自助查单、下载单据与对账 · 登录信息可一键复制发给客户</div>
        <div style="display: flex; gap: var(--space-2); margin-top: 14px; justify-content: flex-end">
          <button class="btn" @click="portalVisible = false">取消</button>
          <button class="btn primary" @click="doPortal">{{ portalMode === 'create' ? '开通账号' : '重置密码' }}</button>
        </div>
      </div>
    </div>

    <!-- 添加联系人 -->
    <div v-if="contactVisible" class="modal-mask" @click.self="contactVisible = false">
      <div class="modal-box" style="width: 440px">
        <div style="display: flex; align-items: center; margin-bottom: 12px">
          <h3 style="margin: 0; font-size: var(--fs-lg)">添加联系人</h3>
          <button class="btn sm" style="margin-left: auto" @click="contactVisible = false"><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M18 6 6 18 M6 6l12 12"/></svg> 关闭</button>
        </div>
        <div class="form-row">
          <div class="field"><label>姓名</label><input v-model="ctForm.name" /></div>
          <div class="field"><label>职位</label><input v-model="ctForm.title" /></div>
        </div>
        <div class="form-row" style="margin-top: 10px">
          <div class="field"><label>电话</label><input v-model="ctForm.phone" /></div>
          <div class="field"><label>WhatsApp</label><input v-model="ctForm.whatsapp" /></div>
        </div>
        <div class="field" style="margin-top: 10px"><label>邮箱</label><input v-model="ctForm.email" /></div>
        <div style="display: flex; gap: var(--space-2); margin-top: 14px; justify-content: flex-end">
          <button class="btn" @click="contactVisible = false">取消</button>
          <button class="btn primary" @click="saveContact">保存</button>
        </div>
      </div>
    </div>

    <!-- 记跟进 -->
    <div v-if="followVisible" class="modal-mask" @click.self="followVisible = false">
      <div class="modal-box" style="width: 440px">
        <div style="display: flex; align-items: center; margin-bottom: 12px">
          <h3 style="margin: 0; font-size: var(--fs-lg)">记跟进</h3>
          <button class="btn sm" style="margin-left: auto" @click="followVisible = false"><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M18 6 6 18 M6 6l12 12"/></svg> 关闭</button>
        </div>
        <div class="form-row">
          <div class="field">
            <label>方式</label>
            <select v-model="fuForm.ftype">
              <option value="WHATSAPP">WhatsApp</option><option value="CALL">电话</option>
              <option value="EMAIL">邮件</option><option value="MEETING">拜访/其他</option>
            </select>
          </div>
          <div class="field"><label>下次跟进日期</label><input v-model="fuForm.next_follow_at" type="date" /></div>
        </div>
        <div class="field" style="margin-top: 10px"><label>内容</label><input v-model="fuForm.content" placeholder="如：客户确认型号，等定金" /></div>
        <div style="display: flex; gap: var(--space-2); margin-top: 14px; justify-content: flex-end">
          <button class="btn" @click="followVisible = false">取消</button>
          <button class="btn primary" @click="saveFollow">保存</button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import api from '../api'
import { confirmBox, toast } from '../ui'

const router = useRouter()
const tab = ref('customers')
const kw = ref('')
const customers = ref([])
const leads = ref([])
const leadStatus = ref('')
const ov = ref({ funnel: { inquiry: 0, quoted: 0, talking: 0, won: 0 }, lead_stats: {}, followup_todos: [] })
const detail = ref(null)
const timeline = ref([])
const cPage = ref(1)
const lPage = ref(1)
const customersPg = computed(() => customers.value.slice((cPage.value - 1) * 10, cPage.value * 10))
const leadsPg = computed(() => leads.value.slice((lPage.value - 1) * 10, lPage.value * 10))
const tlText = (t) => ({ FOLLOW: '跟进', MAIL: '邮件', ORDER: '订单', PAYMENT: '收款' }[t] || t)
const tlCls = (t) => ({ FOLLOW: 'b-blue', MAIL: 'b-gray', ORDER: 'b-green', PAYMENT: 'b-yellow' }[t] || 'b-gray')
const detailVisible = ref(false)
const leadVisible = ref(false)
const contactVisible = ref(false)
const mailVisible = ref(false)
const mailForm = reactive({ to: '', cc: '', subject: '', body: '' })
const followVisible = ref(false)
const leadForm = reactive({ contact_name: '', country: '', whatsapp: '', phone: '', facebook: '', customer_type: 'WHOLESALE', channel: 'WHATSAPP', channel_ref: '', interest_products: '', note: '' })
const ctForm = reactive({ name: '', title: '', phone: '', whatsapp: '', email: '' })
const fuForm = reactive({ ftype: 'WHATSAPP', content: '', next_follow_at: '' })

const leadTotal = computed(() => Object.values(ov.value.lead_stats || {}).reduce((s, n) => s + n, 0))
const channelText = (c) => ({ FB_POST: 'FB 帖子', FB_AD: 'FB 广告', WHATSAPP: 'WhatsApp', EXHIBITION: '展会', ALIBABA: '阿里', REFERRAL: '转介绍', MANUAL: '手工' }[c] || c)
const leadText = (s) => ({ NEW: '新线索', CONTACTED: '已联系', QUOTED: '已报价', CONVERTED: '已转化', LOST: '已流失' }[s] || s)
const leadCls = (s) => ({ NEW: 'b-blue', CONTACTED: 'b-yellow', QUOTED: 'b-blue', CONVERTED: 'b-green', LOST: 'b-gray' }[s] || 'b-gray')
const ftypeText = (t) => ({ WHATSAPP: 'WhatsApp', CALL: '电话', EMAIL: '邮件', MEETING: '拜访/其他' }[t] || t)
function fw(step) {
  const f = ov.value.funnel
  const mx = Math.max(f.inquiry, 1)
  const v = [f.inquiry, f.quoted, f.talking, f.won][step - 1]
  return `${Math.max(6, Math.round((v / mx) * 100))}%`
}

async function loadCustomers() {
  customers.value = await api.crmCustomers(kw.value)
}
let t1 = null
function debounceCustomers() {
  clearTimeout(t1)
  t1 = setTimeout(loadCustomers, 300)
}
async function loadLeads() {
  leads.value = await api.crmLeads(leadStatus.value)
}
async function loadOverview() {
  ov.value = await api.crmOverview()
}
async function setTab(t) {
  tab.value = t
  if (t === 'customers') loadCustomers()
  if (t === 'leads') loadLeads()
  if (t === 'pipeline') loadOverview()
}
async function openDetail(id) {
  detail.value = await api.crmCustomerDetail(id)
  detailVisible.value = true
  api.crmTimeline(id).then((r) => (timeline.value = r.events)).catch(() => (timeline.value = []))
}
function openMail() {
  mailForm.to = detail.value?.customer?.email || ''
  mailForm.cc = ''
  mailForm.subject = ''
  mailForm.body = ''
  mailVisible.value = true
}
const portalVisible = ref(false)
async function saveCustCredit() {
  try {
    await api.customerUpdate(detail.value.customer.id, {
      credit_limit: detail.value.customer.credit_limit,
      credit_days: detail.value.customer.credit_days
    })
    toast('信用额度与账期已保存（账期用于应收账龄起算）')
  } catch (e) {
    toast(e.message)
  }
}
const portalMode = ref('create')
const portalForm = reactive({ username: '', password: '', password2: '' })
const location = window.location.origin
function openPortal(mode = 'create') {
  portalMode.value = mode
  const c = detail.value.customer
  portalForm.username = mode === 'create' ? (c.email || '').split('@')[0] || `cust${c.id}` : ''
  portalForm.password = ''
  portalForm.password2 = ''
  portalVisible.value = true
}
async function doPortal() {
  const c = detail.value.customer
  if (!portalForm.password || portalForm.password.length < 4) return toast('密码至少 4 位')
  if (portalForm.password !== portalForm.password2) return toast('两次密码不一致')
  try {
    const r = await api.portalCreate(c.id, {
      username: portalForm.username.trim() || undefined,
      password: portalForm.password
    })
    await navigator.clipboard.writeText(`Portal: ${location}/portal\nUsername: ${r.username}\nPassword: ${r.password}`)
    portalVisible.value = false
    toast(`${portalMode.value === 'create' ? '已开通' : '已重置'}：${r.username}，登录信息已复制，发给客户即可`)
  } catch (e) {
    toast(e.message)
  }
}
async function doSendMail() {
  if (!mailForm.to) return toast('请填写收件人')
  try {
    await api.mailSend({ ...mailForm, customer_id: detail.value.customer.id })
    toast('邮件已发送并归档')
    mailVisible.value = false
    detail.value = await api.crmCustomerDetail(detail.value.customer.id)
  } catch (e) {
    toast(e.message)
  }
}
async function transfer(c) {
  const name = window.prompt(`将客户「${c.name}」交接给（输入业务员姓名）：`, c.owner_name || '')
  if (name === null || name === c.owner_name) return
  try {
    await api.crmTransfer(c.id, { owner_name: name })
    toast(`已交接给 ${name || '（未分配）'}，历史记录保留`)
    loadCustomers()
  } catch (e) {
    toast(e.message)
  }
}
async function saveLead() {
  if (!leadForm.contact_name && !leadForm.whatsapp) return toast('请填写联系人或 WhatsApp')
  try {
    await api.crmCreateLead({ ...leadForm })
    toast('线索已创建')
    leadVisible.value = false
    loadLeads()
    loadOverview()
  } catch (e) {
    toast(e.message)
  }
}
async function convertLead(l) {
  if (!(await confirmBox(`将线索「${l.contact_name}」转为客户？`))) return
  try {
    const r = await api.crmConvertLead(l.id)
    toast(`已转客户：${r.name}`)
    loadLeads()
    loadCustomers()
  } catch (e) {
    toast(e.message)
  }
}
async function saveContact() {
  if (!ctForm.name) return toast('请填写姓名')
  try {
    await api.crmAddContact(detail.value.customer.id, { ...ctForm })
    toast('联系人已添加')
    contactVisible.value = false
    openDetail(detail.value.customer.id)
  } catch (e) {
    toast(e.message)
  }
}
async function delContact(x) {
  if (!(await confirmBox(`删除联系人 ${x.name}？`))) return
  await api.crmDeleteContact(x.id)
  openDetail(detail.value.customer.id)
}
async function saveFollow() {
  if (!fuForm.content) return toast('请填写跟进内容')
  try {
    await api.crmAddFollowup(detail.value.customer.id, { ...fuForm })
    toast('跟进已记录')
    followVisible.value = false
    openDetail(detail.value.customer.id)
  } catch (e) {
    toast(e.message)
  }
}
onMounted(loadCustomers)

async function importCustomers(e) {
  const f = e.target.files?.[0]
  if (!f) return
  try {
    const r = await api.importCustomers(f)
    toast(`客户导入完成：新增 ${r.created} 家，跳过 ${r.skipped} 行`)
    loadCustomers()
  } catch (err) {
    toast(err.message)
  } finally {
    e.target.value = ''
  }
}
async function importAli(e) {
  const f = e.target.files?.[0]
  if (!f) return
  try {
    const r = await api.growthAliImport(f)
    toast(`阿里询盘导入完成：${r.created} 条线索`)
    loadLeads()
  } catch (err) {
    toast(err.message)
  } finally {
    e.target.value = ''
  }
}
async function dlTemplate(kind) {
  try {
    const blob = await api.importTemplate(kind)
    const a = document.createElement('a')
    a.href = URL.createObjectURL(blob)
    a.download = `导入模板_${kind}.xlsx`
    a.click()
  } catch (e) {
    toast(e.message)
  }
}
</script>
