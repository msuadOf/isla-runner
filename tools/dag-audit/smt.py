"""读取 isarch 逐行导出的 SMT-LIB2 主迹。"""
import re

TOKEN = re.compile(r'\|[^|]*\||\(|\)|[^\s()]+')
SYMBOL = re.compile(r"v[0-9]+$")


def parse(text):
    stack = [[]]
    for token in TOKEN.findall(text):
        if token == "(":
            stack.append([])
        elif token == ")":
            stack[-2].append(tuple(stack.pop()))
        else:
            stack[-1].append(token)
    if len(stack) != 1 or len(stack[0]) != 1:
        raise ValueError(f"SMT 表达式格式无效 {text[:100]}")
    return stack[0][0]


def commands(lines):
    for line in lines:
        line = line.strip()
        if not line or line.startswith(";"):
            continue
        yield line


def assertion(value):
    if not value.startswith("(assert ") or not value.endswith(")"):
        raise ValueError("需要一条完整的 SMT 断言")
    return value[8:-1]


def companion(dag, prefix, extension):
    if not dag.name.startswith("dag-") or dag.suffix != ".json":
        raise ValueError("DAG 文件名必须形如 dag-签名.json")
    return dag.with_name(f"{prefix}-{dag.stem[4:]}.{extension}")
