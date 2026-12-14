"""Проверка имен и типов в AST из HW2."""
ERROR = '<error>'


def unify(a, b):
    # Для конкретных типов унификация сводится к равенству.
    if ERROR in (a, b):
        return ERROR
    return a if a == b else None


class Semantic:
    def __init__(self, legacy=False):
        self.legacy = legacy
        self.functions = {}
        self.formulas = {}
        self.in_predicate = False
        self.scopes = []
        self.errors = []
        self.pending = []
        self.readonly = set()

    def error(self, node, message):
        self.errors.append((node.line, node.col, message))

    def check(self, node, actual, expected):
        if unify(actual, expected) is None:
            self.error(node, f'ожидался тип {expected}, получен {actual}')
            return False
        return ERROR not in (actual, expected)

    def lookup(self, name):
        for scope in reversed(self.scopes):
            if name in scope:
                return scope
        return None

    def declare(self, node, name):
        if name in self.scopes[-1]:
            self.error(node, f'повторное объявление {name}')
        else:
            self.scopes[-1][name] = node

    def run(self, ast):
        # Сначала собираем сигнатуры, затем проверяем тела.
        for fn in ast.fields['functions']:
            f = fn.fields
            name = f['name']
            signature = ([p.fields['type'] for p in f['params']],
                         [p.fields['type'] for p in f['returns']])
            if name == 'length' or name in self.functions:
                self.error(fn, f'повторное объявление функции {name}')
            else:
                self.functions[name] = signature
        for formula in ast.fields.get('formulas', []):
            f = formula.fields
            name = f['name']
            if name in self.functions or name in self.formulas or name == 'length':
                self.error(formula, f'повторное объявление {name}')
            else:
                self.formulas[name] = ([p.fields['type'] for p in f['params']], ['bool'])
        for formula in ast.fields.get('formulas', []):
            self.scopes = [{}]
            for p in formula.fields['params']:
                self.declare(p, p.fields['name'])
            self.predicate(formula.fields['predicate'])
        for fn in ast.fields['functions']:
            f = fn.fields
            self.scopes = [{}]
            self.readonly = set(f['params'])
            for p in f['params']:
                self.declare(p, p.fields['name'])
            if f['requires'] is not None: self.predicate(f['requires'])
            for p in f['returns']:
                self.declare(p, p.fields['name'])
            if f['ensures'] is not None: self.predicate(f['ensures'])
            # Верхний блок функции разделяет область с параметрами.
            for stmt in f['body'].fields['body']:
                self.statement(stmt)
        for decl in self.pending:
            if decl.fields['type'] is None:
                self.error(decl, f"не удалось вывести тип {decl.fields['name']}")
        return sorted(set(self.errors))

    def condition(self, node):
        self.check(node, self.expr(node), 'bool')

    def predicate(self, node):
        old = self.in_predicate
        self.in_predicate = True
        try: self.condition(node)
        finally: self.in_predicate = old

    def nested(self, node):
        self.scopes.append({})
        if node.kind == 'Block':
            for stmt in node.fields['body']:
                self.statement(stmt)
        else:
            self.statement(node)
        self.scopes.pop()

    def statement(self, node):
        f = node.fields
        k = node.kind
        if k == 'Block':
            self.nested(node)
        elif k in ('If', 'While'):
            self.condition(f['cond'])
            if k == 'While':
                for inv in f.get('invariants', []): self.predicate(inv)
                self.nested(f['body'])
            else:
                self.nested(f['then'])
                if f['orelse'] is not None:
                    self.nested(f['orelse'])
        elif k in ('Assert', 'Assume'):
            self.predicate(f['cond'])
        elif k == 'VarDecl':
            typ = f['type']
            if f['init'] is not None:
                actual = self.expr(f['init'])
                if typ is None:
                    typ = actual if actual != ERROR else None
                else:
                    self.check(node, actual, typ)
            self.declare(node, f["name"])
            f['type'] = typ
            if typ is None:
                self.pending.append(node)
        elif k == 'Assign':
            name = f['target']; scope = self.lookup(name)
            value = f['value']
            if scope is not None and scope[name].fields['type'] is None and value.kind == 'Store':
                v = value.fields
                if v['array'].kind == 'Var' and self.expr(v['index']) == 'int' and self.expr(v['value']) == 'int':
                    scope[name].fields['type'] = 'int[]'
            actual = self.expr(value)
            f['target_type'] = self.assign_type(node, name, actual)
        elif k == 'TupleAssign':
            value = f['value']
            if value.kind != 'Call':
                self.error(node, 'ожидался вызов функции'); return
            types = self.call_types(value)
            value.fields['type'] = 'tuple'
            if len(types) != len(f['targets']): self.error(node, 'неверное число результатов')
            names = [t.fields['name'] for t in f['targets']]
            if len(set(names)) != len(names): self.error(node, 'повторная цель присваивания')
            for target, typ in zip(f['targets'], types):
                target.fields['type'] = self.assign_type(target, target.fields['name'], typ)

    def assign_type(self, node, name, actual):
        scope = self.lookup(name)
        if scope is None:
            self.error(node, f'неизвестное имя {name}'); return ERROR
        decl = scope[name]
        if decl in self.readonly: self.error(node, f'параметр {name} неизменяем')
        if decl.fields['type'] is None:
            if actual != ERROR:
                if not self.legacy and actual not in ('int', 'int[]'):
                    self.error(node, f'недопустимый тип переменной Funny: {actual}')
                else: decl.fields['type'] = actual
        else: self.check(node, actual, decl.fields['type'])
        return decl.fields['type'] or ERROR

    def call_types(self, node):
        f = node.fields; name = f['name']; args = [self.expr(a) for a in f['args']]
        if name in self.formulas and self.in_predicate:
            sig = self.formulas[name]
            node.kind = 'FormulaCall'
        else:
            sig = (['int[]'], ['int']) if name == 'length' else self.functions.get(name)
        if sig is None or self.lookup(name) is not None:
            self.error(node, f'неизвестная функция {name}'); return []
        params, returns = sig
        if len(args) != len(params): self.error(node, f'{name}: ожидалось аргументов {len(params)}, получено {len(args)}')
        for arg, actual, expected in zip(f['args'], args, params): self.check(arg, actual, expected)
        return returns


    def expr(self, node):
        f = node.fields
        k = node.kind
        typ = ERROR
        if k == 'Num':
            typ = 'int'
        elif k == 'Bool':
            typ = 'bool'
        elif k == 'Var':
            name = f['name']
            scope = self.lookup(name)
            if scope is None:
                self.error(node, f'неизвестное имя {name}')
            elif scope[name].fields['type'] is None:
                self.error(node, f'тип {name} еще не выведен')
            else:
                typ = scope[name].fields['type']
        elif k == 'UnOp':
            expected = 'bool' if f['op'] == 'not' else 'int'
            if self.check(node, self.expr(f['operand']), expected):
                typ = expected
        elif k == 'BinOp':
            a, b = self.expr(f['left']), self.expr(f['right'])
            op = f['op']
            if self.legacy and op in ('==', '!='):
                if self.check(node, b, a):
                    typ = 'bool'
            else:
                expected = 'bool' if op in ('and', 'or', '->') else 'int'
                ok1 = self.check(f['left'], a, expected)
                ok2 = self.check(f['right'], b, expected)
                if ok1 and ok2:
                    typ = 'bool' if op in ('and', 'or', '->', '<', '>', '<=', '>=', '==', '!=') else 'int'
        elif k in ('Index', 'Store'):
            array = self.expr(f['array'])
            index = self.expr(f['index'])
            ok = self.check(f['index'], index, 'int')
            value = self.expr(f['value']) if k == 'Store' else None
            if array != ERROR and not array.endswith('[]'):
                self.error(node, f'ожидался массив, получен {array}')
            elif array != ERROR:
                if k == 'Store':
                    valid = self.check(f['value'], value, array[:-2])
                    if ok and valid:
                        typ = array
                elif ok:
                    typ = array[:-2]
        elif k == 'Quantifier':
            variable = f['variable']
            name = variable.fields['name']
            if not self.in_predicate:
                self.error(node, 'квантор допустим только в предикате')
            elif self.lookup(name) is not None:
                self.error(variable, f'повторное объявление {name}')
            self.scopes.append({})
            self.declare(variable, name)
            self.condition(f['predicate'])
            self.scopes.pop()
            typ = 'bool'
        elif k in ('Call', 'FormulaCall'):
            returns = self.call_types(node)
            if len(returns) != 1:
                self.error(node, 'в выражении функция должна возвращать одно значение')
            else: typ = returns[0]
        f['type'] = typ
        return typ


def analyze(ast, legacy=False):
    return Semantic(legacy).run(ast)
