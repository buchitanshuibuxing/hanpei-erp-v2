<template>
  <div>
    <div class="page-head">
      <h2>获客 · 客户信息采集</h2>
      <div class="actions">
        <button class="btn" :class="{ primary: tab === 'capture' }" @click="setTab('capture')"><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M3 5h18v14H3z M8 10a2 2 0 1 0 0-4 2 2 0 0 0 0 4 M5 17c0-2 1.5-3 3-3s3 1 3 3 M14 8h5 M14 12h5"/></svg> 客户采集</button>
        <button class="btn" :class="{ primary: tab === 'directory' }" @click="setTab('directory')"><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M16 20v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2 M9 10a4 4 0 1 0 0-8 4 4 0 0 0 0 8 M22 20v-2a4 4 0 0 0-3-3.9 M16 2.1a4 4 0 0 1 0 7.8"/></svg> 客户名录</button>
        <button class="btn" :class="{ primary: tab === 'auto' }" @click="setTab('auto')"><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M5 8h14a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-8a2 2 0 0 1 2-2 M12 8V4 M10 4h4 M8 13h.01 M16 13h.01 M9 17h6"/></svg> 自动采集</button>
        <button class="btn" :class="{ primary: tab === 'customs' }" @click="setTab('customs')">海关数据</button>
        <button class="btn" :class="{ primary: tab === 'whatsapp' }" @click="setTab('whatsapp')">WhatsApp 工具箱</button>
        <button class="btn" :class="{ primary: tab === 'stats' }" @click="setTab('stats')">归因统计</button>
      </div>
    </div>

    <!-- 客户采集（核心） -->
    <div v-if="tab === 'capture'">
      <div class="card" style="margin-bottom: 12px">
        <h3>
          <svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M5 8h14a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-8a2 2 0 0 1 2-2 M12 8V4 M10 4h4 M8 13h.01 M16 13h.01 M9 17h6"/></svg> 智能粘贴解析（推荐） <span class="more">FB 评论区 / WhatsApp 群 / 签名 / 名片 —— 整段粘贴，自动拆解建档</span>
        </h3>
        <textarea v-model="smartText" class="tpl" style="height: 120px" placeholder="Mohammed +966 50 123 4567 wholesale water pump dealer&#10;Name: Ali, WhatsApp +971501112223, facebook.com/ali.parts, 需要刹车片和滤清器&#10;Gulf Auto Parts LLC +965 9988 7766 interested in 25100-03011"></textarea>
        <div style="display: flex; gap: var(--space-2); margin-top: 10px; align-items: center">
          <button class="btn primary" @click="parseSmart"><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M11 19a8 8 0 1 0 0-16 8 8 0 0 0 0 16 M21 21l-4.3-4.3"/></svg> 解析</button>
          <button class="btn" @click="$refs.waInput.click()"><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M7 2h10a2 2 0 0 1 2 2v16a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2 M10 18h4"/></svg> 上传 WhatsApp 导出（.txt）</button>
          <button class="btn" @click="$refs.mapsCsvInput.click()"><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M3 6l6-2 6 2 6-2v14l-6 2-6-2-6 2z M9 4v14 M15 6v14"/></svg> 导入 Maps 采集结果（CSV）</button>
          <button class="btn" @click="smartText = ''">清空</button>
          <input ref="waInput" type="file" accept=".txt" style="display: none" @change="importWhatsapp" />
          <input ref="mapsCsvInput" type="file" accept=".csv,.xlsx" style="display: none" @change="importMapsCsv" />
          <span v-if="parseEngine === 'llm'" class="badge b-green">AI 语义解析</span>
          <span v-else class="badge b-gray">规则解析</span>
        </div>
        <template v-if="previewRows.length">
          <table class="table" style="font-size: var(--fs-sm); margin-top: 10px">
            <thead><tr><th>姓名/公司</th><th>WhatsApp</th><th>Facebook</th><th>类型</th><th>国家</th><th>意向产品</th></tr></thead>
            <tbody>
              <tr v-for="(r, i) in previewRows" :key="i">
                <td><b>{{ r.contact_name }}</b><div style="color: var(--muted); font-size: var(--fs-sm)">{{ r.company }}</div></td>
                <td style="color: var(--green)">{{ r.whatsapp || '—' }}</td>
                <td style="color: var(--blue)">{{ r.facebook || '—' }}</td>
                <td><span class="badge" :class="typeCls(r.customer_type)">{{ typeText(r.customer_type) }}</span></td>
                <td>{{ r.country || '—' }}</td>
                <td>{{ r.interest_products || '—' }}</td>
              </tr>
            </tbody>
          </table>
          <button class="btn primary" style="margin-top: 10px" @click="savePreview"><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M5 3h12l2 2v16H5z M8 3v6h8V3 M8 21v-7h8v7"/></svg> 一键保存 {{ previewRows.length }} 条到客户名录</button>
        </template>
        <div class="hint">自动识别：WhatsApp/Facebook 号码、批发商/零售商/维修厂关键词、意向产品（品类词 + OE 号）、按国际区号猜国家</div>
      </div>

      <div class="grid g2" style="align-items: start">
        <div class="card">
          <h3><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M3 5h18v14H3z M8 10a2 2 0 1 0 0-4 2 2 0 0 0 0 4 M5 17c0-2 1.5-3 3-3s3 1 3 3 M14 8h5 M14 12h5"/></svg> 采集客户画像 <span class="more">WhatsApp / Facebook / 是否批发商 / 意向产品</span></h3>
          <div class="form-row">
            <div class="field"><label>联系人</label><input v-model="cap.contact_name" placeholder="Mohammed" /></div>
            <div class="field"><label>公司 / 店名</label><input v-model="cap.company" placeholder="Al-Noor Auto Parts" /></div>
          </div>
          <div class="form-row" style="margin-top: 10px">
            <div class="field"><label>WhatsApp 号</label><input v-model="cap.whatsapp" placeholder="+966 5x xxx xxxx" /></div>
            <div class="field"><label>Facebook（主页/账号）</label><input v-model="cap.facebook" placeholder="facebook.com/…" /></div>
          </div>
          <div class="form-row" style="margin-top: 10px">
            <div class="field">
              <label>客户类型</label>
              <select v-model="cap.customer_type">
                <option value="WHOLESALE">批发商</option>
                <option value="RETAIL">零售商</option>
                <option value="REPAIR">维修厂</option>
                <option value="TRADE">贸易商</option>
                <option value="SHOP">门店</option>
                <option value="UNKNOWN">未知</option>
              </select>
            </div>
            <div class="field"><label>国家</label><input v-model="cap.country" placeholder="Saudi Arabia" /></div>
            <div class="field">
              <label>来源渠道</label>
              <select v-model="cap.channel">
                <option value="FB_POST">Facebook 帖子</option>
                <option value="FB_AD">Facebook 广告</option>
                <option value="WHATSAPP">WhatsApp</option>
                <option value="EXHIBITION">展会</option>
                <option value="ALIBABA">阿里</option>
                <option value="CUSTOMS">海关数据</option>
                <option value="MAP">地图采集</option>
                <option value="REFERRAL">转介绍</option>
                <option value="MANUAL">其他</option>
              </select>
            </div>
          </div>
          <div class="field" style="margin-top: 10px">
            <label>意向产品（OE 号/品类，逗号分隔）</label>
            <input v-model="cap.interest_products" placeholder="25100-03011 水泵, 刹车片" />
          </div>
          <div class="field" style="margin-top: 10px"><label>备注（规模/采购习惯/对接人）</label><input v-model="cap.note" /></div>
          <div style="display: flex; gap: var(--space-2); margin-top: 12px">
            <button class="btn primary" @click="saveCap"><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M5 3h12l2 2v16H5z M8 3v6h8V3 M8 21v-7h8v7"/></svg> 保存客户信息</button>
            <button class="btn" @click="resetCap">清空</button>
          </div>
          <div class="hint">存入「客户名录」持续跟进；成交后在 CRM 一键转正式客户</div>
        </div>

        <div class="card">
          <h3><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M8 4h8a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2z M9 4V2h6v2 M9 10h6 M9 14h6"/></svg> 批量采集（粘贴多行）</h3>
          <div class="hint" style="margin-bottom: 8px">
            每行一个客户，字段用逗号分隔：<b>姓名, WhatsApp, Facebook, 类型, 意向产品</b><br />
            类型填：批发商 / 零售商 / 维修厂 / 贸易商 / 门店（可省略）
          </div>
          <textarea v-model="batchText" class="tpl" style="height: 200px" placeholder="Mohammed, +966500001, facebook.com/mo, 批发商, 水泵 刹车片&#10;Ali, +971500002, , 零售商, 滤清器"></textarea>
          <div style="display: flex; gap: var(--space-2); margin-top: 10px">
            <button class="btn primary" @click="saveBatch">批量保存</button>
            <button class="btn" @click="batchText = ''">清空</button>
          </div>
          <div class="stat" style="margin-top: 14px">
            <div class="label">本月采集</div>
            <div class="value">{{ capturedThisMonth }}</div>
          </div>
        </div>
      </div>
    </div>

    <!-- 客户名录（画像库） -->
    <div v-if="tab === 'directory'">
      <div class="card">
        <h3>
          客户名录（{{ filtered.length }}）
          <span class="more">
            <select v-model="dirType" style="height: 30px; border: 1px solid var(--line); border-radius: var(--radius-md); padding: 0 8px; font-size: var(--fs-sm)">
              <option value="">全部类型</option>
              <option value="WHOLESALE">只看批发商</option>
              <option value="RETAIL">零售商</option>
              <option value="REPAIR">维修厂</option>
              <option value="TRADE">贸易商</option>
              <option value="SHOP">门店</option>
            </select>
            <input v-model="dirKw" placeholder="搜产品 / 姓名 / 号码（输入即搜）" style="width: 220px; height: 30px; border: 1px solid var(--line); border-radius: var(--radius-md); padding: 0 10px; font-size: var(--fs-sm); margin-left: 8px" />
            <button class="btn sm" style="margin-left: 8px" @click="enrichDirectory"><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18 M12 8v5 M12 16h.01"/></svg> 官网深挖补全</button>
          </span>
        </h3>
        <table class="table" style="font-size: var(--fs-sm)">
          <thead><tr><th>联系人 / 公司</th><th>WhatsApp</th><th>Facebook</th><th>类型</th><th>意向产品</th><th>国家</th><th>来源</th><th>操作</th></tr></thead>
          <tbody>
            <tr v-for="l in paged(filtered, 'pg.leads')" :key="l.id">
              <td><b>{{ l.contact_name || '—' }}</b><div class="s" style="color: var(--muted); font-size: var(--fs-sm)">{{ l.company }}</div></td>
              <td>
                <a v-if="l.whatsapp" :href="`https://wa.me/${l.whatsapp.replace(/[^\d]/g, '')}`" target="_blank" style="color: var(--green)">{{ l.whatsapp }}</a>
                <span v-else>—</span>
              </td>
              <td>
                <a v-if="l.facebook" :href="l.facebook.startsWith('http') ? l.facebook : `https://${l.facebook}`" target="_blank" style="color: var(--blue)">{{ l.facebook.slice(0, 22) }}</a>
                <span v-else>—</span>
              </td>
              <td><span class="badge" :class="typeCls(l.customer_type)">{{ typeText(l.customer_type) }}</span></td>
              <td>{{ l.interest_products || '—' }}</td>
              <td>{{ l.country || '—' }}</td>
              <td>{{ channelText(l.channel) }}</td>
              <td>
                <span style="color: var(--blue); cursor: pointer" @click="editLead(l)">编辑</span>
                <template v-if="l.status !== 'CONVERTED'">
                  · <span style="color: var(--green); cursor: pointer" @click="convertLead(l)">转客户</span>
                </template>
                <span v-else> · <span class="badge b-green">已转</span></span>
              </td>
            </tr>
            <tr v-if="!filtered.length"><td colspan="8" style="text-align:center;color:var(--muted);padding:16px">暂无客户信息，去「客户采集」录入</td></tr>
          </tbody>
        </table>
        <Pager :total="filtered.length" :page="pg.leads" :size="10" @update:page="pg.leads = $event" />
        <div class="hint">点 WhatsApp 号直接发起对话 · Facebook 链接直达主页 · 批发商优先跟进</div>
      </div>
    </div>

    <!-- 编辑客户画像 -->
    <div v-if="editVisible" class="modal-mask" @click.self="editVisible = false">
      <div class="modal-box" style="width: 560px">
        <div style="display: flex; align-items: center; margin-bottom: 12px">
          <h3 style="margin: 0; font-size: var(--fs-lg)">编辑客户画像</h3>
          <button class="btn sm" style="margin-left: auto" @click="editVisible = false"><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M18 6 6 18 M6 6l12 12"/></svg> 关闭</button>
        </div>
        <div class="form-row">
          <div class="field"><label>联系人</label><input v-model="editForm.contact_name" /></div>
          <div class="field"><label>公司 / 店名</label><input v-model="editForm.company" /></div>
        </div>
        <div class="form-row" style="margin-top: 10px">
          <div class="field"><label>WhatsApp</label><input v-model="editForm.whatsapp" /></div>
          <div class="field"><label>Facebook</label><input v-model="editForm.facebook" /></div>
        </div>
        <div class="form-row" style="margin-top: 10px">
          <div class="field">
            <label>客户类型</label>
            <select v-model="editForm.customer_type">
              <option value="WHOLESALE">批发商</option><option value="RETAIL">零售商</option>
              <option value="REPAIR">维修厂</option><option value="TRADE">贸易商</option>
              <option value="SHOP">门店</option><option value="UNKNOWN">未知</option>
            </select>
          </div>
          <div class="field"><label>国家</label><input v-model="editForm.country" /></div>
        </div>
        <div class="field" style="margin-top: 10px"><label>意向产品</label><input v-model="editForm.interest_products" /></div>
        <div class="field" style="margin-top: 10px"><label>备注</label><input v-model="editForm.note" /></div>
        <div style="display: flex; gap: var(--space-2); margin-top: 14px; justify-content: flex-end">
          <button class="btn" @click="editVisible = false">取消</button>
          <button class="btn primary" @click="saveEdit">保存</button>
        </div>
      </div>
    </div>

    <!-- 海关数据 -->
    <div v-if="tab === 'customs'">
      <div class="card">
        <h3>
          海关交易记录（谁在买汽配、买什么、从谁买）
          <span class="more">
            <input v-model="ckw" placeholder="搜索采购商 / 品名 / 供应商（输入即搜）" style="width: 220px; height: 30px; border: 1px solid var(--line); border-radius: var(--radius-md); padding: 0 10px; font-size: var(--fs-sm)" @input="debounceLoad" />
            <button class="btn sm" style="margin-left: 8px" @click="$refs.cInput.click()"><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3v12 M7 10l5 5 5-5 M4 20h16"/></svg> 导入数据</button>
            <input ref="cInput" type="file" accept=".xlsx,.xlsm" style="display: none" @change="importCustoms" />
          </span>
        </h3>
        <table class="table" style="font-size: var(--fs-sm)">
          <thead><tr><th>日期</th><th>采购商</th><th>国家</th><th>品名</th><th>供应商</th><th class="num">金额</th><th>线索</th></tr></thead>
          <tbody>
            <tr v-for="r in paged(customs, 'pg.customs')" :key="r.id">
              <td>{{ r.trade_date || '—' }}</td>
              <td><b>{{ r.buyer_name }}</b></td>
              <td>{{ r.buyer_country }}</td>
              <td>{{ r.product_desc }}</td>
              <td>{{ r.supplier_name }}</td>
              <td class="num">{{ r.amount ? r.amount.toLocaleString() : '—' }}</td>
              <td>
                <span v-if="r.lead_id" class="badge b-green">已入名录</span>
                <span v-else style="color: var(--blue); cursor: pointer" @click="toLead(r)">挖掘 <svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12h14 M13 6l6 6-6 6"/></svg> 入名录</span>
              </td>
            </tr>
            <tr v-if="!customs.length"><td colspan="7" style="text-align:center;color:var(--muted);padding:16px">暂无数据，点右上角「导入数据」</td></tr>
          </tbody>
        </table>
        <Pager :total="customs.length" :page="pg.customs" :size="10" @update:page="pg.customs = $event" />
      </div>
    </div>

    <!-- 自动采集（Google Maps / Facebook） -->
    <div v-if="tab === 'auto'">
      <div class="card" style="margin-bottom: 12px">
        <h3><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 15.5a3.5 3.5 0 1 0 0-7 3.5 3.5 0 0 0 0 7 M12 2v2 M12 20v2 M2 12h2 M20 12h2 M4.9 4.9l1.4 1.4 M17.7 17.7l1.4 1.4 M19.1 4.9l-1.4 1.4 M6.3 17.7l-1.4 1.4"/></svg> 采集配置 <span class="more"><button class="btn sm primary" @click="saveCollectCfg">保存配置</button></span></h3>
        <div class="form-row">
          <div class="field"><label>Google Maps API Key</label><input v-model="collectCfg.google_maps_api_key" placeholder="AIza…" /></div>
          <div class="field"><label>Facebook 主页 ID</label><input v-model="collectCfg.fb_page_id" placeholder="页面 ID（数字）" /></div>
          <div class="field"><label>Facebook Page Access Token</label><input v-model="collectCfg.fb_page_token" type="password" placeholder="长效 Page Token" /></div>
        </div>
        <div class="form-row" style="margin-top: 10px">
          <div class="field"><label>LLM API 地址（OpenAI 兼容，可选）</label><input v-model="collectCfg.llm_api_url" placeholder="https://api.deepseek.com/v1" /></div>
          <div class="field"><label>LLM API Key</label><input v-model="collectCfg.llm_api_key" type="password" placeholder="配置后解析走 AI 语义（支持阿拉伯语）" /></div>
          <div class="field"><label>模型</label><input v-model="collectCfg.llm_model" placeholder="deepseek-chat" /></div>
        </div>
        <div class="hint">只采集商家公开商业信息（店名/公开电话/主页），符合平台规则与隐私法规；未配置的通道会给出明确提示</div>
      </div>

      <div class="grid g2" style="align-items: start">
        <div class="card">
          <h3><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M3 6l6-2 6 2 6-2v14l-6 2-6-2-6 2z M9 4v14 M15 6v14"/></svg> Google Maps 商家批量采集</h3>
          <div class="form-row">
            <div class="field"><label>关键词</label><input v-model="mapsQ.query" placeholder="auto parts wholesale" /></div>
            <div class="field"><label>城市 / 地区</label><input v-model="mapsQ.location" placeholder="Jeddah, Saudi Arabia" /></div>
          </div>
          <button class="btn primary" style="margin-top: 10px" @click="doMapsSearch"><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M11 19a8 8 0 1 0 0-16 8 8 0 0 0 0 16 M21 21l-4.3-4.3"/></svg> 批量拉取商家</button>
          <table class="table" v-if="mapsRows.length" style="font-size: var(--fs-sm); margin-top: 10px">
            <thead><tr><th>商家</th><th>电话/WhatsApp</th><th>类型</th><th>地址</th></tr></thead>
            <tbody>
              <tr v-for="(r, i) in mapsRows" :key="i">
                <td><b>{{ r.contact_name }}</b></td>
                <td style="color: var(--green)">{{ r.phone || '—' }}</td>
                <td><span class="badge" :class="typeCls(r.customer_type)">{{ typeText(r.customer_type) }}</span></td>
                <td>{{ (r.country || '').slice(0, 30) }}</td>
              </tr>
            </tbody>
          </table>
          <button v-if="mapsRows.length" class="btn primary" style="margin-top: 8px" @click="saveRows(mapsRows, 'MAP')"><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M5 3h12l2 2v16H5z M8 3v6h8V3 M8 21v-7h8v7"/></svg> 入名录（{{ mapsRows.length }} 条）</button>
        </div>

        <div class="card">
          <h3><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M21 12a8 8 0 0 1-8 8H5l-3 2V12a8 8 0 0 1 8-8h3a8 8 0 0 1 8 8"/></svg> Facebook 评论 / 私信自动归集</h3>
          <div class="hint" style="margin-bottom: 10px">拉取主页帖子评论与私信 <svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12h14 M13 6l6 6-6 6"/></svg> 自动解析 WhatsApp/产品意向 <svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12h14 M13 6l6 6-6 6"/></svg> 入名录（带帖子归因）</div>
          <button class="btn primary" @click="doFbSync"><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M20 11a8 8 0 1 0-2.3 6.3 M20 4v7h-7"/></svg> 立即同步</button>
          <table class="table" v-if="fbRows.length" style="font-size: var(--fs-sm); margin-top: 10px">
            <thead><tr><th>姓名</th><th>WhatsApp</th><th>Facebook</th><th>类型</th><th>意向产品</th></tr></thead>
            <tbody>
              <tr v-for="(r, i) in fbRows" :key="i">
                <td>{{ r.contact_name }}</td>
                <td style="color: var(--green)">{{ r.whatsapp || '—' }}</td>
                <td style="color: var(--blue)">{{ r.facebook || '—' }}</td>
                <td><span class="badge" :class="typeCls(r.customer_type)">{{ typeText(r.customer_type) }}</span></td>
                <td>{{ r.interest_products || '—' }}</td>
              </tr>
            </tbody>
          </table>
          <button v-if="fbRows.length" class="btn primary" style="margin-top: 8px" @click="saveRows(fbRows, 'FB_POST')"><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M5 3h12l2 2v16H5z M8 3v6h8V3 M8 21v-7h8v7"/></svg> 入名录（{{ fbRows.length }} 条）</button>
        </div>

        <div class="card">
          <h3><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18 M12 8v5 M12 16h.01"/></svg> 手动地图采集（无 API 也能用）</h3>
          <div class="hint" style="margin-bottom: 10px">把 Google Maps 商户链接或商户名贴进来，直接入名录</div>
          <div class="form-row">
            <div class="field" style="flex: 2"><label>Google Maps 链接 / 商户名</label><input v-model="map.url" placeholder="https://maps.google.com/... 或 Gulf Auto Parts" /></div>
            <div class="field"><label>国家</label><input v-model="map.country" placeholder="Saudi Arabia" /></div>
          </div>
          <div class="form-row" style="margin-top: 10px">
            <div class="field"><label>电话/WhatsApp</label><input v-model="map.phone" /></div>
            <div class="field"><label>主营</label><input v-model="map.product_interest" placeholder="油泵/滤清器/刹车件" /></div>
          </div>
          <button class="btn primary" style="margin-top: 12px" @click="mapToLead">＋ 入客户名录</button>
        </div>

        <div class="card">
          <h3><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M3 6l6-2 6 2 6-2v14l-6 2-6-2-6 2z M9 4v14 M15 6v14"/></svg> Maps 一键批量采集（开源采集器，免 API Key）</h3>
          <div class="form-row">
            <div class="field"><label>关键词</label><input v-model="mapsC.query" placeholder="auto parts wholesale" /></div>
            <div class="field"><label>城市 / 地区</label><input v-model="mapsC.location" placeholder="Jeddah, Saudi Arabia" /></div>
            <div class="field"><label>最多采集</label><input v-model.number="mapsC.max_results" type="number" placeholder="50" /></div>
          </div>
          <div style="display: flex; gap: var(--space-2); margin-top: 10px; align-items: center">
            <button class="btn primary" :disabled="mapsCStatus === 'running'" @click="runMapsCollect">
              {{ mapsCStatus === 'running' ? '采集中…' : '开始批量采集' }}
            </button>
            <button class="btn" @click="$refs.mapsCsvInput2.click()"><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3v12 M7 10l5 5 5-5 M4 20h16"/></svg> 或导入采集结果 CSV</button>
            <input ref="mapsCsvInput2" type="file" accept=".csv,.xlsx" style="display: none" @change="importMapsCsv" />
            <span v-if="mapsCStatus === 'running'" class="badge b-yellow">采集器运行中（约 1-5 分钟）</span>
            <span v-if="mapsCStatus === 'done'" class="badge b-green">完成</span>
            <span v-if="mapsCStatus === 'error'" class="badge b-red">失败</span>
          </div>
          <div v-if="mapsCMsg" class="hint">{{ mapsCMsg }}</div>
          <table class="table" v-if="mapsCRows.length" style="font-size: var(--fs-sm); margin-top: 8px">
            <thead><tr><th>商家</th><th>电话/WhatsApp</th><th>类型</th><th>地址</th></tr></thead>
            <tbody>
              <tr v-for="(r, i) in mapsCRows" :key="i">
                <td><b>{{ r.contact_name }}</b></td>
                <td style="color: var(--green)">{{ r.phone || '—' }}</td>
                <td><span class="badge" :class="typeCls(r.customer_type)">{{ typeText(r.customer_type) }}</span></td>
                <td>{{ (r.country || '').slice(0, 28) }}</td>
              </tr>
            </tbody>
          </table>
          <button v-if="mapsCRows.length" class="btn primary" style="margin-top: 8px" @click="saveRows(mapsCRows, 'MAP')"><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M5 3h12l2 2v16H5z M8 3v6h8V3 M8 21v-7h8v7"/></svg> 一键入名录（{{ mapsCRows.length }} 条）</button>
          <div class="hint" style="margin-top: 8px">
            <a href="#" @click.prevent="showMapsHelp = !showMapsHelp">首次使用？点这里看 1 行安装命令 ▾</a>
            <div v-if="showMapsHelp" style="margin-top: 6px">
              采集器基于开源项目 gosom/google-maps-scraper（7k<svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18 M12 8v5 M12 16h.01"/></svg>），免 Google API Key。首次只需在服务器/本机执行一次：<br />
              <code style="background: var(--bg); padding: 2px 6px; border-radius: var(--radius-xs)">docker pull gosom/google-maps-scraper</code><br />
              之后在本页填关键词点「开始批量采集」即可，系统自动跑采集器并把结果解析入名录。
            </div>
          </div>
        </div>

        <div class="card">
          <h3><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 20h.01 M8.5 16.5a5 5 0 0 1 7 0 M5 13a10 10 0 0 1 14 0 M12 20a1 1 0 1 0 0-2 1 1 0 0 0 0 2"/></svg> 询盘信号监听（AI 评分）</h3>
          <div class="hint" style="margin-bottom: 8px">RSS 源（行业论坛/分类信息/竞品动态）或粘贴公开询盘文本 <svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12h14 M13 6l6 6-6 6"/></svg> 自动提取客户并按意向评分排序</div>
          <div class="field"><label>RSS 源（每行一个，可空）</label><textarea v-model="signalsFeeds" class="tpl" style="height: 60px" placeholder="https://example.com/feed.xml"></textarea></div>
          <div class="field" style="margin-top: 8px"><label>或粘贴文本（每行一条信号）</label><textarea v-model="signalsText" class="tpl" style="height: 60px" placeholder="Anyone know a reliable water pump supplier? Need wholesale prices. +966..."></textarea></div>
          <button class="btn primary" style="margin-top: 10px" @click="doSignalsScan"><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 20h.01 M8.5 16.5a5 5 0 0 1 7 0 M5 13a10 10 0 0 1 14 0 M12 20a1 1 0 1 0 0-2 1 1 0 0 0 0 2"/></svg> 扫描信号</button>
          <table class="table" v-if="signalRows.length" style="font-size: var(--fs-sm); margin-top: 10px">
            <thead><tr><th>意向分</th><th>客户</th><th>WhatsApp</th><th>类型</th><th>意向产品</th></tr></thead>
            <tbody>
              <tr v-for="(r, i) in signalRows" :key="i">
                <td><span class="badge" :class="r.score >= 50 ? 'b-green' : r.score >= 30 ? 'b-yellow' : 'b-gray'">{{ r.score }}</span></td>
                <td>{{ r.contact_name }}</td>
                <td style="color: var(--green)">{{ r.whatsapp || '—' }}</td>
                <td><span class="badge" :class="typeCls(r.customer_type)">{{ typeText(r.customer_type) }}</span></td>
                <td>{{ r.interest_products || '—' }}</td>
              </tr>
            </tbody>
          </table>
          <button v-if="signalRows.length" class="btn primary" style="margin-top: 8px" @click="saveRows(signalRows, 'MANUAL')"><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M5 3h12l2 2v16H5z M8 3v6h8V3 M8 21v-7h8v7"/></svg> 入名录（{{ signalRows.length }} 条，高分优先跟进）</button>
        </div>

        <div class="card">
          <h3><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M5 8h14a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-8a2 2 0 0 1 2-2 M12 8V4 M10 4h4 M8 13h.01 M16 13h.01 M9 17h6"/></svg> Agent 采集任务（browser-use，自然语言指挥浏览器）</h3>
          <div class="hint" style="margin-bottom: 8px">写一句采集指令，AI 自己开浏览器干活（任务可能耗时几分钟）</div>

          <!-- AI 引擎配置（Agent 与智能解析共用） -->
          <div style="background: var(--bg); border: 1px solid var(--line); border-radius: var(--radius-lg); padding: var(--space-3); margin-bottom: 10px">
            <div style="display: flex; align-items: center; gap: 10px; margin-bottom: 8px">
              <b style="font-size: var(--fs-sm)"><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18 M12 8v5 M12 16h.01"/></svg> AI 引擎（OpenAI 兼容接口）</b>
              <span v-if="collectCfg.llm_api_key" class="badge b-green">已配置 · {{ collectCfg.llm_model || 'deepseek-chat' }}</span>
              <span v-else class="badge b-red">未配置 —— Agent 采集必填</span>
            </div>
            <div class="form-row">
              <div class="field"><label>API 地址</label><input v-model="collectCfg.llm_api_url" placeholder="https://api.deepseek.com/v1" /></div>
              <div class="field"><label>API Key</label><input v-model="collectCfg.llm_api_key" type="password" placeholder="sk-…（DeepSeek/OpenAI/通义任一）" /></div>
              <div class="field"><label>模型</label><input v-model="collectCfg.llm_model" placeholder="deepseek-chat" /></div>
            </div>
            <div style="display: flex; gap: var(--space-2); align-items: center; margin-top: 8px">
              <button class="btn sm primary" @click="saveCollectCfg"><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M5 3h12l2 2v16H5z M8 3v6h8V3 M8 21v-7h8v7"/></svg> 保存 AI 配置</button>
              <div class="hint" style="margin: 0">同一配置也驱动「智能粘贴解析」的 AI 语义解析；推荐 DeepSeek（便宜稳定）</div>
            </div>
          </div>

          <textarea v-model="agentTask" class="tpl" style="height: 64px" placeholder="例：打开 yell.com 搜索 auto parts wholesale in Jeddah，翻 2 页，收集店名、电话、网站"></textarea>
          <div style="display: flex; gap: var(--space-2); margin-top: 10px; align-items: center">
            <button class="btn primary" :disabled="agentStatus === 'running'" @click="runAgent">
              {{ agentStatus === 'running' ? '采集中…' : '运行采集任务' }}
            </button>
            <span v-if="agentStatus === 'running'" class="badge b-yellow">Agent 正在浏览网页</span>
            <span v-if="agentStatus === 'error'" class="badge b-red">失败（看下方说明）</span>
            <span v-if="agentStatus === 'done'" class="badge b-green">完成</span>
          </div>
          <div v-if="agentRaw" class="hint" style="max-height: 90px; overflow: auto">{{ agentRaw.slice(0, 400) }}</div>
          <table class="table" v-if="agentRows.length" style="font-size: var(--fs-sm); margin-top: 8px">
            <thead><tr><th>意向分</th><th>客户</th><th>WhatsApp</th><th>类型</th><th>意向产品</th></tr></thead>
            <tbody>
              <tr v-for="(r, i) in agentRows" :key="i">
                <td><span class="badge" :class="r.score >= 50 ? 'b-green' : 'b-gray'">{{ r.score }}</span></td>
                <td>{{ r.contact_name }}</td>
                <td style="color: var(--green)">{{ r.whatsapp || '—' }}</td>
                <td><span class="badge" :class="typeCls(r.customer_type)">{{ typeText(r.customer_type) }}</span></td>
                <td>{{ r.interest_products || '—' }}</td>
              </tr>
            </tbody>
          </table>
          <button v-if="agentRows.length" class="btn primary" style="margin-top: 8px" @click="saveRows(agentRows, 'MANUAL')"><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M5 3h12l2 2v16H5z M8 3v6h8V3 M8 21v-7h8v7"/></svg> 入名录（{{ agentRows.length }} 条）</button>
        </div>

        <div class="card">
          <h3><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M9 3v6 M15 3v6 M7 9h10v3a5 5 0 0 1-10 0z M12 17v4"/></svg> ERP 的 MCP 接口（AI 客户端直接操作 ERP）</h3>
          <div class="hint" style="margin-bottom: 8px">把 ERP 接给 Claude Desktop / Cherry Studio / Cursor 等 AI 客户端，自然语言即可查名录、查产品、录入线索。客户端配置：</div>
          <textarea class="tpl" style="height: 118px; font-size: var(--fs-sm)" readonly :value="mcpConfig"></textarea>
          <button class="btn sm" style="margin-top: 8px" @click="copyMcp"><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M8 4h8a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2z M9 4V2h6v2 M9 10h6 M9 14h6"/></svg> 复制配置</button>
          <div class="hint">工具：capture_text（解析文本）/ save_leads（入库）/ list_leads（查名录）/ search_products（查产品报价）/ scan_signals（信号评分）</div>
        </div>
      </div>
    </div>

    <!-- WhatsApp 工具箱 -->
    <div v-if="tab === 'whatsapp'">
      <div class="grid g2" style="align-items: start">
        <div class="card">
          <h3><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M21 12a8 8 0 0 1-8 8H5l-3 2V12a8 8 0 0 1 8-8h3a8 8 0 0 1 8 8"/></svg> 消息模板生成（wa.me 直达）</h3>
          <div class="form-row">
            <div class="field">
              <label>场景</label>
              <select v-model="wa.scene">
                <option value="quote">报价跟进</option>
                <option value="deposit">催定金</option>
                <option value="shipped">发货通知</option>
                <option value="collection">催回款（货代代收）</option>
                <option value="holiday">节日问候</option>
              </select>
            </div>
            <div class="field"><label>客户 WhatsApp 号</label><input v-model="wa.phone" placeholder="+966 5x xxx xxxx" /></div>
          </div>
          <div class="form-row" style="margin-top: 10px">
            <div class="field"><label>客户名</label><input v-model="wa.customer" /></div>
            <div class="field"><label>单号</label><input v-model="wa.orderNo" /></div>
            <div class="field"><label>金额</label><input v-model="wa.amount" /></div>
          </div>
          <div class="field" style="margin-top: 10px">
            <label>生成文案（可改）</label>
            <textarea v-model="wa.text" class="tpl" style="height: 110px"></textarea>
          </div>
          <div style="display: flex; gap: var(--space-2); margin-top: 12px">
            <button class="btn primary" @click="openWa"><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18"/></svg> 打开 WhatsApp 发送</button>
            <button class="btn" @click="copyWa"><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M8 4h8a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2z M9 4V2h6v2 M9 10h6 M9 14h6"/></svg> 复制文案</button>
          </div>
        </div>
        <div class="card">
          <h3><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M7 2h10a2 2 0 0 1 2 2v16a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2 M10 18h4"/></svg> 常用模板</h3>
          <div v-for="(t, key) in templates" :key="key" class="todo" style="cursor: pointer" @click="applyTemplate(key)">
            <div class="ic" style="background: var(--green-bg); color: var(--green)"><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18"/></svg></div>
            <div class="txt"><b>{{ t.title }}</b><div class="s">{{ t.text }}</div></div>
          </div>
        </div>
      </div>
    </div>

    <!-- 归因统计 -->
    <div v-if="tab === 'stats'">
      <div class="grid g2" style="align-items: start">
        <div class="card">
          <h3><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M4 20V10 M10 20V4 M16 20v-7 M22 20H2"/></svg> 客户来源渠道</h3>
          <div class="stat" style="margin-bottom: 10px"><div class="label">采集总数</div><div class="value">{{ summary.leads_total }}</div></div>
          <table class="table">
            <thead><tr><th>渠道</th><th class="num">客户数</th><th>占比</th></tr></thead>
            <tbody>
              <tr v-for="(n, ch) in summary.by_channel" :key="ch">
                <td>{{ channelText(ch) }}</td>
                <td class="num">{{ n }}</td>
                <td><div class="funnel" style="margin:0"><div class="fr" style="margin:0"><div class="track"><div class="fill" :style="{ width: pct(n) }"></div></div></div></div></td>
              </tr>
            </tbody>
          </table>
        </div>
        <div class="card">
          <h3><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18 M12 8v5 M12 16h.01"/></svg> 客户类型分布</h3>
          <table class="table">
            <thead><tr><th>类型</th><th class="num">数量</th></tr></thead>
            <tbody>
              <tr v-for="(n, t) in typeDist" :key="t">
                <td><span class="badge" :class="typeCls(t)">{{ typeText(t) }}</span></td>
                <td class="num">{{ n }}</td>
              </tr>
              <tr v-if="!Object.keys(typeDist || {}).length"><td colspan="2" style="text-align:center;color:var(--muted);padding:12px">暂无</td></tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>

    <div class="foot-note">汽配外贸 ERP</div>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'

