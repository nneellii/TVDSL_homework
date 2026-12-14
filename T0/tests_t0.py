import unittest
from lexer import tokenize
from funny_parser import parse
from main import compile_source

class T0Tests(unittest.TestCase):
    def test_exact_tokens(self):
        tokens, errors = tokenize('f() returns r:int {r=42;}')
        self.assertEqual(errors, [])
        self.assertEqual([(t.kind,t.text) for t in tokens], [('ID','f'),('(','('),(')',')'),('returns','returns'),('ID','r'),(':',':'),('int','int'),('{','{'),('ID','r'),('=','='),('NUM','42'),(';',';'),('}','}'),('EOF','')])
    def test_desugaring(self):
        ast, errors = compile_source('f() returns r:int uses a {a[3]=17;r=length(a);}')
        self.assertEqual(errors, [])
        decl, assign, _ = ast.fields['functions'][0].fields['body'].fields['body']
        self.assertEqual(decl.fields['type'], 'int[]')
        self.assertEqual(assign.kind, 'Assign')
        self.assertEqual(assign.fields['target'], 'a')
        store = assign.fields['value']
        self.assertEqual(store.kind, 'Store')
        self.assertEqual(store.fields['array'].fields['name'], 'a')
        self.assertEqual(store.fields['type'], 'int[]')
        self.assertEqual(store.fields['index'].kind, 'Num')
        self.assertEqual(store.fields['value'].kind, 'Num')
