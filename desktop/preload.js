// 渲染进程桥（保留扩展位：桌面端特有能力如打印/文件系统可在此暴露）
const { contextBridge } = require('electron')

contextBridge.exposeInMainWorld('hanpeiDesktop', {
  platform: process.platform,
  isDesktop: true,
})