const pg = reactive({})
function paged(list, key, size = 10) {
  const arr = Array.isArray(list) ? list : []
  if (!pg[key]) pg[key] = 1
  return arr.slice((pg[key] - 1) * size, pg[key] * size)
}

import api from '../api'
import { toast } from '../ui'

const tab = ref('capture')
const leads = ref([])
const customs = ref([])
const ckw = ref('')
const summary = ref({ leads_total: 0, by_channel: {}, by_ref: {} })
const dirType = ref('')
const dirKw = ref('')
const editVisible = ref(false)
const editForm = reactive({})
const batchText = ref('')
const smartText = ref('')
const previewRows = ref([])
const parseEngine = ref('regex')
const signalsFeeds = ref('')
const signalsText = ref('')
const signalRows = ref([])
const agentTask = ref('')
const agentStatus = ref('')
const agentRows = ref([])
const agentRaw = ref('')
const mapsC = reactive({ query: 'auto parts wholesale', location: '', max_results: 50 })
const mapsCStatus = ref('')
const mapsCRows = ref([])
const mapsCMsg = ref('')
const showMapsHelp = ref(false)
const mcpConfig = `{
  "mcpServers": {
    "hanpei-erp": {
      "command": "C:\\\\harness\\\\new-erp\\\\backend\\\\.venv\\\\Scripts\\\\python.exe",
      "args": ["C:\\\\harness\\\\new-erp\\\\backend\\\\mcp_server.py"]
    }
  }
}`
const collectCfg = ref({ google_maps_api_key: '', fb_page_id: '', fb_page_token: '' })
const mapsQ = reactive({ query: 'auto parts wholesale', location: '' })
const mapsRows = ref([])
const fbRows = ref([])
const map = reactive({ url: '', country: '', phone: '', product_interest: '', note: '' })
const wa = reactive({ scene: 'quote', phone: '', customer: '', orderNo: '', amount: '', text: '' })
const cap = reactive({
  contact_name: '', company: '', whatsapp: '', facebook: '', customer_type: 'WHOLESALE',
  country: '', channel: 'FB_POST', interest_products: '', note: ''
})

