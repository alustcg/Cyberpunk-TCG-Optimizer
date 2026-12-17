"""Debug: show exact totals for submission 1."""
import sys
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent))
import _submissions as S

s = [x for x in S.SUBMISSIONS if x["submission_no"] == 1][0]
u = sum(q for _, q in s["units"])
g = sum(q for _, q in s["gears"])
p = sum(q for _, q in s["programs"])
leg = len(s["legends"])
ht = s["header_totals"]
print(f"units    = {u}  (header: {ht.get('units')})")
print(f"gears    = {g}  (header: {ht.get('gears')})")
print(f"programs = {p}  (header: {ht.get('programs')})")
print(f"legends  = {leg}  (header: {ht.get('legends')})")
print(f"main (u+g+p) = {u+g+p}  (header main: {ht.get('main')})")
print()
print("UNITS:")
for n, q in s["units"]:
    print(f"  {q}  {n}")
print(f"  subtotal: {u}")
print()
print("GEARS:")
for n, q in s["gears"]:
    print(f"  {q}  {n}")
print(f"  subtotal: {g}")
print()
print("PROGRAMS:")
for n, q in s["programs"]:
    print(f"  {q}  {n}")
print(f"  subtotal: {p}")
print()
print(f"TOTAL main = {u+g+p}")
print(f"TOTAL with legends = {u+g+p+leg}")
