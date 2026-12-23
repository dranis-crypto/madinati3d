# game prop list for a district: from roadgen props + road classes (mast traffic lights on avenues/boulevards)
import json, sys
d = sys.argv[1] if len(sys.argv) > 1 else 'midtown'
P = json.load(open('/home/claude/roadgen/out/%s_props.json' % d))
R = {r['id']: r for r in json.load(open('/home/claude/agents/design/roads.json'))['roads']}
out = {'traffic_light': [], 'traffic_light_mast': [], 'street_light': [], 'sign_stop': [], 'sign_give_way': []}
for t in P['traffic_lights']:
    cls = R.get(t.get('road'), {}).get('cls', 'street')
    out['traffic_light_mast' if cls in ('avenue', 'boulevard') else 'traffic_light'].append(t['pos'] + [t['heading_deg']])
for s in P['street_lights']: out['street_light'].append(s['pos'] + [s['arm_heading_deg']])
for s in P['stop_signs']: out['sign_stop'].append(s['pos'] + [s['heading_deg']])
for s in P['give_way_signs']: out['sign_give_way'].append(s['pos'] + [s['heading_deg']])
json.dump(out, open('/home/claude/godot/game/world/tokyo/roads/%s_props_game.json' % d, 'w'), separators=(',', ':'))
print({k: len(v) for k, v in out.items()})
