import json
d = json.load(open('PHASE6_2_5_RECONCILED_RESULTS.json'))
tests = d['consistency_tests']
p = sum(1 for t in tests if t['pass'])
print(f"Passed: {p}/{len(tests)}")
for t in tests:
    status = "PASS" if t['pass'] else "FAIL"
    print(f"  {t['test']}: {status}")
