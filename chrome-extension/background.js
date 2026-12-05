/* 右键"存入 Hanpei ERP"：把选中文字暂存，打开剪藏面板自动解析 */
chrome.runtime.onInstalled.addListener(() => {
  chrome.contextMenus.create({
    id: 'hanpei-clip',
    title: '存入 Hanpei ERP 名录（选中文字）',
    contexts: ['selection']
  })
})

chrome.contextMenus.onClicked.addListener((info, tab) => {
  if (info.menuItemId === 'hanpei-clip') {
    chrome.storage.session.set({ clipText: info.selectionText || '' })
    chrome.action.openPopup().catch(() => {
      /* 某些浏览器不允许后台打开弹窗，点击图标即可看到选中内容已带入 */
    })
  }
})
