"""在具体前态上求值导出的布尔、位向量、枚举及字节数组主迹。"""
from dataclasses import dataclass

from smt import SYMBOL, assertion, commands, parse

UNK = None


@dataclass(frozen=True, slots=True)
class Bits:
    v: int
    w: int

    def __post_init__(self):
        object.__setattr__(self, "v", self.v & ((1 << self.w) - 1))

    def s(self):
        return self.v - (1 << self.w) if self.v >> (self.w - 1) else self.v


@dataclass(frozen=True, slots=True)
class Array:
    bytes: dict
    default: int | None

    def read(self, address):
        value = self.bytes.get(address, self.default)
        return UNK if value is UNK else Bits(value, 8)

    def store(self, address, value):
        return Array({**self.bytes, address: value}, self.default)


class Context:
    def __init__(self):
        self.env = {}
        self.unsupported = set()

    def ev(self, expr):
        if isinstance(expr, str):
            if SYMBOL.fullmatch(expr):
                return self.env.get(expr)
            if expr.startswith(("#x", "#b")):
                radix = 16 if expr[1] == "x" else 2
                return Bits(int(expr[2:], radix), (4 if radix == 16 else 1) * (len(expr) - 2))
            if expr in ("true", "false"):
                return expr == "true"
            if expr.startswith("|"):
                return ("enum", expr[1:-1])
            self.unsupported.add(expr)
            return UNK

        op, *children = expr
        if op == "ite":
            cond = self.ev(children[0])
            if cond is not UNK:
                return self.ev(children[1 if cond else 2])
            a, b = (self.ev(x) for x in children[1:])
            return a if a == b else UNK
        if op in ("and", "or", "=>"):
            if op == "=>":
                vals = (self.ev(x) for x in (("not", children[0]), children[1]))
            else:
                vals = (self.ev(x) for x in children)
            short = op != "and"
            known = True
            for value in vals:
                if value is short:
                    return short
                known &= value is not UNK
            return not short if known else UNK
        if op == "=" and len(children) == 2 and children[0] == children[1]:
            return True

        args = [self.ev(arg) for arg in children]
        if not args:
            self.unsupported.add(op)
            return UNK
        if args[0] is UNK:
            return UNK
        a = args[0]
        if op == "not":
            return not a
        if isinstance(op, tuple):
            match op:
                case ("_", "extract", hi, lo):
                    return Bits(a.v >> int(lo), int(hi) - int(lo) + 1)
                case ("_", "zero_extend", n):
                    return Bits(a.v, a.w + int(n))
                case ("_", "sign_extend", n):
                    return Bits(a.s(), a.w + int(n))
        if op == "store" and args[1] is not UNK:
            return a.store(args[1].v, UNK if args[2] is UNK else args[2].v)
        if any(value is UNK for value in args):
            return UNK
        if op == "select":
            return a.read(args[1].v)
        if op == "=":
            if any(isinstance(arg, Array) for arg in args):
                return UNK
            return all(a == b for b in args[1:])
        if op == "distinct":
            if any(isinstance(arg, Array) for arg in args):
                return UNK
            return len(set(args)) == len(args)
        if op == "xor":
            return sum(args) % 2 == 1
        if op == "bvnot":
            return Bits(~a.v, a.w)
        if op == "bvneg":
            return Bits(-a.v, a.w)
        if op == "concat":
            b = args[1]
            return Bits((a.v << b.w) | b.v, a.w + b.w)
        if isinstance(op, str) and op[:3] in ("bvu", "bvs") and op[3:] in (
            "lt", "le", "gt", "ge", "div", "rem", "mod"
        ):
            b = args[1]
            x, y = (a.s(), b.s()) if op[2] == "s" else (a.v, b.v)
            match op[3:]:
                case "lt": return x < y
                case "le": return x <= y
                case "gt": return x > y
                case "ge": return x >= y
                case "div" | "rem" | "mod":
                    if y == 0:
                        result = (1 if x < 0 else -1) if op.endswith("div") else x
                    else:
                        q = abs(x) // abs(y)
                        q = -q if (x < 0) != (y < 0) else q
                        result = q if op.endswith("div") else (x % y if op.endswith("mod") else x - q * y)
                    return Bits(result, a.w)
        if isinstance(op, str) and op in BIT_BINARY:
            b = args[1]
            return Bits(BIT_BINARY[op](a, b), a.w)
        self.unsupported.add(op)
        return UNK


