"""R2-M7: parseo de los grep y agrupación por archivo / extensión."""
import collections
import json
import os
import re
import sys

BASE = os.path.dirname(os.path.abspath(__file__))  # carpeta R2_M7 (donde están los grep)
GREPS = ['grep_patrones_conocidos', 'grep_unidad_generico', 'grep_unidad_sin_urls']
SHA = '8a73d9f:'


def unquote(p):
    # core.quotePath: "ruta con \303\201" -> bytes octales UTF-8
    if p.startswith('"') and p.endswith('"'):
        body = p[1:-1]
        b = bytearray()
        i = 0
        while i < len(body):
            c = body[i]
            if c == '\\' and i + 3 < len(body) + 1 and re.match(r'[0-7]{3}', body[i + 1:i + 4]):
                b.append(int(body[i + 1:i + 4], 8)); i += 4
            elif c == '\\' and i + 1 < len(body):
                b += {'"': b'"', '\\': b'\\', 't': b'\t', 'n': b'\n'}.get(body[i + 1], body[i + 1].encode()); i += 2
            else:
                b += c.encode('utf-8'); i += 1
        return b.decode('utf-8')
    return p


def parse(line):
    assert line.startswith(SHA), line[:60]
    rest = line[len(SHA):]
    if rest.startswith('"'):
        j = rest.index('":', 1)
        path, rest = rest[:j + 1], rest[j + 2:]
    else:
        path, rest = rest.split(':', 1)
    num, text = rest.split(':', 1)
    return unquote(path), int(num), text


def load(name):
    with open(f'{BASE}/{name}.txt', encoding='utf-8-sig') as f:
        return [parse(l.rstrip('\r\n')) for l in f if l.strip()]


def ext(p):
    e = os.path.splitext(p)[1].lower()
    return e or '(sin ext:' + os.path.basename(p) + ')'


if __name__ == '__main__':
    data = {g: load(g) for g in GREPS}
    out = {}
    for g, rows in data.items():
        print(g, len(rows))
        byext = collections.Counter(ext(p) for p, _, _ in rows)
        print('  ', dict(byext.most_common()))
        out[g] = rows
    with open(sys.argv[1], 'w', encoding='utf-8') as f:
        json.dump(out, f, ensure_ascii=False)
