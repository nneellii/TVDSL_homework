import unittest
from funny_parser import parse
from lexer import tokenize

class StandardParserTests(unittest.TestCase):
    def test_tokens(self):
        toks, errors = tokenize('// русский комментарий\r\nf() returns r:int uses x { x=001; r=x; }')
        self.assertEqual(errors, [])
        self.assertEqual((toks[0].kind, toks[0].text, toks[0].line, toks[0].col), ('ID','f',2,1))
        self.assertEqual([t.text for t in toks if t.kind=='NUM'], ['001'])
        self.assertEqual(tokenize('x @ y')[1][0][:2], (1,3))
    def test_uses_and_store(self):
        ast, errors = parse('f() returns r:int uses a, x:int {a[3]=17; x=length(a);r=x;}')
        self.assertFalse(errors)
        body = ast.fields['functions'][0].fields['body'].fields['body']
        self.assertEqual(body[0].fields['type'], None)
        self.assertEqual(body[2].fields['value'].kind, 'Store')
    def test_contract_tuple_invariant(self):
        ast, errors = parse('g(x:int) requires x>0 returns a:int,b:int ensures a>0 {a=x;b=x;} f() returns r:int uses x,y {x,y=g(1); while(x>0) invariant x>=0 x=x-1; r=y;}')
        self.assertFalse(errors)
        body = ast.fields['functions'][1].fields['body'].fields['body']
        self.assertEqual(body[2].kind, 'TupleAssign')
        self.assertEqual(len(body[3].fields['invariants']), 1)
    def test_negative_syntax(self):
        for source in ['f() returns (r:int,s:int) {}', 'f(x:int) returns r:int requires x>0 {}', 'f() returns r:int {var x=1;}', 'f() returns r:int uses a_b:int {}', 'f() returns r:int {r,r=1;}', 'f() returns r:int {r=1}']:
            self.assertTrue(parse(source)[1], source)
    def test_formulas(self):
        ast, errors = parse('p(x:int)=>x>=0\nf(x:int) requires p(x) returns r:int ensures forall(i:int | i>r -> i>=0) {r=x;}')
        self.assertFalse(errors)
        self.assertEqual(ast.fields['formulas'][0].kind,'Formula')
        self.assertEqual(ast.fields['functions'][0].fields['ensures'].kind,'Quantifier')

if __name__=='__main__': unittest.main()
