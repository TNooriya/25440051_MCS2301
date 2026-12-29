import sys
from dataclasses import dataclass

# ─────────────────────────────────────────
# 1. ERRORS
# ─────────────────────────────────────────
class ParseError(Exception):
    pass
class TypeErrorML(Exception):
    pass
class RuntimeErrorML(Exception):
    pass
# ─────────────────────────────────────────
# 2. LEXER (Tokenizer)
# ─────────────────────────────────────────
@dataclass
class Token:
    kind: str   # INT, BOOL, ID, KW, OP, EOF
    value: str
    line: int
    col: int

KEYWORDS = {"let", "fun", "in", "if", "then", "else", "and", "or", "not", "true", "false"}

def tokenize(source: str):
    tokens = []
    i = 0
    line = 1
    col = 1
    n = len(source)

    while i < n:
        ch = source[i]

        # Skip whitespace
        if ch in " \t\r":
            i += 1
            col += 1
            continue
        if ch == "\n":
            i += 1
            line += 1
            col = 1
            continue

        # Skip # comments (useful for # expect lines in tests/)
        if ch == "#":
            while i < n and source[i] != "\n":
                i += 1
            continue

        # Integer literals
        if ch.isdigit():
            start_col = col
            start = i
            while i < n and source[i].isdigit():
                i += 1
                col += 1
            tokens.append(Token("INT", source[start:i], line, start_col))
            continue

        # Identifiers and keywords
        if ch.isalpha():
            start_col = col
            start = i
            while i < n and (source[i].isalnum() or source[i] == "_"):
                i += 1
                col += 1
            word = source[start:i]
            if word in ("true", "false"):
                tokens.append(Token("BOOL", word, line, start_col))
            elif word in KEYWORDS:
                tokens.append(Token("KW", word, line, start_col))
            else:
                tokens.append(Token("ID", word, line, start_col))
            continue

        # Two-character operator ==
        if ch == "=" and i + 1 < n and source[i + 1] == "=":
            tokens.append(Token("OP", "==", line, col))
            i += 2
            col += 2
            continue

        # Single-character operators and punctuation
        if ch in "+-*/%^<=(),":
            tokens.append(Token("OP", ch, line, col))
            i += 1
            col += 1
            continue

        raise ParseError(f"PARSE ERROR at {line}:{col}: unexpected character '{ch}'")

    tokens.append(Token("EOF", "EOF", line, col))
    return tokens

# ─────────────────────────────────────────
# 3. AST NODES
# ─────────────────────────────────────────
@dataclass
class IntLit:
    value: int
    def to_sexp(self): return str(self.value)

@dataclass
class BoolLit:
    value: bool
    def to_sexp(self): return "true" if self.value else "false"

@dataclass
class Var:
    name: str
    def to_sexp(self): return self.name

@dataclass
class BinOp:
    op: str
    left: object
    right: object
    def to_sexp(self): return f"({self.op} {self.left.to_sexp()} {self.right.to_sexp()})"

@dataclass
class NotOp:
    expr: object
    def to_sexp(self): return f"(not {self.expr.to_sexp()})"

@dataclass
class Let:
    name: str
    val: object
    body: object
    def to_sexp(self): return f"(let {self.name} {self.val.to_sexp()} {self.body.to_sexp()})"

@dataclass
class If:
    cond: object
    then_b: object
    else_b: object
    def to_sexp(self): return f"(if {self.cond.to_sexp()} {self.then_b.to_sexp()} {self.else_b.to_sexp()})"

@dataclass
class Fun:
    name: str
    param: str
    body: object
    in_expr: object
    def to_sexp(self): return f"(fun {self.name} {self.param} {self.body.to_sexp()} {self.in_expr.to_sexp()})"

@dataclass
class Call:
    name: str
    arg: object
    def to_sexp(self): return f"(call {self.name} {self.arg.to_sexp()})"

@dataclass
class Max:
    left: object
    right: object
    def to_sexp(self): return f"(max {self.left.to_sexp()} {self.right.to_sexp()})"