const typeText = (t) => ({ WHOLESALE: '批发商', RETAIL: '零售商', REPAIR: '维修厂', TRADE: '贸易商', SHOP: '门店', UNKNOWN: '未知' }[t] || t || '未知')
const typeCls = (t) => ({ WHOLESALE: 'b-green', RETAIL: 'b-blue', REPAIR: 'b-yellow', TRADE: 'b-blue', SHOP: 'b-gray', UNKNOWN: 'b-gray' }[t] || 'b-gray')
const channelText = (c) => ({ FB_POST: 'FB 帖子', FB_AD: 'FB 广告', WHATSAPP: 'WhatsApp', EXHIBITION: '展会', ALIBABA: '阿里', CUSTOMS: '海关', MAP: '地图', REFERRAL: '转介绍', MANUAL: '其他' }[c] || c)

const filtered = computed(() => {
  let rows = leads.value
  if (dirType.value) rows = rows.filter((l) => l.customer_type === dirType.value)
  if (dirKw.value.trim()) {
    const k = dirKw.value.trim().toLowerCase()
    rows = rows.filter((l) =>
      [l.contact_name, l.company, l.whatsapp, l.facebook, l.interest_products].join(' ').toLowerCase().includes(k)
    )
  }
  return rows
})
const typeDist = computed(() => {
  const d = {}
  for (const l of leads.value) {
    const t = l.customer_type || 'UNKNOWN'
    d[t] = (d[t] || 0) + 1
  }
  return d
})
const capturedThisMonth = computed(() => {
  const m = new Date().toISOString().slice(0, 7)
  return leads.value.filter((l) => (l.created_at || '').startsWith(m)).length
})

