"""PASSO 1f — premiere_plano.py IG01 <id_do_video_no_projeto> : gera work/IGxx_cutplan.json no formato do
Higgsfield pr_apply_cut_plan ({"plan":[{"item","in","out","butt","at"}...]}). O id vem de pr_list_project_items.
Depois: pr_set_active_sequence(IGxx) -> pr_clear_sequence -> pr_apply_cut_plan(plan)."""
import json, sys, os
n, item = sys.argv[1], sys.argv[2]
P = json.load(open('pr_plan.json'))[n]
plan = [{'item': item, 'in': p['in'], 'out': p['out'], 'butt': i > 0, **({'at': 0} if i == 0 else {})} for i, p in enumerate(P)]
json.dump({'plan': plan}, open(f'{n}_cutplan.json', 'w'))
print(n, len(plan), 'pedaços,', round(sum(p['out'] - p['in'] for p in P), 2), 's ->', f'{n}_cutplan.json')