# ─────────────────────────────────────────
# 4. RECURSIVE-DESCENT PARSER
# ─────────────────────────────────────────
class Parser:
    def __init__(self, tokens):
        self.tokens = tokens
        self.pos = 0

    def peek(self):
        return self.tokens[self.pos]

    def advance(self):
        tok = self.tokens[self.pos]
        self.pos += 1
        return tok

    def expect(self, kind, value=None):
        tok = self.peek()
        if tok.kind == kind and (value is None or tok.value == value):
            return self.advance()
        expected = value if value else kind
        raise ParseError(f"PARSE ERROR at {tok.line}:{tok.col}: expected {expected}")

    def parse(self):
        node = self.parse_expr()
        if self.peek().kind != "EOF":
            tok = self.peek()
            raise ParseError(f"PARSE ERROR at {tok.line}:{tok.col}: expected EOF")
        return node

    def parse_expr(self):
        tok = self.peek()
        if tok.kind == "KW" and tok.value == "let":
            self.advance()
            # let fun f(x) = body in e
            if self.peek().kind == "KW" and self.peek().value == "fun":
                self.advance()
                fname = self.expect("ID").value
                self.expect("OP", "(")
                param = self.expect("ID").value
                self.expect("OP", ")")
                self.expect("OP", "=")
                body = self.parse_expr()
                self.expect("KW", "in")
                in_expr = self.parse_expr()
                return Fun(fname, param, body, in_expr)
            # let x = e1 in e2
            name = self.expect("ID").value
            self.expect("OP", "=")
            val = self.parse_expr()
            self.expect("KW", "in")
            body = self.parse_expr()
            return Let(name, val, body)

        if tok.kind == "KW" and tok.value == "if":
            self.advance()
            cond = self.parse_expr()
            self.expect("KW", "then")
            then_b = self.parse_expr()
            self.expect("KW", "else")
            else_b = self.parse_expr()
            return If(cond, then_b, else_b)

        return self.parse_or()

    def parse_or(self):
        node = self.parse_and()
        while self.peek().kind == "KW" and self.peek().value == "or":
            op = self.advance().value
            node = BinOp(op, node, self.parse_and())
        return node

    def parse_and(self):
        node = self.parse_not()
        while self.peek().kind == "KW" and self.peek().value == "and":
            op = self.advance().value
            node = BinOp(op, node, self.parse_not())
        return node

    def parse_not(self):
        if self.peek().kind == "KW" and self.peek().value == "not":
            self.advance()
            return NotOp(self.parse_not())
        return self.parse_cmp()

    def parse_cmp(self):
        # Non-associative: use if, not while
        node = self.parse_add()
        if self.peek().kind == "OP" and self.peek().value in ("<", "=="):
            op = self.advance().value
            node = BinOp(op, node, self.parse_add())
        return node

    def parse_add(self):
        node = self.parse_mul()
        while self.peek().kind == "OP" and self.peek().value in ("+", "-"):
            op = self.advance().value
            node = BinOp(op, node, self.parse_mul())
        return node

    def parse_mul(self):
        # Left-associative *, /, %
        node = self.parse_pow()
        while self.peek().kind == "OP" and self.peek().value in ("*", "/", "%"):
            op = self.advance().value
            node = BinOp(op, node, self.parse_pow())
        return node

    def parse_pow(self):
        # Left-associative ^ (d1 = 1 is odd)
        node = self.parse_primary()
        while self.peek().kind == "OP" and self.peek().value == "^":
            op = self.advance().value
            node = BinOp(op, node, self.parse_primary())
        return node

    def parse_primary(self):
        tok = self.peek()

        if tok.kind == "INT":
            self.advance()
            return IntLit(int(tok.value))

        if tok.kind == "BOOL":
            self.advance()
            return BoolLit(tok.value == "true")

        if tok.kind == "ID":
            name = self.advance().value
            # Built-in max(e1, e2)
            if name == "max" and self.peek().kind == "OP" and self.peek().value == "(":
                self.advance()
                e1 = self.parse_expr()
                self.expect("OP", ",")
                e2 = self.parse_expr()
                self.expect("OP", ")")
                return Max(e1, e2)
            # Function call f(e)
            if self.peek().kind == "OP" and self.peek().value == "(":
                self.advance()
                arg = self.parse_expr()
                self.expect("OP", ")")
                return Call(name, arg)
            return Var(name)

        if tok.kind == "OP" and tok.value == "(":
            self.advance()
            node = self.parse_expr()
            self.expect("OP", ")")
            return node

        raise ParseError(f"PARSE ERROR at {tok.line}:{tok.col}: expected expression")
