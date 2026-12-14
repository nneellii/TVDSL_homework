
from tokens import ASCII


class Parser:
    def __init__(self, s):
        self.s, self.i = s, 0

    def peek(self):
        if self.i < len(self.s):
            return self.s[self.i]
        else:
            return None

    def eat(self):
        c = self.s[self.i]
        self.i += 1
        return c

    def parse(self):
        tree = self.alt()
        assert self.i == len(self.s), f"лишний символ в {self.s!r}"
        return tree

    def alt(self):                      # alt = concat ('|' concat)*
        tree = self.concat()
        while self.peek() == "|":
            self.eat()
            tree = ("alt", tree, self.concat())
        return tree

    def concat(self):                   # concat = repeat*
        tree = None
        while self.peek() is not None and self.peek() not in "|)":
            part = self.repeat()
            tree = part if tree is None else ("cat", tree, part)
        return tree if tree is not None else ("eps",)

    def repeat(self):                   # repeat = atom ('*'|'+'|'?')*
        tree = self.atom()
        while self.peek() in ("*", "+", "?"):
            op = self.eat()
            tree = ({"*": "star", "+": "plus", "?": "opt"}[op], tree)
        return tree

    def atom(self):
        c = self.eat()
        if c == "(":
            tree = self.alt()
            assert self.eat() == ")", f"нет ')' в {self.s!r}"
            return tree
        if c == "[":
            return ("chars", self.char_class())
        if c == ".":
            return ("chars", set(range(ASCII)))
        if c == "\\":
            return ("chars", {ord(self.escape())})
        return ("chars", {ord(c)})

    def escape(self):
        c = self.eat()
        return {"n": "\n", "t": "\t", "r": "\r"}.get(c, c)

    def class_char(self):
        c = self.eat()
        return self.escape() if c == "\\" else c

    def char_class(self):
        negate = False
        if self.peek() == "^":
            self.eat()
            negate = True
        codes = set()
        while self.peek() != "]":
            lo = self.class_char()
            if self.peek() == "-" and self.s[self.i + 1] != "]":
                self.eat()
                hi = self.class_char()
                codes.update(range(ord(lo), ord(hi) + 1))
            else:
                codes.add(ord(lo))
        self.eat()  # закрывающая ']'
        return set(range(ASCII)) - codes if negate else codes


def parse_regex(text):
    return Parser(text).parse()
