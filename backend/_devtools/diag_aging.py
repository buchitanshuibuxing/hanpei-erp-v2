import os

lines = open(r"C:\harness\new-erp\scripts\test_aging.py", encoding="utf-8").read().splitlines()
out = open(r"C:\harness\new-erp\output\aging_lines.txt", "w", encoding="utf-8")
for i in range(44, 62):
    out.write(f"{i + 1}: {lines[i]}\n")
out.close()
print("ok")
