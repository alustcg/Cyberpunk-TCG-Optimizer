import json
r = json.load(open(r"c:\source\CyberpunkTCGOptimizer\results\phase6_competitive\phase6_2_5_audit\PHASE6_2_5_STRUCTURED_RESULTS.json", encoding="utf-8"))
t = r["consistency_tests"]
passed = sum(1 for x in t if x["pass"])
print(f"{passed}/{len(t)} tests passed")
for x in t:
    s = "PASS" if x["pass"] else "FAIL"
    print(f"  [{s}] {x['test']}")
    if not x["pass"]:
        print(f"         evidence: {x['evidence'][:300]}")
print("\nFAILS:", sum(1 for x in t if not x["pass"]))
