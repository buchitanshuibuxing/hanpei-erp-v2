"""询价单识别：PDF 文本解析（本地）+ 图片 OCR（可插拔外部 API 适配层）。"""
import re
import json
import urllib.request

OE_RE = re.compile(r"(?<![0-9A-Z])(\d{4,6}[-_ ]?[0-9A-Z]{3,7})(?![0-9A-Z])")
QTY_RE = re.compile(r"(?:x|qty|quantity|数量|pcs|pc|套|只|个)\D{0,6}?(\d+)|(\d+)\s*(?:pcs|pc|套|只|个)", re.I)


def extract_pdf_text(file_bytes: bytes) -> str:
    """数字型 PDF 提取文本（扫描件走 OCR 适配层）。"""
    import io

    from pypdf import PdfReader

    reader = PdfReader(io.BytesIO(file_bytes))
    return "\n".join((page.extract_text() or "") for page in reader.pages)


def parse_inquiry_lines(text: str) -> list[dict]:
    """从询价单文本解析 OE/数量/品名行。支持 'OE x qty'、'OE qty pcs'、'品名 OE 数量'。"""
    rows = []
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        m = OE_RE.search(line)
        if not m:
            continue
        oe = m.group(1)
        qty = None
        qm = QTY_RE.search(line)
        if qm:
            qty = float(qm.group(1) or qm.group(2))
        if qty is None:
            # 行内最后一个独立数字视为数量
            nums = re.findall(r"(?<![\d\-\.])\d{1,5}(?![\d\-\.])", line.replace(m.group(1), ""))
            if nums:
                qty = float(nums[-1])
        name = OE_RE.sub("", line)
        name = re.sub(r"[xX×]?\s*\d+(\.\d+)?\s*(pcs|pc|套|只|个)?", " ", name, flags=re.I)
        name = re.sub(r"[,:;，；、\-–—|]+", " ", name).strip()
        rows.append({"oe_no": oe, "qty": qty or 1, "name": name[:100]})
    return rows


def ocr_image(file_bytes: bytes, api_url: str, api_key: str) -> str:
    """OCR 适配层：调用外部 OCR API（通用 HTTP JSON 协议），未配置则提示。"""
    if not api_url:
        raise RuntimeError(
            "图片询价单需要 OCR 服务：请在 系统管理 → OCR 配置 中填 API 地址"
            "（通用协议：POST multipart file → {\"text\": \"...\"}）；PDF 询价单可直接识别无需 OCR"
        )
    import base64

    payload = json.dumps({"image_base64": base64.b64encode(file_bytes).decode()}).encode()
    req = urllib.request.Request(
        api_url,
        data=payload,
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {api_key}"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = json.loads(resp.read())
    return data.get("text", "")
