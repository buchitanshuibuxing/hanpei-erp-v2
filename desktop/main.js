// Hanpei ERP 桌面客户端（Windows / macOS）
const { app, BrowserWindow, Menu, shell, dialog, ipcMain } = require('electron')
const fs = require('fs')
const path = require('path')

const DEFAULT_URL = 'http://127.0.0.1:8008'
let mainWindow = null

function configPath() {
  return path.join(app.getPath('userData'), 'config.json')
}
function loadConfig() {
  try {
    const raw = fs.readFileSync(configPath(), 'utf-8').replace(/^\uFEFF/, '') // 容忍记事本另存的 BOM
    return JSON.parse(raw)
  } catch {
    return {}
  }
}
function saveConfig(cfg) {
  fs.writeFileSync(configPath(), JSON.stringify(cfg, null, 2))
}

function promptServerUrl() {
  return new Promise((resolve) => {
    const win = new BrowserWindow({
      width: 560,
      height: 360,
      resizable: false,
      autoHideMenuBar: true,
      title: 'Hanpei ERP · 服务器设置',
    })
    win.loadURL(
      'data:text/html;charset=utf-8,' +
        encodeURIComponent(`<!doctype html><html><head><meta charset="utf-8"><style>
        body{font-family:'Segoe UI','Microsoft YaHei',sans-serif;background:#F1F5F9;display:flex;align-items:center;justify-content:center;height:100vh;margin:0}
        .card{background:#fff;border-radius:14px;padding:32px;box-shadow:0 12px 40px rgba(15,23,42,.18);width:420px}
        h2{margin:0 0 6px;font-size:18px}p{color:#64748B;font-size:12px;margin:0 0 18px}
        input{width:100%;height:38px;border:1px solid #E5EAF2;border-radius:8px;padding:0 12px;font-size:13px;box-sizing:border-box}
        button{margin-top:16px;width:100%;height:38px;border:0;border-radius:8px;background:#2563EB;color:#fff;font-size:13px;cursor:pointer}
        .hint{margin-top:12px;font-size:11px;color:#94A3B8}</style></head><body>
        <div class="card"><h2>连接 ERP 服务器</h2><p>请输入公司 ERP 服务器地址（含端口），例如内网映射地址</p>
        <input id="url" value="${DEFAULT_URL}" />
        <button id="go">保存并进入</button>
        <div class="hint">地址保存在本机，可在菜单「服务器设置」中随时修改</div></div>
        <script>
        const { ipcRenderer } = require('electron')
        document.getElementById('go').onclick = () => {
          let u = document.getElementById('url').value.trim().replace(/\\/+$/, '')
          if (u && !/^https?:\\/\\//.test(u)) u = 'http://' + u
          ipcRenderer.send('set-server-url', u)
        }</script></body></html>`)
    )
    ipcMain.once('set-server-url', (_, url) => {
      win.close()
      resolve(url || DEFAULT_URL)
    })
    win.on('closed', () => resolve(null))
  })
}

function buildMenu() {
  const template = [
    {
      label: '文件',
      submenu: [
        {
          label: '服务器设置…',
          click: async () => {
            const cfg = loadConfig()
            const url = await promptServerUrl()
            if (url) {
              cfg.serverUrl = url
              saveConfig(cfg)
              mainWindow.loadURL(url)
            }
          },
        },
        { type: 'separator' },
        { label: '退出', role: 'quit' },
      ],
    },
    {
      label: '视图',
      submenu: [
        { label: '刷新', role: 'reload' },
        { label: '全屏', role: 'togglefullscreen' },
        { type: 'separator' },
        { label: '开发者工具', role: 'toggleDevTools' },
      ],
    },
    {
      label: '帮助',
      submenu: [
        {
          label: '关于 Hanpei ERP',
          click: () => {
            dialog.showMessageBox(mainWindow, {
              type: 'info',
              title: '关于',
              message: 'Hanpei ERP 桌面客户端 v1.0',
              detail: '汽车配件外贸管理系统\nBeijing Hanpei International Trade Co., Ltd',
            })
          },
        },
      ],
    },
  ]
  Menu.setApplicationMenu(Menu.buildFromTemplate(template))
}

async function createWindow() {
  const cfg = loadConfig()
  let url = cfg.serverUrl
  if (!url) {
    url = (await promptServerUrl()) || DEFAULT_URL
    cfg.serverUrl = url
    saveConfig(cfg)
  }
  mainWindow = new BrowserWindow({
    width: 1440,
    height: 900,
    minWidth: 1100,
    minHeight: 700,
    title: 'Hanpei ERP',
    icon: path.join(__dirname, 'assets', 'icon.png'),
    webPreferences: {
      preload: path.join(__dirname, 'preload.js'),
      contextIsolation: true,
      nodeIntegration: false,
    },
  })
  buildMenu()

  // 外链交给系统浏览器
  mainWindow.webContents.setWindowOpenHandler(({ url: u }) => {
    if (/^https?:\/\//.test(u)) shell.openExternal(u)
    return { action: 'deny' }
  })

  try {
    await mainWindow.loadURL(url)
  } catch {
    /* 加载失败提示 */
  }
  mainWindow.webContents.on('did-fail-load', () => {
    mainWindow.loadURL(
      'data:text/html;charset=utf-8,' +
        encodeURIComponent(`<!doctype html><html><head><meta charset="utf-8"></head>
        <body style="font-family:'Microsoft YaHei',sans-serif;display:flex;align-items:center;justify-content:center;height:100vh;background:#F1F5F9">
        <div style="text-align:center"><h2>无法连接 ERP 服务器</h2>
        <p style="color:#64748B">地址：${url}</p>
        <p style="color:#64748B">请检查服务器是否已启动、网络是否可达，或在菜单「文件 → 服务器设置」中修改地址。</p>
        <button onclick="location.reload()" style="height:36px;padding:0 20px;border:0;border-radius:8px;background:#2563EB;color:#fff;cursor:pointer">重试</button></div></body></html>`)
    )
  })
  mainWindow.on('closed', () => (mainWindow = null))
}

app.whenReady().then(createWindow)
app.on('window-all-closed', () => {
  if (process.platform !== 'darwin') app.quit()
})
app.on('activate', () => {
  if (BrowserWindow.getAllWindows().length === 0) createWindow()
})