function resetCap() {
  Object.assign(cap, { contact_name: '', company: '', whatsapp: '', facebook: '', customer_type: 'WHOLESALE', country: '', channel: 'FB_POST', interest_products: '', note: '' })
}
async function parseSmart() {
  if (!smartText.value.trim()) return toast('请先粘贴内容')
  try {
    const r = await api.growthSmartParse({ text: smartText.value })
    previewRows.value = r.rows
    parseEngine.value = r.engine
    toast(r.rows.length ? `解析出 ${r.rows.length} 个客户（${r.engine === 'llm' ? 'AI 语义' : '规则'}引擎）` : '没有识别到联系方式（WhatsApp/Facebook）')
  } catch (e) {
    toast(e.message)
  }
}
async function importWhatsapp(e) {
  const f = e.target.files?.[0]
  if (!f) return
  try {
    const r = await api.growthWhatsappImport(f)
    previewRows.value = r.rows
    parseEngine.value = 'regex'
    toast(`WhatsApp 聊天解析完成：${r.rows.length} 个联系人`)
  } catch (err) {
    toast(err.message)
  } finally {
    e.target.value = ''
  }
}
async function importMapsCsv(e) {
  const f = e.target.files?.[0]
  if (!f) return
  try {
    const r = await api.growthMapsImport(f)
    previewRows.value = r.rows
    parseEngine.value = 'regex'
    toast(`Maps 结果解析完成：${r.rows.length} 个商家（核对后一键保存）`)
    tab.value = 'capture'
  } catch (err) {
    toast(err.message)
  } finally {
    e.target.value = ''
  }
}
async function doSignalsScan() {
  const feeds = signalsFeeds.value.split('\n').map((x) => x.trim()).filter(Boolean)
  if (!feeds.length && !signalsText.value.trim()) return toast('请填 RSS 源或粘贴信号文本')
  try {
    const r = await api.growthSignalsScan({ feeds, text: signalsText.value })
    signalRows.value = r.rows
    toast(r.rows.length ? `扫描 ${r.scanned} 条信号，命中 ${r.rows.length} 个客户` : '没有命中客户信号')
  } catch (e) {
    toast(e.message)
  }
}
async function runAgent() {
  if (!agentTask.value.trim()) return toast('请写采集任务指令')
  agentStatus.value = 'running'
  agentRows.value = []
  agentRaw.value = ''
  try {
    const r = await api.growthAgentRun({ task: agentTask.value })
    const timer = setInterval(async () => {
      try {
        const j = await api.growthAgentJob(r.job_id)
        if (j.status !== 'running') {
          clearInterval(timer)
          agentStatus.value = j.status
          agentRows.value = j.rows || []
          agentRaw.value = j.raw || ''
          if (j.status === 'done') toast(`Agent 完成：解析出 ${agentRows.value.length} 个客户`)
          else toast('Agent 任务失败：' + (j.raw || '未知原因'))
        }
      } catch {
        clearInterval(timer)
        agentStatus.value = 'error'
      }
    }, 5000)
  } catch (e) {
    agentStatus.value = 'error'
    toast(e.message)
  }
}
async function enrichDirectory() {
  const withSite = leads.value.filter((l) => l.note && /\./.test(l.note)).slice(0, 10)
  if (!withSite.length) return toast('名录里没有带网站的客户（Maps 导入/采集的会有）')
  try {
    toast(`正在深挖 ${withSite.length} 个客户官网…`)
    const r = await api.growthEnrich({ rows: withSite })
    const ok = r.rows.filter((x) => x.enriched)
    for (const x of r.rows) {
      if (x.id) {
        await api.crmUpdateLead(x.id, {
          whatsapp: x.whatsapp, facebook: x.facebook, email: x.email || '',
          interest_products: x.interest_products, phone: x.phone || '', note: x.note
        })
      }
    }
    toast(`官网深挖完成：${ok.length}/${withSite.length} 个补到联系方式（名录已更新）`)
    loadLeads()
  } catch (e) {
    toast(e.message)
  }
}
async function copyMcp() {
  try {
    await navigator.clipboard.writeText(mcpConfig)
    toast('MCP 配置已复制')
  } catch {
    toast('复制失败，请手动复制')
  }
}
async function runMapsCollect() {
  if (!mapsC.query.trim()) return toast('请填写关键词')
  mapsCStatus.value = 'running'
  mapsCRows.value = []
  mapsCMsg.value = ''
  try {
    const r = await api.growthMapsCollect({ ...mapsC })
    const timer = setInterval(async () => {
      try {
        const j = await api.growthMapsCollectStatus(r.job_id)
        if (j.status !== 'running') {
          clearInterval(timer)
          mapsCStatus.value = j.status
          mapsCRows.value = j.rows || []
          mapsCMsg.value = j.message || ''
          if (j.status === 'done') toast(`采集完成：${mapsCRows.value.length} 个商家`)
          else toast(j.message || '采集失败')
        }
      } catch {
        clearInterval(timer)
        mapsCStatus.value = 'error'
      }
    }, 5000)
  } catch (e) {
    mapsCStatus.value = 'error'
    toast(e.message)
  }
}
async function savePreview() {
  await saveRows(previewRows.value, 'MANUAL')
  previewRows.value = []
  smartText.value = ''
}
async function saveRows(rows, channel) {
  try {
    const r = await api.growthCapture({ rows: rows.map((x) => ({ ...x, channel: x.channel || channel })) })
    toast(`已入名录：${r.created} 条`)
    mapsRows.value = []
    fbRows.value = []
    loadLeads()
  } catch (e) {
    toast(e.message)
  }
}
async function saveCollectCfg() {
  try {
    collectCfg.value = await api.growthSaveCollectConfig({ ...collectCfg.value })
    toast('采集配置已保存')
  } catch (e) {
    toast(e.message)
  }
}
async function doMapsSearch() {
  try {
    const r = await api.growthMapsSearch({ ...mapsQ })
    mapsRows.value = r.rows
    toast(r.rows.length ? `拉取到 ${r.rows.length} 个商家` : '没有结果，换个关键词/城市试试')
  } catch (e) {
    toast(e.message)
  }
}
async function doFbSync() {
  try {
    const r = await api.growthFbSync()
    fbRows.value = r.rows
    toast(r.rows.length ? `解析出 ${r.rows.length} 个客户（原始消息 ${r.raw_count} 条）` : '没有解析到新客户（检查主页配置/近期评论）')
  } catch (e) {
    toast(e.message)
  }
}
async function saveCap() {
  if (!cap.contact_name && !cap.whatsapp && !cap.facebook) return toast('姓名 / WhatsApp / Facebook 至少填一项')
  try {
    await api.crmCreateLead({ ...cap })
    toast('客户信息已保存')
    resetCap()
    loadLeads()
  } catch (e) {
    toast(e.message)
  }
}
const TYPE_ALIASES = { 批发商: 'WHOLESALE', 零售商: 'RETAIL', 维修厂: 'REPAIR', 贸易商: 'TRADE', 门店: 'SHOP' }
async function saveBatch() {
  const items = batchText.value
    .split('\n')
    .map((line) => line.trim())
    .filter(Boolean)
    .map((line) => {
      const p = line.split(/[,，\t]/).map((x) => x.trim())
      return {
        contact_name: p[0] || '',
        whatsapp: p[1] || '',
        facebook: p[2] || '',
        customer_type: TYPE_ALIASES[p[3]] || (p[3] ? 'UNKNOWN' : 'WHOLESALE'),
        interest_products: p.slice(4).join(', ') || '',
        channel: 'MANUAL'
      }
    })
  if (!items.length) return toast('请先粘贴内容')
  try {
    const r = await api.crmCreateLeadsBatch({ items })
    toast(`批量保存完成：${r.created} 条`)
    batchText.value = ''
    loadLeads()
  } catch (e) {
    toast(e.message)
  }
}
function editLead(l) {
  Object.assign(editForm, l)
  editVisible.value = true
}
async function saveEdit() {
  try {
    await api.crmUpdateLead(editForm.id, { ...editForm })
    toast('已保存')
    editVisible.value = false
    loadLeads()
  } catch (e) {
    toast(e.message)
  }
}
async function convertLead(l) {
  try {
    await api.crmConvertLead(l.id)
    toast('已转正式客户（CRM 可见）')
    loadLeads()
  } catch (e) {
    toast(e.message)
  }
}

