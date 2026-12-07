#!/usr/bin/env python3
"""Rev5 Pass 3: schematic symbols that differ from the stock KiCad library.

Usage: pass3_symbols.py SCH STOCK_SYMBOL_DIR OUT_DIR
  SCH               rev5/WavetableController.kicad_sch (read only)
  STOCK_SYMBOL_DIR  KiCad's stock symbol libraries (/usr/share/kicad/symbols)
  OUT_DIR           scratch directory

ERC's lib_symbol_mismatch says only that a symbol's embedded copy differs from
the library; a changed pin number would change connectivity, so this lists the
pin-level differences (number, name, electrical type, position) for every
placed symbol whose lib_id names a stock library. Writes symbols.csv and
summary.txt.
"""
import csv
import os
import re
import sys

SCH, STOCK, OUT = sys.argv[1:4]
os.makedirs(OUT, exist_ok=True)


def sexp(s):
    tok = re.findall(r'\(|\)|"(?:[^"\\]|\\.)*"|[^\s()]+', s)
    st = [[]]
    for t in tok:
        if t == "(":
            st.append([])
        elif t == ")":
            x = st.pop()
            st[-1].append(x)
        else:
            st[-1].append(t[1:-1] if t.startswith('"') else t)
    return st[0]


def kids(node, head):
    return [c for c in node if isinstance(c, list) and c and c[0] == head]


def walk(node, head):
    out = []
    if isinstance(node, list):
        if node and node[0] == head:
            out.append(node)
        for c in node:
            out += walk(c, head)
    return out


def pins(sym):
    res = {}
    for p in walk(sym, "pin"):
        if len(p) < 3 or not isinstance(p[1], str):
            continue
        name, num, at = kids(p, "name"), kids(p, "number"), kids(p, "at")
        if num:
            res[num[0][1]] = (name[0][1] if name else "", p[1], tuple(at[0][1:3]) if at else None)
    return res


sch = sexp(open(SCH).read())[0]
emb = {s[1]: s for s in kids(kids(sch, "lib_symbols")[0], "symbol")}
uses = {}
for s in kids(sch, "symbol"):
    lid = kids(s, "lib_id")[0][1]
    ln = kids(s, "lib_name")
    ref = [p[2] for p in kids(s, "property") if p[1] == "Reference"][0]
    uses.setdefault((lid, ln[0][1] if ln else lid), []).append(ref)

libs = {}


def stock_symbol(lid):
    lib, name = lid.split(":", 1)
    path = os.path.join(STOCK, lib + ".kicad_sym")
    if not os.path.exists(path):
        return None
    if lib not in libs:
        libs[lib] = {s[1]: s for s in kids(sexp(open(path).read())[0], "symbol")}
    s = libs[lib].get(name)
    if s is None:
        return None
    ext = kids(s, "extends")
    return libs[lib][ext[0][1]] if ext else s


rows, S = [], []
for (lid, key), refs in sorted(uses.items()):
    if lid.startswith("power:"):
        continue
    st = stock_symbol(lid)
    if st is None:
        rows.append([lid, key, " ".join(sorted(refs)), "no stock symbol", ""])
        continue
    e, s = pins(emb[key]), pins(st)
    d = [(n, e.get(n), s.get(n)) for n in sorted(set(e) | set(s)) if e.get(n) != s.get(n)]
    status = "pins identical" if not d else f"{len(d)} pin(s) differ"
    detail = "; ".join(f"pin {n}: here {a[:2] if a else None} at {a[2] if a else ''}, stock {b[:2] if b else None} at "
                       f"{b[2] if b else ''}" for n, a, b in d)
    rows.append([lid, key, " ".join(sorted(refs)), status, detail])
    if d:
        S.append(f"{lid} ({key}) used by {' '.join(sorted(refs))}: {detail}")
with open(os.path.join(OUT, "symbols.csv"), "w", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["lib_id", "embedded_name", "refs", "status", "differences"])
    w.writerows(rows)
S.insert(0, f"{len(rows)} placed symbol kinds; with a stock counterpart: "
            f"{sum(r[3] != 'no stock symbol' for r in rows)}; pin differences: {sum('differ' in r[3] for r in rows)}")
with open(os.path.join(OUT, "summary.txt"), "w") as fh:
    fh.write("\n".join(S) + "\n")
print("\n".join(S))
