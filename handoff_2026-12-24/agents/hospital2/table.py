# builds the room tables (markdown) from layout.py and inserts them into DESIGN.md at <!--ROOMS-->
import layout as L
PERM = {'': 'public', 'staff': 'staff (any rank)', 'treat': 'trainee+', 'lab': 'nurse+', 'ward': 'nurse+ (visitors in hours)', 'or': 'doctor+', 'admin': 'doctor+',
        'chief': 'chief+', 'morgue': 'nurse+ / police on duty', 'pharm': 'nurse+ (window public)', 'icu': 'nurse+ (visitors via airlock)', 'mri': 'trainee+ after metal check',
        'press': 'staff; public during events', 'roof': 'paramedic+ / pilot', 'direction': 'direction (chief+, appointed deputies)'}
FL = {'G': 'Ground floor (z 0.0)', '1': 'First floor (z 4.2)', 'R': 'Roof / level 2 pavilion (z 8.4) / helideck (z 9.6)'}
out = []
for fl in 'G1R':
    rs = [r for r in L.rooms(fl) if not (fl != 'G' and r['zone'] == 'core')]
    tot = sum(L.area(r) for r in L.rooms(fl) if r['zone'] not in ('void',) and r['id'] not in ('HD', 'PV', 'PL', 'CY'))
    out.append('\n### %s\n\nNet usable area (rooms + circulation, no voids/courtyard/deck): **%d m²**. Footprint 56 x 33 = 1,848 m².\n' % (FL[fl], tot))
    out.append('| ID | الاسم | Name | m² | Zone | Purpose | Gameplay use | Key props | Access |')
    out.append('|---|---|---|---:|---|---|---|---|---|')
    for r in rs:
        out.append('| %s | %s | %s | %.0f | %s | %s | %s | %s | %s |' % (r['id'], r['ar'], r['en'], L.area(r), L.ZONES[r['zone']][1], r['purpose'], r['game'], r['props'], PERM.get(r['perm'], r['perm'])))
txt = open('DESIGN.md').read()
a, b = txt.split('<!--ROOMS-->')[0], txt.split('<!--/ROOMS-->')[1]
open('DESIGN.md', 'w').write(a + '<!--ROOMS-->\n' + '\n'.join(out) + '\n<!--/ROOMS-->' + b)
print('ok', len(out))