# ─────────────────────────────────────────
# 4b. TYPE CHECKER (Static Semantics)
# ─────────────────────────────────────────
def type_check(node, env):
    if isinstance(node, IntLit):
        return "int"

    if isinstance(node, BoolLit):
        return "bool"

    if isinstance(node, Var):
        if node.name not in env:
            raise TypeErrorML(f"TYPE ERROR: undeclared variable '{node.name}'")
        if env[node.name] == "fun":
            raise TypeErrorML(f"TYPE ERROR: function '{node.name}' used as a value")
        return env[node.name]

    if isinstance(node, NotOp):
        t = type_check(node.expr, env)
        if t != "bool":
            raise TypeErrorML(f"TYPE ERROR: 'not' requires bool operand, got {t}")
        return "bool"

    if isinstance(node, BinOp):
        lt = type_check(node.left, env)
        rt = type_check(node.right, env)
        if node.op in ("+", "-", "*", "/", "%", "^"):
            if lt != "int" or rt != "int":
                raise TypeErrorML(f"TYPE ERROR: operator '{node.op}' requires int operands, got {lt} and {rt}")
            return "int"
        if node.op in ("<", "=="):
            if lt != "int" or rt != "int":
                raise TypeErrorML(f"TYPE ERROR: operator '{node.op}' requires int operands, got {lt} and {rt}")
            return "bool"
        if node.op in ("and", "or"):
            if lt != "bool" or rt != "bool":
                raise TypeErrorML(f"TYPE ERROR: operator '{node.op}' requires bool operands, got {lt} and {rt}")
            return "bool"

    if isinstance(node, Max):
        lt = type_check(node.left, env)
        rt = type_check(node.right, env)
        if lt != "int" or rt != "int":
            raise TypeErrorML(f"TYPE ERROR: max() requires int arguments, got {lt} and {rt}")
        return "int"

    if isinstance(node, If):
        ct = type_check(node.cond, env)
        if ct != "bool":
            raise TypeErrorML(f"TYPE ERROR: if condition must be bool, got {ct}")
        t1 = type_check(node.then_b, env)
        t2 = type_check(node.else_b, env)
        if t1 != t2:
            raise TypeErrorML(f"TYPE ERROR: if branches must have same type, got {t1} and {t2}")
        return t1

    if isinstance(node, Let):
        vt = type_check(node.val, env)
        return type_check(node.body, {**env, node.name: vt})

    if isinstance(node, Fun):
        # All functions are int -> int and non-recursive
        body_env = {**env, node.param: "int"}
        ret = type_check(node.body, body_env)
        if ret != "int":
            raise TypeErrorML(f"TYPE ERROR: function '{node.name}' must return int, got {ret}")
        return type_check(node.in_expr, {**env, node.name: "fun"})

    if isinstance(node, Call):
        if node.name not in env or env[node.name] != "fun":
            raise TypeErrorML(f"TYPE ERROR: undeclared function '{node.name}'")
        at = type_check(node.arg, env)
        if at != "int":
            raise TypeErrorML(f"TYPE ERROR: function '{node.name}' expects int argument, got {at}")
        return "int"
    # ─────────────────────────────────────────
# 4c. INTERPRETER (Dynamic Semantics)
# ─────────────────────────────────────────
def eval_expr(node, env, scope="static"):
    if isinstance(node, IntLit):
        return node.value

    if isinstance(node, BoolLit):
        return node.value

    if isinstance(node, Var):
        return env[node.name]

    if isinstance(node, NotOp):
        return not eval_expr(node.expr, env, scope)

    if isinstance(node, Max):
        return max(
            eval_expr(node.left, env, scope),
            eval_expr(node.right, env, scope),
        )

    if isinstance(node, BinOp):
        a = eval_expr(node.left, env, scope)
        b = eval_expr(node.right, env, scope)
        if node.op == "+": return a + b
        if node.op == "-": return a - b
        if node.op == "*": return a * b
        if node.op == "/":
            if b == 0:
                raise RuntimeErrorML("RUNTIME ERROR: division by zero")
            # Round toward zero (unlike Python's //)
            return int(a / b)
        if node.op == "%":
            if b == 0:
                raise RuntimeErrorML("RUNTIME ERROR: modulo by zero")
            # Remainder of division rounded toward zero, keeping sign of a
            return a - b * int(a / b)
        if node.op == "^":
            if b < 0:
                raise RuntimeErrorML("RUNTIME ERROR: negative exponent")
            return a ** b
        if node.op == "<": return a < b
        if node.op == "==": return a == b
        if node.op == "and": return a and b
        if node.op == "or": return a or b

    if isinstance(node, If):
        cond = eval_expr(node.cond, env, scope)
        return eval_expr(node.then_b if cond else node.else_b, env, scope)

    if isinstance(node, Let):
        val = eval_expr(node.val, env, scope)
        return eval_expr(node.body, {**env, node.name: val}, scope)

    if isinstance(node, Fun):
        closure = ("closure", node.param, node.body, env.copy())
        return eval_expr(node.in_expr, {**env, node.name: closure}, scope)

    if isinstance(node, Call):
        _, param, body, def_env = env[node.name]
        arg_val = eval_expr(node.arg, env, scope)
        base_env = def_env if scope == "static" else env
        return eval_expr(body, {**base_env, param: arg_val}, scope)
# ─────────────────────────────────────────
# 5. CLI
# ─────────────────────────────────────────
def main():
    if len(sys.argv) < 3:
        print("Usage: python minilang.py <ast|check|run> FILE [--scope=static|dynamic]")
        sys.exit(1)

    cmd = sys.argv[1]
    filename = sys.argv[2]

    with open(filename, "r", encoding="utf-8") as f:
        code = f.read()

    try:
        tokens = tokenize(code)
        ast = Parser(tokens).parse()
        if cmd == "ast":
            print(ast.to_sexp())
            return
        type_check(ast, {})
        if cmd == "check":
            print("OK")
            return
        if cmd == "run":
            scope = "static"
            if len(sys.argv) > 3 and sys.argv[3].startswith("--scope="):
                scope = sys.argv[3].split("=")[1]
            result = eval_expr(ast, {}, scope)
            if isinstance(result, bool):
                print("true" if result else "false")
            else:
                print(result)
            return
        raise RuntimeErrorML(f"Unknown command: {cmd}")
    except (ParseError, TypeErrorML, RuntimeErrorML) as e:
        print(e)
        sys.exit(1)

if __name__ == "__main__":
    main()