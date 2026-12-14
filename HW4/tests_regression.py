"""Регрессии по замечаниям преподавателя и актуальной спецификации."""
import unittest
from pathlib import Path
from main import compile_source
from funny_parser import parse
from ir import generate
from optimize import optimize
from runtime import execute


def build(source, runtime_asserts=False):
    ast, errors = compile_source(source)
    assert not errors, errors
    before = generate(ast, runtime_asserts)
    return before, {n: optimize(f) for n, f in before.items()}


class Regression(unittest.TestCase):
    def test_examples(self):
        src = Path(__file__).with_name('regression.funny').read_text()
        for p in build(src):
            self.assertEqual(execute(p, 'grow', []), [42, 0, 0, 17])
            self.assertEqual(execute(p, 'run', []), 9)
            self.assertEqual(execute(p, 'overflow', []), -2147483648)
            self.assertEqual(execute(p, 'empty', []), [])

    def test_errors(self):
        for src in [
            'f(a:int) returns r:int {a=1;r=a;}',
            'f(a:int[]) returns r:int {a[0]=1;r=0;}',
            'f() requires r==0 returns r:int {r=0;}',
            'f() returns r:int ensures x==0 uses x:int {r=0;}',
            'f() returns r:int {r=length(1);}',
            'f() returns r:int {r=length();}',
            'g() returns a:int,b:int {a=1;b=2;} f() returns r:int uses x,y,z {x,y,z=g();r=x;}',
            'g() returns a:int,b:int {a=1;b=2;} f() returns r:int {r=g();}',
            'g() returns a:int,b:int {a=1;b=2;} f(a:int) returns r:int {a,r=g();}',
            'f() returns r:int uses a {a[true]=0;r=0;}',
            'f() returns r:int uses a {a[0]=true;r=0;}',
            'f() returns r:int uses a {a[0]=1;a=2;r=0;}',
            'f() returns r:int uses a {r=0;}',
        ]:
            self.assertTrue(compile_source(src)[1], src)

    def test_strict_syntax(self):
        for src in [
            'f() returns r:int {var x=1;r=x;}',
            'f() returns (r:int,s:int) {r=1;s=2;}',
            'f(x:int) returns r:int requires x>0 {r=x;}',
            'f(a:bool) returns r:int {r=1;}',
            'f(a:int[][]) returns r:int {r=1;}',
            'f() returns r:int uses a_b:int {r=0;}',
        ]:
            self.assertTrue(parse(src)[1], src)
        self.assertFalse(parse('// комментарий\r\nf() returns r:int uses x:int {x=1;r=x;}')[1])
        self.assertFalse(parse('f() returns r:int r=7;')[1])

    def test_predicates(self):
        src = 'nonnegative(x:int)=>x>=0\nf(n:int) requires nonnegative(n) returns r:int ensures forall(i:int | i>r -> i>=0) uses j:int {j=0;r=0;while(j<n) invariant j>=0 {j=j+1;r=r+1;}}'
        self.assertFalse(compile_source(src)[1])
        for p in build(src):
            self.assertEqual(execute(p, 'f', [5]), 5)
        self.assertTrue(compile_source('p(x:int)=>x>0\nf() returns r:int {if(p(1)) r=1;else r=2;}')[1])
        self.assertTrue(compile_source('f(x:int) requires forall(x:int | x>=0) returns r:int {r=0;}')[1])

    def test_copy_and_traps(self):
        src = 'f(a:int[]) returns r:int[] {r=a;r[3]=17;} g() returns r:int uses a:int[] {r=a[0];} h() returns r:int[] {r[-1]=1;} d() returns r:int {r=1/0;}'
        for p in build(src):
            a = [42]
            self.assertEqual(execute(p, 'f', [a]), [42, 0, 0, 17])
            self.assertEqual(a, [42])
            for name, exc in [('g', IndexError), ('h', IndexError), ('d', ZeroDivisionError)]:
                with self.assertRaises(exc): execute(p, name, [])

    def test_overflow(self):
        src = 'f(a:int) returns r:int {r=a+1;} g() returns r:int {r=-2147483648 / -1;} h() returns r:int {r=65536*65536;}'
        for p in build(src):
            self.assertEqual(execute(p, 'f', [2147483647]), -2147483648)
            self.assertEqual(execute(p, 'g', []), -2147483648)
            self.assertEqual(execute(p, 'h', []), 0)



if __name__ == '__main__': unittest.main()
