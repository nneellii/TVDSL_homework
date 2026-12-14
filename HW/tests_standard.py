import unittest
from main import compile_source

class StandardSemanticTests(unittest.TestCase):
    def test_types(self):
        ast, errors = compile_source('g() returns a:int,b:int {a=1;b=2;} f() returns r:int uses arr,x,y {arr[3]=17;x,y=g();r=length(arr)+x+y;}')
        self.assertEqual(errors, [])
        body=ast.fields['functions'][1].fields['body'].fields['body']
        self.assertEqual([d.fields['type'] for d in body[:3]], ['int[]','int','int'])
    def test_errors(self):
        for source, msg in [
            ('f(a:int) returns r:int {a=1;r=a;}', 'неизменяем'),
            ('f(a:int[]) returns r:int {a[0]=1;r=0;}', 'неизменяем'),
            ('f() requires r==0 returns r:int {r=0;}', 'неизвестное имя r'),
            ('f() returns r:int ensures x==0 uses x:int {r=0;}', 'неизвестное имя x'),
            ('f() returns r:int {r=length(1);}', 'ожидался тип int[]'),
            ('f() returns r:int uses a {a[true]=1;r=0;}', 'ожидался тип int'),
            ('f() returns r:int uses a {a[0]=1;a=2;r=0;}', 'ожидался тип int[]'),
            ('f() returns r:int uses a {r=0;}', 'не удалось вывести тип'),
            ('f() returns r:int uses x {x=true;r=0;}', 'недопустимый тип'),
            ('g() returns a:int,b:int {a=1;b=2;} f() returns r:int {r=g();}', 'одно значение'),
            ('g() returns a:int,b:int {a=1;b=2;} f() returns r:int uses x,y,z {x,y,z=g();r=x;}', 'неверное число результатов'),
            ('g() returns a:int,b:int {a=1;b=2;} f(x:int) returns r:int {x,r=g();}', 'неизменяем'),
        ]:
            _, errors = compile_source(source)
            self.assertTrue(any(msg in e[2] for e in errors), (source,errors))
    def test_formula_scope(self):
        self.assertEqual(compile_source('p(x:int)=>x>=0\nf(x:int) requires p(x) returns r:int ensures forall(i:int | i>r -> i>=0) {r=x;}')[1], [])
        self.assertTrue(compile_source('f(x:int) requires forall(x:int | x>=0) returns r:int {r=x;}')[1])

if __name__=='__main__': unittest.main()