BIT_BINARY = {
    "bvadd": lambda a, b: a.v + b.v,
    "bvsub": lambda a, b: a.v - b.v,
    "bvmul": lambda a, b: a.v * b.v,
    "bvand": lambda a, b: a.v & b.v,
    "bvor": lambda a, b: a.v | b.v,
    "bvxor": lambda a, b: a.v ^ b.v,
    "bvnand": lambda a, b: ~(a.v & b.v),
    "bvnor": lambda a, b: ~(a.v | b.v),
    "bvxnor": lambda a, b: ~(a.v ^ b.v),
    "bvshl": lambda a, b: a.v << b.v if b.v < a.w else 0,
    "bvlshr": lambda a, b: a.v >> b.v if b.v < a.w else 0,
    "bvashr": lambda a, b: a.s() >> min(b.v, a.w),
}


def disjuncts(expr):
    if isinstance(expr, tuple) and expr[0] == "or":
        for arg in expr[1:]:
            yield from disjuncts(arg)
    else:
        yield expr


def equality_assignment(expr, declared):
    if isinstance(expr, tuple) and len(expr) == 3 and expr[0] == "=":
        for symbol, rhs in (expr[1:], expr[:0:-1]):
            if isinstance(symbol, str) and symbol in declared:
                return symbol, rhs
    return None


def assignment_targets(expr, declared):
    assignment = equality_assignment(expr, declared)
    if assignment:
        yield assignment[0]
    elif isinstance(expr, tuple):
        if expr[0] in ("and", "or"):
            for child in expr[1:]:
                yield from assignment_targets(child, declared)
        elif expr[0] == "=>":
            yield from assignment_targets(expr[2], declared)


def bind_assertion(ctx, expr, declared, witness=False):
    """按已知守卫传播等式。见证阶段也可为有限值域选择成员。"""
    if isinstance(expr, str):
        return
    op, *args = expr
    if op == "=" and len(args) == 2:
        for symbol, rhs in (args, args[::-1]):
            if isinstance(symbol, str) and symbol in declared and ctx.env.get(symbol) is UNK:
                value = ctx.ev(rhs)
                if value is not UNK:
                    ctx.env[symbol] = value
                    return
    elif op == "and":
        for item in args:
            if ctx.ev(item) is UNK:
                bind_assertion(ctx, item, declared, witness)
    elif op == "or":
        candidates = [item for item in disjuncts(expr) if ctx.ev(item) is not False]
        if len(candidates) == 1:
            bind_assertion(ctx, candidates[0], declared, witness)
        elif witness and candidates:
            assignments = [equality_assignment(item, declared) for item in candidates]
            if all(assignments):
                symbol = assignments[0][0]
                values = [ctx.ev(rhs) for _, rhs in assignments]
                if ctx.env.get(symbol) is UNK and all(name == symbol for name, _ in assignments):
                    candidate = next((value for value in values if value is not UNK), UNK)
                    if candidate is not UNK:
                        ctx.env[symbol] = candidate
    elif op == "=>" and ctx.ev(args[0]) is True:
        bind_assertion(ctx, args[1], declared, witness)


def scalar(value):
    if "bits" in value:
        return Bits(int(value["bits"] or "0", 2), len(value["bits"]))
    if "bool" in value:
        return value["bool"]
    if "enum" in value:
        return ("enum", value["enum"])
    if "i64" in value:
        return Bits(int(value["i64"]), 64)
    if "i128" in value:
        return Bits(int(value["i128"]), 128)
    raise ValueError(f"无法将前态值绑定到 SMT 符号 {value}")


def bind_pre(dag, ref, ctx, declared, checks, errors, name):
    if "smtlib" in dag:
        expr = parse(dag["smtlib"])
        actual = scalar(ref)
        if isinstance(expr, str) and expr in declared:
            if expr in ctx.env and ctx.env[expr] != actual:
                errors.append(name)
            ctx.env[expr] = actual
        else:
            checks.append((name, expr, actual))
    elif any(key in dag for key in ("discriminant", "guarded", "formatted_string", "string_concat")):
        checks.append((name, dag, ref))
    elif "struct" in dag and ref.get("struct", {}).keys() == dag["struct"].keys():
        for key, child in dag["struct"].items():
            bind_pre(child, ref["struct"][key], ctx, declared, checks, errors, f"{name}.{key}")
    elif any(key in dag for key in ("vector", "list")):
        key = "vector" if "vector" in dag else "list"
        if len(dag[key]) != len(ref.get(key, [])) or key not in ref:
            errors.append(name)
        else:
            for i, (a, b) in enumerate(zip(dag[key], ref[key])):
                bind_pre(a, b, ctx, declared, checks, errors, f"{name}[{i}]")
    elif "ctor" in dag and ref.get("ctor") == dag["ctor"]:
        bind_pre(dag["value"], ref["value"], ctx, declared, checks, errors, name)
    elif dag != ref:
        errors.append(name)
    return True


