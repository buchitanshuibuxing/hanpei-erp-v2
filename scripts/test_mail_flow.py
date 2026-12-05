import os
import sys
"""邮件集成测试：本地 SMTP 模拟服务器 + 配置/发送/归档/友好报错。用法：python test_mail_flow.py"""
import json
import socket
import threading
import time
import urllib.error
import urllib.request

BASE = os.environ.get("ERP_BASE_URL", "http://127.0.0.1:8008")
SMTP_PORT = 2525
received = []


class MiniSMTP(threading.Thread):
    """最小 SMTP 服务端（明文模式），供测试真实 smtplib 发送路径。"""

    daemon = True

    def run(self):
        srv = socket.socket()
        srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        srv.bind(("127.0.0.1", SMTP_PORT))
        srv.listen(5)
        while True:
            conn, _ = srv.accept()
            threading.Thread(target=self.handle, args=(conn,), daemon=True).start()

    def handle(self, conn):
        try:
            conn.sendall(b"220 mini ESMTP\r\n")
            data_mode = False
            buf = b""
            msg = b""
            while True:
                chunk = conn.recv(4096)
                if not chunk:
                    break
                buf += chunk
                while b"\r\n" in buf:
                    line, buf = buf.split(b"\r\n", 1)
                    if data_mode:
                        if line == b".":
                            data_mode = False
                            received.append(msg.decode("utf-8", errors="replace"))
                            conn.sendall(b"250 OK\r\n")
                        else:
                            msg += line + b"\r\n"
                        continue
                    cmd = line.upper()
                    if cmd.startswith(b"HELO") or cmd.startswith(b"EHLO"):
                        conn.sendall(b"250 mini\r\n")
                    elif cmd.startswith(b"MAIL") or cmd.startswith(b"RCPT"):
                        conn.sendall(b"250 OK\r\n")
                    elif cmd.startswith(b"DATA"):
                        data_mode = True
                        msg = b""
                        conn.sendall(b"354 End with .\r\n")
                    elif cmd.startswith(b"QUIT"):
                        conn.sendall(b"221 bye\r\n")
                        conn.close()
                        return
                    else:
                        conn.sendall(b"250 OK\r\n")
        except Exception:
            pass


def call(path, method="GET", body=None, token=None):
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(BASE + path, data=data, method=method)
    req.add_header("Content-Type", "application/json")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(req) as resp:
        return json.loads(resp.read())


def main():
    MiniSMTP().start()
    time.sleep(0.3)
    token = call("/api/auth/login", "POST", {"username": "admin", "password": "admin123"})["access_token"]

    # 1. 保存邮箱配置（指向本地模拟服务器，明文模式）
    cfg = call("/api/mail/config", "POST", {
        "mail_from": "sales@hanpei.com",
        "smtp_host": "127.0.0.1",
        "smtp_port": str(SMTP_PORT),
        "smtp_ssl": "2",
        "mail_signature": "Best Regards, Hanpei Auto Parts",
    }, token)
    assert cfg["mail_from"] == "sales@hanpei.com" and cfg["smtp_password"] == ""
    print("mail config saved")

    # 2. 连接测试（SMTP 通，IMAP 未配置）
    r = call("/api/mail/test", "POST", token=token)
    print(f"test: smtp={r['smtp']} imap={r['imap']}")
    assert "OK" in r["smtp"]

    # 3. 发送 → 归档 → 模拟服务器收到
    s = call("/api/mail/send", "POST", {
        "to": "client@example.com",
        "subject": "Quotation QT-TEST 25100-03011",
        "body": "Dear Sir, please find our quotation.",
        "customer_id": 1,
    }, token)
    assert s["status"] == "SENT" and len(received) == 1
    assert "Quotation QT-TEST" in received[0] and "client@example.com" in received[0]
    print(f"smtp sent & archived: {s['status']}")

    # 4. 归档查询（关联客户，正文含签名）
    msgs = call("/api/mail/messages?customer_id=1", token=token)
    mine = next(m for m in msgs if m["subject"].startswith("Quotation"))
    assert "Hanpei Auto Parts" in mine["body_text"], "归档正文应带签名"
    print(f"archived messages for customer: {len(msgs)}")

    # 5. 未配置 IMAP 时同步 → 友好报错（400）
    try:
        call("/api/mail/sync", "POST", token=token)
        raise AssertionError("未配置 IMAP 应报错")
    except urllib.error.HTTPError as e:
        assert e.code == 400 and "IMAP" in json.loads(e.read())["detail"]
    print("imap missing -> friendly error ok")

    print("ALL OK - mail flow passed")


if __name__ == "__main__":
    main()
