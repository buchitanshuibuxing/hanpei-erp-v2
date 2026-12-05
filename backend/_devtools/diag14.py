import os
import subprocess

o = open(r"C:\harness\new-erp\backend\app\api\orders.py", encoding="utf-8", errors="replace").read().splitlines()
print("== update_batch 852-872 ==")
for i in range(851, 872):
    s = "".join(ch if (ord(ch) < 128 or 0x4E00 <= ord(ch) <= 0x9FFF) else "[X]" for ch in o[i])
    print(i + 1, s[:118])
print("== import opening aliases 424-448 ==")
for i in range(423, 449):
    s = "".join(ch if (ord(ch) < 128 or 0x4E00 <= ord(ch) <= 0x9FFF) else "[X]" for ch in o[i])
    print(i + 1, s[:118])