def concrete(node, ctx, constructors, unknown, name):
    if "guarded" in node:
        guarded = node["guarded"]
        selected = ctx.ev(parse(guarded["condition"]["smtlib"]))
        if selected is UNK:
            unknown.append(name)
            return None
        return concrete(guarded["then" if selected else "else"], ctx, constructors, unknown, name)
    if "formatted_string" in node:
        text = node["formatted_string"]
        bits = ctx.ev(parse(text["bits"]["smtlib"]))
        length = text["length"]
        length = ctx.ev(parse(length["smtlib"])) if length is not None else Bits(text["width"], 128)
        if bits is UNK or length is UNK:
            unknown.append(name)
            return None
        if bits.w != text["width"] or length.v > bits.w:
            raise ValueError("格式化文本的位向量宽度无效")
        bits = Bits(bits.v, length.v)
        match text["format"]:
            case "Bits":
                if bits.w % 4 == 0:
                    rendered = "0x" + (f"{bits.v:0{bits.w // 4}X}" if bits.w else "")
                else:
                    rendered = f"0b{bits.v:0{bits.w}b}"
            case "Hex":
                rendered = hex(bits.v)
            case "Decimal":
                rendered = str(bits.s() if bits.w else 0)
            case _:
                raise ValueError("未知的文本格式")
        return {"string": rendered}
    if "string_concat" in node:
        parts = [concrete(part, ctx, constructors, unknown, name) for part in node["string_concat"]]
        return None if any(part is None for part in parts) else {"string": "".join(part["string"] for part in parts)}
    if "smtlib" in node:
        value = ctx.ev(parse(node["smtlib"]))
        if value is UNK:
            unknown.append(name)
            return None
        if isinstance(value, Bits):
            return {"bits": format(value.v, f"0{value.w}b")}
        if isinstance(value, bool):
            return {"bool": value}
        if isinstance(value, tuple) and value[0] == "enum":
            return {"enum": value[1]}
        unknown.append(name)
        return None
    if "discriminant" in node:
        val = ctx.ev(parse(node["discriminant"]["smtlib"]))
        if not isinstance(val, Bits) or constructors.get(val.v) not in node["possibilities"]:
            unknown.append(name)
            return None
        ctor = constructors[val.v]
        return {"ctor": ctor, "value": concrete(node["possibilities"][ctor], ctx, constructors, unknown, name)}
    if "struct" in node:
        return {"struct": {k: concrete(v, ctx, constructors, unknown, f"{name}.{k}")
                           for k, v in node["struct"].items()}}
    for seq in ("list", "vector"):
        if seq in node:
            return {seq: [concrete(v, ctx, constructors, unknown, f"{name}[{i}]")
                          for i, v in enumerate(node[seq])]}
    if "ctor" in node:
        return {"ctor": node["ctor"], "value": concrete(node["value"], ctx, constructors, unknown, name)}
    return node