const templates = {
  quote: { title: '报价跟进', text: 'Dear {{CUSTOMER}}, this is a follow-up for our quotation {{ORDER}} ({{AMOUNT}}). Any feedback? We can adjust qty for better price.' },
  deposit: { title: '催定金', text: 'Dear {{CUSTOMER}}, for order {{ORDER}} ({{AMOUNT}}), could you please arrange the deposit? Production will be scheduled right after that.' },
  shipped: { title: '发货通知', text: 'Dear {{CUSTOMER}}, order {{ORDER}} has been shipped. B/L and packing list sent to your email. Tracking updates will follow.' },
  collection: { title: '催回款', text: 'Dear {{CUSTOMER}}, cargo of order {{ORDER}} has arrived. Kindly confirm with the forwarder to release the collection ({{AMOUNT}}). Thanks!' },
  holiday: { title: '节日问候', text: 'Dear {{CUSTOMER}}, warm greetings from Hanpei Auto Parts! Wishing you and your family all the best. — WhatsApp +86 13522862025' }
}
function applyTemplate(key) {
  wa.scene = key
  wa.text = templates[key].text
    .replace('{{CUSTOMER}}', wa.customer || 'friend')
    .replace('{{ORDER}}', wa.orderNo || '—')
    .replace('{{AMOUNT}}', wa.amount || '—')
}
function openWa() {
  const phone = wa.phone.replace(/[^\d]/g, '')
  if (!phone) return toast('请填写 WhatsApp 号码')
  window.open(`https://wa.me/${phone}?text=${encodeURIComponent(wa.text)}`, '_blank')
}
async function copyWa() {
  try {
    await navigator.clipboard.writeText(wa.text)
    toast('文案已复制')
  } catch {
    toast('复制失败，请手动复制')
  }
}
async function toLead(r) {
  try {
    await api.growthCustomsToLead(r.id)
    toast('已入客户名录')
    load()
  } catch (e) {
    toast(e.message)
  }
}
async function mapToLead() {
  if (!map.url) return toast('请填链接或商户名')
  try {
    const r = await api.growthMapToLead({ ...map })
    toast(`已入名录：${r.name}`)
    map.url = ''
    map.note = ''
  } catch (e) {
    toast(e.message)
  }
}
async function importCustoms(e) {
  const f = e.target.files?.[0]
  if (!f) return
  try {
    const r = await api.growthImportCustoms(f)
    toast(`海关数据导入完成：${r.created} 条`)
    load()
  } catch (err) {
    toast(err.message)
  } finally {
    e.target.value = ''
  }
}
let t = null
function debounceLoad() {
  clearTimeout(t)
  t = setTimeout(load, 300)
}
function pct(n) {
  const total = summary.value.leads_total || 1
  return `${Math.max(2, Math.round((n / total) * 100))}%`
}
async function setTab(x) {
  tab.value = x
  if (x === 'stats') {
    try {
      summary.value = await api.growthSummary()
    } catch (e) {
      toast(e.message)
    }
  }
  if (x === 'auto') {
    try {
      collectCfg.value = await api.growthCollectConfig()
    } catch (e) {
      toast(e.message)
    }
  }
}
async function load() {
  try {
    customs.value = await api.growthCustoms(ckw.value)
  } catch (e) {
    toast(e.message)
  }
}
async function loadLeads() {
  try {
    leads.value = await api.crmLeads()
  } catch (e) {
    toast(e.message)
  }
}
onMounted(() => {
  load()
  loadLeads()
  applyTemplate('quote')
})
</script>
