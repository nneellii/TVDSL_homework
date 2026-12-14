import argparse
import json
import sys
from pathlib import Path
from funny_parser import parse
from semantic import analyze


def compile_source(source, legacy=False):
    ast, errors = parse(source, legacy)
    if not errors:
        errors = analyze(ast, legacy)
    return ast, errors


def main():
    parser = argparse.ArgumentParser(description='Funny: AST и проверка типов')
    parser.add_argument('file', nargs='?')
    parser.add_argument('--legacy', action='store_true')
    parser.add_argument('--json', action='store_true', help='вывод JSON вместо дерева')
    args = parser.parse_args()
    source = Path(args.file).read_text(encoding='utf-8') if args.file else sys.stdin.read()
    ast, errors = compile_source(source, args.legacy)
    if ast is not None:
        print(json.dumps(ast.to_dict(), ensure_ascii=False, indent=2) if args.json else ast.dump())
    for line, col, message in errors:
        print(f'{args.file or "<stdin>"}:{line}:{col}: ошибка: {message}', file=sys.stderr)
    return int(bool(errors))


if __name__ == '__main__':
    sys.exit(main())