class Program:
    def __init__(self, state, trace, constructors, memory_array=None, default_byte=None, terminal="Normal"):
        self.state = state
        self.constructors = constructors
        self.memory_array = memory_array
        self.default_byte = default_byte
        self.terminal = terminal
        self.defs = []
        self.assertions = []
        self.declared = {}
        enums = {}
        for line in commands(trace):
            if line.startswith("(assert "):
                expr = parse(assertion(line))
                self.defs.append((None, expr))
                self.assertions.append(expr)
            elif line.startswith("(declare-const "):
                _, symbol, sort = parse(line)
                if sort == "Bool":
                    default = False
                elif isinstance(sort, tuple) and sort[:2] == ("_", "BitVec"):
                    default = Bits(0, int(sort[2]))
                else:
                    default = enums.get(sort)
                self.declared[symbol] = default
            elif line.startswith("(define-const "):
                _, symbol, _, body = parse(line)
                self.defs.append((symbol, body))
            elif line.startswith("(declare-datatypes "):
                _, sorts, definitions = parse(line)
                for (name, _), members in zip(sorts, definitions, strict=True):
                    if members:
                        enums[name] = ("enum", members[0][0][1:-1])
            elif not line.startswith(("(declare-datatype ", "(declare-fun ")):
                raise ValueError(f"不支持的主迹命令 {line[:80]}")
        if memory_array is not None and memory_array not in self.declared:
            raise ValueError(f"主迹未声明内存数组 {memory_array}")

    def execute(self, ctx, witness=False):
        for symbol, expr in self.defs:
            if symbol is None:
                if ctx.ev(expr) is UNK:
                    bind_assertion(ctx, expr, self.declared, witness)
            elif ctx.env.get(symbol) is UNK:
                ctx.env[symbol] = ctx.ev(expr)

    def complete(self, ctx, unknown):
        """为未观测的内部变量构造具体见证，逐条复核原断言。"""
        targets = {name for index in unknown for name in assignment_targets(self.assertions[index], self.declared)}
        attempt = Context()
        attempt.env = dict(ctx.env)
        for name, value in self.declared.items():
            if name not in targets and attempt.env.get(name) is UNK and value is not UNK:
                attempt.env[name] = value
        self.execute(attempt, witness=True)
        return [index for index, expr in enumerate(self.assertions) if attempt.ev(expr) is not True]

    def check(self, reference):
        ctx = Context()
        state = self.state
        pre = reference["pre_registers"]
        post = reference["post_registers"]
        checks, invalid, uncertain = [], [], []
        if self.memory_array is not None:
            memory = {row["address"]: row["value"] for row in reference["pre_memory"] if row["value"] is not None}
            ctx.env[self.memory_array] = Array(memory, self.default_byte)
        for name, val in state["pre"].items():
            if name in pre and not bind_pre(val, pre[name], ctx, self.declared, checks, invalid, name):
                uncertain.append(name)
        self.execute(ctx)
        false, unknown = [], []
        for index, expr in enumerate(self.assertions):
            value = ctx.ev(expr)
            if value is False:
                false.append(index)
            elif value is UNK:
                unknown.append(index)
        for name, expr, expected in checks:
            if isinstance(expr, dict):
                before = len(uncertain)
                value = concrete(expr, ctx, self.constructors, uncertain, name)
                if len(uncertain) != before:
                    continue
            else:
                value = ctx.ev(expr)
            if value is UNK:
                uncertain.append(name)
            elif value != expected:
                invalid.append(name)

        record = {"sample_id": reference["sample_id"], "source": reference.get("_source"),
                  "expected_rejected": reference.get("expected_rejected", False),
                  "false_assertions": false, "unknown_assertions": unknown, "invalid_pre": invalid}
        if invalid or false:
            return {**record, "status": "rejected" if false and not invalid else "invalid_pre"}

        differences = []
        if self.terminal != reference.get("terminal", "Normal"):
            differences.append("terminal")
        for name, node in state["post"].items():
            expected = post.get(name, pre.get(name))
            if expected is None:
                uncertain.append(f"post:{name}")
                continue
            value = concrete(node, ctx, self.constructors, uncertain, name)
            if value != expected:
                differences.append(f"post:{name}")
        differences.extend(f"post:{name}" for name in sorted(post.keys() - state["post"].keys())
                           if name not in pre or pre[name] != post[name])
        if concrete(state["result"], ctx, self.constructors, uncertain, "result") != reference["result"]:
            differences.append("result")

        footprint, writes, memory_events = set(), {}, []
        memory = {row["address"]: row["value"] for row in reference["pre_memory"]}
        for event in state["memory"]:
            label = f"memory:{event['index']}"
            active = ctx.ev(parse(event["active"]["smtlib"]))
            if active is UNK:
                uncertain.append(label)
            if not active:
                continue
            address = concrete(event["address"], ctx, self.constructors, uncertain, label + ".address")
            data = concrete(event["data"], ctx, self.constructors, uncertain, label + ".data")
            if address is None or data is None:
                continue
            address, data = (int(value["bits"], 2) for value in (address, data))
            count = event["bytes"]
            memory_events.append([event["kind"], address, count, data])
            for offset in range(count):
                current = address + offset
                footprint.add(current)
                actual = (data >> (8 * offset)) & 255
                if event["kind"] == "write":
                    writes[current] = actual
                elif "memory_events" not in reference:
                    expected = writes.get(current, memory.get(current))
                    if expected is not None and actual != expected:
                        differences.append(f"read:{current:#x}")
        if "memory_events" in reference:
            if memory_events != reference["memory_events"]:
                differences.append("memory_events")
        else:
            if footprint != memory.keys():
                differences.append("memory_footprint")
            expected = {row["address"]: row["value"] for row in reference["post_memory"]}
            differences.extend(f"memory:{address:#x}" for address, val in sorted(writes.items())
                               if expected.get(address) != val)

        unresolved = self.complete(ctx, unknown) if unknown and not uncertain else unknown
        status = "unknown" if unresolved or uncertain else ("difference" if differences else "match")
        return {**record, "status": status, "differences": differences,
                "unknown_values": uncertain, "unsupported": sorted(ctx.unsupported, key=str),
                "witness_unresolved": unresolved,
                "memory_events": len(memory_events)}
