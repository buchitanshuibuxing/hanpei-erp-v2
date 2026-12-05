import ast

snippet = '''def f(
    a: int = 1,
):
    """客户期初导入：列支持 名称/阿语名。"""
    X = 1
'''
try:
    ast.parse(snippet)
    print("minimal parse OK")
except SyntaxError as e:
    print("minimal parse FAIL", e.msg, e.lineno, e.offset)
