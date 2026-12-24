# Madinati3D hospital v2 - layout data (single source for the plans and the room table)
# Hospital LOCAL coordinates (metres): x east, y north, z up.  Godot = (28 + x, 8.45 + z, -150 - y).
# Rectangles are (x0, y0, x1, y1).  Floors: 'G' z 0.0, '1' z 4.2, 'R' roof z 8.4 (helideck z 9.6), '-1' garage z -4.6 (KEPT).

FOOT = (-36.0, -6.0, 20.0, 27.0)            # podium footprint (GF and 1F)
FH = 4.2                                    # floor to floor (GF 0.0, 1F 4.2, roof 8.4)
GARAGE = (-38.0, -36.0, 20.0, 8.0)          # kept level -1 (floor z -4.6, slab underside -0.6)
GCOLS_X = (-25.5, -18.0, -10.5, -3.0, 4.5, 12.0)
GCOLS_Y = (-19.7, -3.7, 2.7)

ZONES = {   # key: (fill colour, English, Arabic)
    'pub':   ('#f3ead7', 'Public', 'عام'),
    'core':  ('#ffe17a', 'Lifts & stairs (yellow)', 'المصاعد والسلالم (أصفر)'),
    'ed':    ('#f6b1aa', 'Emergency (red)', 'الاستعجالات (أحمر)'),
    'diag':  ('#b7d2f2', 'Imaging & lab (blue)', 'الأشعة والمخبر (أزرق)'),
    'pharm': ('#c4e5bd', 'Pharmacy & clinics (green)', 'الصيدلية والعيادات (أخضر)'),
    'mat':   ('#dcc6ee', 'Maternity (purple)', 'الأمومة (بنفسجي)'),
    'icu':   ('#a9e0da', 'ICU & wards (teal)', 'الإنعاش والأجنحة (فيروزي)'),
    'surg':  ('#c9d3ff', 'Operating theatres', 'غرف العمليات'),
    'staff': ('#dadada', 'Staff / admin', 'الطاقم / الإدارة'),
    'morg':  ('#b3b3b3', 'Mortuary', 'المشرحة'),
    'press': ('#ffd09c', 'Press', 'الصحافة'),
    'court': ('#a6d48b', 'Garden', 'حديقة'),
    'void':  ('#ffffff', 'Void / open to below', 'فراغ'),
    'direc': ('#f2c9a1', 'Direction suite', 'الإدارة العامة'),
    'heli':  ('#cfdde6', 'Helideck', 'مهبط المروحيات'),
}

# perm keys (jobs_config access): '' public, staff, treat, lab, ward, or, admin, chief  + NEW: morgue, pharm, icu, mri, press, roof
R = []
def room(fl, rid, en, ar, zone, rect, perm='', purpose='', game='', props='', inside=False, label=True, small=None):
    R.append(dict(fl=fl, id=rid, en=en, ar=ar, zone=zone, r=rect, perm=perm, purpose=purpose, game=game, props=props,
                  inside=inside, label=label, small=small))

# ======================================================================= GROUND FLOOR (z 0.0)
G = 'G'
# cores (stack on every level)
room(G, 'C1', 'Public lifts L1/L2', 'مصاعد الزوار', 'core', (1.2, 7.6, 8.0, 10.4), '', 'Visitors and staff; same shafts as the kept garage lifts (x 2.6 / 5.4)', 'Lift menu: -1 staff, 0, 1, 2 (pavilion)', 'Lift fronts x2, floor display')
room(G, 'C2', 'Service lift SL', 'مصعد الخدمات', 'core', (-9.0, 9.6, -6.0, 12.6), 'staff', 'Goods, linen, food, waste (clean/dirty by time); lands in the old tunnel mouth at -1', 'Restock run: garage stores -> pharmacy / wards', 'Lift front, cage trolley')
room(G, 'C2b', 'Staff lobby (SL + reception door)', 'بهو الطاقم', 'staff', (-9.0, 7.6, -6.0, 9.6), 'staff', 'Staff-only lobby: SL lift, door to the reception, locked door to the mall', 'Staff route to the reception', '', small='Staff\nlobby')
room(G, 'S1', 'Stair S1 (-1..R)', 'سلم S1', 'core', (-6.0, 7.6, -2.0, 12.6), '', 'Escape stair; 2nd exit of the garage (old tunnel opening); glass wall to the hall', 'Door at -1 staff only from outside, always opens from inside', 'Glass balustrade')
room(G, 'S2', 'Stair S2', 'سلم S2', 'core', (3.6, 12.6, 8.0, 15.4), 'staff', 'Clinical escape stair (GF-1F)', '', '')
room(G, 'S3', 'Stair S3', 'سلم S3', 'core', (-36.0, 10.4, -31.6, 13.2), '', 'West escape stair (GF-1F-L2)', '', '')
room(G, 'BL1', 'Bed / trauma lift BL1', 'مصعد الأسرّة والطوارئ', 'core', (8.0, 21.0, 11.6, 24.6), 'staff', 'Bed lift 1.8 x 2.7 m car: ED <-> theatres/ICU <-> helideck', 'Carries player + stretcher; priority "code" call', 'Bed-lift front, stretcher')
# public
room(G, 'H1', 'Main entrance (wind lobby)', 'المدخل الرئيسي', 'pub', (-10.0, -6.0, -2.0, -3.0), '', 'Two pairs of automatic sliding doors (axis x -6, as before)', 'Spawn/arrival point for visitors', 'Sliding doors, mats, logo decals')
room(G, 'H2', 'Main hall / atrium (double height)', 'البهو الرئيسي', 'pub', (-18.0, -6.0, 8.0, 7.6), '', 'Arrival, reception, waiting, wayfinding; open to 1F gallery', 'Social hub; NPC queue; floor guide lines start here', 'Benches, totems, plants, TV, water')
R[-1]['lab'] = (-6.0, -0.8)
room(G, 'H3', 'Reception (enclosed staff room)', 'الاستقبال (مكتب مغلق للطاقم)', 'staff', (-9.0, 3.0, -2.0, 7.6), 'staff', 'Staff sit inside and serve the hall through a 4-window counter with glass screen (y 3.0); only door is from the staff SL lobby', 'Licence (job join), registration, requests (blood, medicine), discharge - interaction on the public side of each window', 'Counter 1.05 m + glass to 2.4 m, 4 staff chairs, PCs, ticket display')
room(G, 'H4', 'Public WC + ablution', 'دورات المياه والوضوء', 'pub', (-18.0, -6.0, -13.0, -1.0), '', 'M / F / accessible WC, wudu', '', 'WC cubicles, basins', inside=True)
room(G, 'H5', 'Security & CCTV', 'الأمن والمراقبة', 'staff', (-13.0, -6.0, -10.0, -3.0), 'staff', 'Guard post at the door', 'Camera wall (static images), lost & found', 'Desk, monitors', inside=True)
room(G, 'H6', 'Cafe kiosk', 'مقهى', 'pub', (2.0, -6.0, 8.0, 0.0), '', 'Drinks and snacks', 'Buy food/drink (economy)', 'Counter, 4 tables', inside=True)
room(G, 'H7', 'Prayer room (men)', 'مصلى الرجال', 'pub', (-18.0, 3.0, -14.4, 7.6), '', 'Quiet room, qibla marked', 'Ambient NPCs, RP', 'Carpet, shelf', inside=True)
room(G, 'H8', 'Prayer room (women)', 'مصلى النساء', 'pub', (-14.4, 3.0, -12.0, 7.6), '', 'Quiet room', '', 'Carpet', inside=True)
room(G, 'M1', 'Hospital street (mall)', 'الممر الرئيسي', 'pub', (-36.0, 7.6, -9.0, 10.4), '', 'Public spine hall -> lab, stair S3, west exit', 'Coloured floor guide lines', 'Benches, signs')
room(G, 'P1', 'Passage to imaging', 'ممر الأشعة', 'pub', [(-2.0, 7.6, 1.2, 10.4), (-2.0, 10.4, 8.0, 12.6)], '', 'Hall -> imaging reception', '', '', small='P1')
room(G, 'GAL', 'Garden gallery', 'رواق الحديقة', 'pub', (-23.0, 10.4, -9.0, 12.6), '', 'Glazed waiting gallery facing the courtyard', 'Sit, RP calm spot', 'Benches')
room(G, 'CY', 'Healing courtyard (open air)', 'حديقة الاستشفاء', 'court', (-23.0, 12.6, -9.0, 20.6), '', 'Open-air patio, fountain, 2 trees, daylight for both floors', 'Sit, walk patients, photo spot', 'Fountain, 2 trees (cards), 4 benches')
# pharmacy + press
room(G, 'PH1', 'Pharmacy - dispensing', 'الصيدلية - الصرف', 'pharm', (-24.0, -6.0, -18.0, 7.6), 'pharm', 'Three outpatient windows to the hall (x -18, y -1..3)', 'Dispensing mini-game: read prescription, pick 3 items, hand over', 'Window counters, drawer walls, PC')
room(G, 'PH2', 'Pharmacy store + drug safe', 'مخزن الأدوية', 'pharm', (-30.0, 0.0, -24.0, 7.6), 'pharm', 'Above the garage medicine store; dumbwaiter + controlled-drug safe', 'Restock from the garage (dumbwaiter)', 'Racks, safe, dumbwaiter hatch')
room(G, 'PH3', 'Pharmacist office', 'مكتب الصيدلي', 'pharm', (-30.0, -6.0, -24.0, 0.0), 'pharm', 'Counselling, paperwork', 'Pharmacist RP desk', 'Desk, 2 chairs')
room(G, 'PR', 'Press briefing room', 'قاعة الندوات الصحفية', 'press', (-36.0, -6.0, -30.0, 7.6), 'press', 'Own outside door (west) for journalists; podium + logo wall', 'News faction briefings, director statements, rank ceremonies', 'Podium, logo wall, 20 chairs, camera spots')
# lab + morgue
room(G, 'LB1', 'Blood collection', 'أخذ العينات', 'diag', (-31.6, 10.4, -27.0, 13.2), '', 'Public phlebotomy (door on the mall)', 'Blood draw step', 'Chair, trolley', small='Blood\ncollect.')
room(G, 'LB2', 'Specimen reception + tube', 'استقبال العينات', 'diag', (-27.0, 10.4, -23.0, 14.0), 'lab', 'Hatch + pneumatic tube station', 'Send sample by tube (capsule animation)', 'Hatch, tube station')
room(G, 'LB3', 'Laboratory', 'المخبر', 'diag', (-36.0, 13.2, -27.0, 17.0), 'lab', 'Analysers, benches', 'Run test -> result after 30 s', 'Analysers, fume hood, fridges')
room(G, 'LB4', 'Blood bank', 'بنك الدم', 'diag', (-27.0, 14.0, -23.0, 17.0), 'lab', 'Alarmed blood fridges', 'Fetch O-neg units for resus / theatre', 'Blood fridges, freezer')
room(G, 'MG1', 'Family waiting (mortuary)', 'انتظار العائلات', 'morg', (-36.0, 17.0, -31.0, 20.5), '', 'Separate family door on the west side', 'Family RP', 'Sofa, tissues', small='Family\nwait')
room(G, 'MG2', 'Viewing & identification', 'غرفة التعرّف', 'morg', (-36.0, 20.5, -31.0, 24.0), 'morgue', 'Window with blind to the body store', 'Police ID: view body, fingerprint -> identity card', 'Window, curtain, chair', small='Viewing\n& ID')
room(G, 'MG3', 'Police / forensic office', 'مكتب الشرطة العلمية', 'morg', (-36.0, 24.0, -31.0, 27.0), 'morgue', 'Evidence bags, forms; door to N1', 'Receive autopsy report item', 'Desk, evidence shelf', small='Police\nforensic')
room(G, 'MG4', 'Body store (6 fridges)', 'ثلاجات الجثث', 'morg', (-31.0, 20.5, -26.0, 24.6), 'morgue', 'Cold store, 1 bariatric drawer', 'Store body (failed call / RP death)', '6 fridge doors, trolley', small='Body store\n6 fridges')
room(G, 'MG5', 'Autopsy room', 'غرفة التشريح', 'morg', (-31.0, 17.0, -23.0, 20.5), 'morgue', 'Post-mortem table, sink', 'Autopsy (specialist+) -> cause-of-death report for police', 'Steel table, lamp, sink', small='Autopsy')
room(G, 'MG6', 'Mortuary lobby', 'بهو المشرحة', 'morg', (-26.0, 20.5, -23.0, 24.6), 'morgue', 'Link N1 -> store / autopsy', '', '', small='Mort.\nlobby')
# staff
room(G, 'SC1', 'Staff changing (men) - duty point', 'غرفة ملابس الرجال - المناوبة', 'staff', (-23.0, 20.6, -16.0, 24.6), 'staff', 'Lockers, showers; duty on/off', 'Start/end shift, rank uniform', 'Lockers, benches, mirror')
room(G, 'SC2', 'Staff changing (women) - duty point', 'غرفة ملابس النساء - المناوبة', 'staff', (-16.0, 20.6, -9.0, 24.6), 'staff', 'Lockers, showers; duty on/off', 'Start/end shift', 'Lockers, benches')
room(G, 'N1', 'Staff corridor N1 (back of house)', 'ممر الطاقم', 'staff', (-31.0, 24.6, 8.0, 27.0), 'staff', 'Staff entrance (x -14) + hearse/police door (x -28.5) -> changing, mortuary, imaging, ED; deceased route', 'Push stretcher to mortuary', '')
# imaging
room(G, 'IM1', 'Imaging reception (MRI zone II)', 'استقبال الأشعة', 'diag', (-3.0, 12.6, 3.6, 15.4), '', 'Check-in, waiting, MRI safety screening', 'Queue, metal questionnaire', 'Desk, 6 seats', small='Imaging\nreception')
room(G, 'IM2', 'MRI control (zone III)', 'تحكم الرنين (منطقة 3)', 'diag', (-9.0, 12.6, -3.0, 16.0), 'mri', 'Control desk, changing, lockers for metal', 'Metal check step before zone IV', 'Desk, 2 screens, lockers, detector')
room(G, 'IM3', 'MRI scanner (zone IV)', 'الرنين المغناطيسي (منطقة 4)', 'diag', (-9.0, 16.0, -3.0, 24.6), 'mri', 'Shielded room; no ferrous objects', 'Scan 20 s; carrying a weapon/metal = "magnet pull" event', 'MRI bore, table, pump')
room(G, 'IM4', 'Imaging corridor', 'ممر الأشعة', 'diag', (-3.0, 15.4, 8.0, 18.4), 'treat', 'Links rooms; staff door to the ED', '', '', small='Imaging corridor')
room(G, 'IM5', 'X-ray room', 'غرفة الأشعة السينية', 'diag', (-3.0, 18.4, 2.0, 24.6), 'treat', 'Lead-lined; control screen', 'Take X-ray -> fracture yes/no -> splint', 'X-ray tube, table, bucky, lead screen')
room(G, 'IM6', 'CT scanner', 'السكانير', 'diag', (2.0, 18.4, 8.0, 24.6), 'treat', 'Next to resus (head/trauma cases)', 'CT scan step for head trauma', 'CT gantry, table, control window')
# emergency department
room(G, 'E1', 'ED walk-in entrance', 'مدخل الاستعجالات (راجلين)', 'ed', (8.0, -6.0, 12.0, -3.5), '', 'Walk-in patients from the front path', '', 'Sliding door, sign', small='ED walk-in')
room(G, 'E2', 'Decontamination', 'إزالة التلوث', 'ed', (12.0, -6.0, 15.5, -2.0), 'treat', 'Outside door to the ambulance yard, inner door to handover', 'Hazmat event: shower step before entering', 'Shower heads, drain, PPE rack', small='Decon')
room(G, 'E3', 'Ambulance entrance (airlock)', 'مدخل سيارات الإسعاف', 'ed', (15.5, -6.0, 20.0, -2.0), 'treat', 'Wide automatic doors 3.6 m', 'Deliver patient ("تسليم المريض")', 'Sliding doors, gun safe', small='Ambulance\nentrance')
room(G, 'E4', 'ED reception & waiting', 'استقبال وانتظار الاستعجالات', 'ed', (8.0, -3.5, 12.0, 3.0), '', 'Walk-in registration, seats seen from triage', 'Take a number, wait', 'Desk, 8 seats', small='ED reception\n& waiting')
room(G, 'E5', 'Relatives room', 'غرفة الأقارب', 'ed', (8.0, 3.0, 12.0, 6.0), '', 'Bad-news / family room', 'RP', 'Sofa', small='Relatives')
room(G, 'E6', 'Triage 1', 'الفرز 1', 'ed', (12.0, -2.0, 14.5, 2.0), 'treat', 'Between both entrances', 'Triage colour (5 levels) -> wristband', 'Chair, monitor', small='Triage\n1')
room(G, 'E7', 'Triage 2', 'الفرز 2', 'ed', (12.0, 2.0, 14.5, 6.0), 'treat', '', 'Triage colour', 'Chair, monitor', small='Triage\n2')
room(G, 'E8', 'Ambulance handover', 'نقطة الاستلام', 'ed', (14.5, -2.0, 20.0, 6.0), 'treat', 'Stretcher park, handover to ED team', 'Hand over / swap stretcher', 'Stretchers x2', small='Ambulance\nhandover')
room(G, 'E9', 'Isolation (negative pressure) + ante', 'العزل', 'ed', (8.0, 6.0, 11.5, 10.0), 'treat', 'Infectious patients, anteroom, next to triage', 'PPE step (gown, mask) before entering', 'Bed, PPE station', small='Isolation')
room(G, 'E10', 'Police / behavioural room', 'غرفة الشرطة', 'ed', (8.0, 10.0, 11.5, 14.0), 'treat', '14 m2 safe room', 'Police interview of injured suspect; cuff to bed', 'Fixed bed, camera', small='Police\nroom')
room(G, 'E18', 'ED - imaging link', 'ممر الأشعة', 'ed', (8.0, 14.0, 11.5, 16.2), 'treat', 'Stretcher link to the imaging corridor', '', '', small='link')
room(G, 'E11', 'Plaster / minors', 'الجبس', 'ed', (8.0, 16.2, 11.5, 19.0), 'treat', '', 'Plaster / suture steps', 'Couch, plaster trolley', small='Plaster')
room(G, 'E12', 'CT link + staff base', 'قاعدة الطاقم', 'ed', (8.0, 19.0, 11.5, 21.0), 'treat', 'Direct door to CT', 'Pick supplies', 'Cabinets', small='to CT')
room(G, 'E13', 'ED corridor', 'ممر الاستعجالات', 'ed', (11.5, 6.0, 16.0, 21.0), 'treat', '3 m stretcher corridor around the station', '', '', small='')
room(G, 'E14', 'Nurse station', 'محطة التمريض', 'ed', (14.5, 7.0, 16.0, 20.0), 'treat', 'Sees every bay', 'Case board (calls, beds)', 'Counter, screens', small='Nurse\nstation', inside=True)
room(G, 'E15', 'Majors bays 1-4', 'أسرّة العلاج 1-4', 'ed', (16.0, 6.0, 20.0, 21.0), 'treat', '4 curtained bays 4 x 3.75 m', 'Treatment steps on a bed (player patients)', '4 beds, monitors, curtains')
room(G, 'E16', 'Resuscitation (2 bays)', 'الإنعاش', 'ed', (11.6, 21.0, 20.0, 27.0), 'treat', '50 m2, 2 bays, next to CT and BL1', 'CPR / defib / intubate steps', '2 resus beds, defib, ceiling pendants')
room(G, 'E17', 'ED north corridor', 'ممر خلفي', 'ed', (8.0, 24.6, 11.6, 27.0), 'treat', 'N1 -> resus / BL1', '', '', small='')

# ======================================================================= FIRST FLOOR (z 4.2)
F = '1'
for c in ('C1', 'C2', 'S1', 'S2', 'S3', 'BL1'):
    src = [r for r in R if r['fl'] == G and r['id'] == c][0]
    room(F, c, src['en'], src['ar'], 'core', src['r'], src['perm'], '', '', '', small=src['small'])
room(F, 'C2b', 'Staff lobby', 'بهو الطاقم', 'staff', (-9.0, 7.6, -6.0, 9.6), 'staff', small='Staff\nlobby')
room(F, 'V1', 'Atrium void', 'فراغ البهو', 'void', (-14.0, -3.0, 2.0, 3.0), '', 'Double-height hall below; glass balustrade', '', '', small='Atrium void (hall below)')
room(F, 'V2', 'Courtyard (open to sky)', 'الحديقة (مكشوفة)', 'void', (-23.0, 12.6, -9.0, 20.6), '', '', '', '')
room(F, 'G1', '1F gallery / lobby', 'رواق الطابق الأول', 'pub', (-18.0, -6.0, 2.0, 10.4), '', 'Ring around the atrium; visitors to wards, maternity, clinics', 'Visiting RP', 'Sofas, info desk')
R[-1]['lab'] = (-13.0, 8.9)
room(F, 'G2', '1F corridor west', 'الممر الغربي', 'pub', (-36.0, 7.6, -18.0, 10.4), '', '', '', '', small='')
room(F, 'G3', 'Courtyard corridor', 'ممر الحديقة', 'pub', (-23.0, 10.4, -9.0, 12.6), '', 'Glazed, view down to the garden', '', '', small='Courtyard corridor')
# outpatient clinics
room(F, 'OP1', 'Clinic 1', 'العيادة 1', 'pharm', (-22.0, -6.0, -18.0, -1.5), 'treat', 'Consultation', 'Consultation RP (doctor rank)', 'Desk, couch, sink', small='Clinic 1')
room(F, 'OP2', 'Clinic 2', 'العيادة 2', 'pharm', (-22.0, -1.5, -18.0, 3.0), 'treat', 'Consultation', '', 'Desk, couch', small='Clinic 2')
room(F, 'OP3', 'Clinic 3', 'العيادة 3', 'pharm', (-22.0, 3.0, -18.0, 7.6), 'treat', 'Consultation', '', 'Desk, couch', small='Clinic 3')
# maternity + neonatal
room(F, 'MT1', 'Delivery room LDR 1', 'غرفة الولادة 1', 'mat', (-36.0, -6.0, -30.0, -0.6), 'ward', 'Labour-delivery-recovery room 32 m2', 'Delivery event (NPC), steps', 'Birthing bed, infant warmer')
room(F, 'MT2', 'Delivery room LDR 2', 'غرفة الولادة 2', 'mat', (-36.0, -0.6, -30.0, 4.8), 'ward', '', '', 'Birthing bed, infant warmer')
room(F, 'MT4', 'Obstetric ultrasound', 'إيكوغرافيا', 'mat', (-36.0, 4.8, -30.0, 7.6), 'ward', '', 'Scan step (baby image on screen)', 'Ultrasound cart, couch', small='Ultrasound')
room(F, 'MT7', 'Maternity corridor', 'ممر الأمومة', 'mat', (-30.0, -6.0, -27.6, 7.6), 'ward', '', '', '', small='')
room(F, 'MT3', 'Midwife station', 'محطة القابلات', 'mat', (-27.6, -6.0, -22.0, -3.0), 'ward', '', '', 'Counter', small='Midwives')
room(F, 'MT6', 'Post-natal room (2 beds)', 'غرفة ما بعد الولادة', 'mat', (-27.6, -3.0, -22.0, 2.5), 'ward', '', 'Visiting', '2 beds, cots', small='Post-natal\n2 beds')
room(F, 'MT5', 'Neonatal care (NICU, 3 cots)', 'حديثي الولادة', 'mat', (-27.6, 2.5, -22.0, 7.6), 'ward', 'Nursery window to the corridor (y 7.6)', 'Visitors look at babies (RP); incubator care', '3 incubators, monitors', small='NICU\n3 cots')
# ward + physio
room(F, 'W1', 'Ward room 1 (2 beds)', 'غرفة 1', 'icu', (-36.0, 13.2, -30.5, 17.8), 'ward', '', 'Respawn bed ("you woke up in hospital"), discharge', '2 beds, curtains', small='Room 1')
room(F, 'W2', 'Ward room 2 (2 beds)', 'غرفة 2', 'icu', (-36.0, 17.8, -30.5, 22.4), 'ward', '', 'Respawn bed', '2 beds', small='Room 2')
room(F, 'W3', 'Ward room 3 (single)', 'غرفة 3', 'icu', (-36.0, 22.4, -30.5, 27.0), 'ward', '', 'VIP / police-guarded room', '1 bed, sofa', small='Room 3')
room(F, 'W4', 'Ward corridor', 'ممر الجناح', 'icu', [(-31.6, 10.4, -28.0, 13.2), (-30.5, 13.2, -28.0, 27.0)], 'ward', '', '', '', small='')
room(F, 'W5', 'Ward nurse station', 'محطة تمريض الجناح', 'icu', (-28.0, 10.4, -23.0, 14.5), 'ward', '', 'Patient list, meds round', 'Counter', small='Ward\nstation')
room(F, 'W6', 'Ward room 4 (single)', 'غرفة 4', 'icu', (-28.0, 20.0, -23.0, 24.6), 'ward', '', 'Respawn bed', '1 bed', small='Room 4')
room(F, 'PT', 'Physiotherapy gym', 'العلاج الطبيعي', 'pharm', (-28.0, 14.5, -23.0, 20.0), 'treat', 'Views the courtyard', 'Rehab exercises remove "injured" debuff', 'Parallel bars, bike, plinth', small='Physio')
room(F, 'G6', 'Link to dialysis', 'ممر', 'icu', (-28.0, 24.6, -23.0, 27.0), 'ward', '', '', '', small='')
room(F, 'DL', 'Dialysis (5 stations)', 'تصفية الدم (5 مقاعد)', 'icu', (-23.0, 20.6, -9.0, 27.0), 'ward', '9 m2 per station, faces the courtyard; RO water closet', 'Scheduled NPC sessions (nurse income)', '5 dialysis chairs + machines')
# ICU
room(F, 'G5', 'Clinical lobby (ICU / theatres)', 'بهو الإنعاش والعمليات', 'pub', (-2.0, 10.4, 8.0, 12.6), '', 'Visitors wait here; intercom', '', 'Seats', small='Clinical lobby')
room(F, 'IC0', 'ICU entry / visitor airlock', 'مدخل الإنعاش', 'icu', (-5.0, 12.6, 3.6, 15.4), 'icu', 'Intercom, hand gel, gowns', 'PPE step for visitors', '', small='ICU entry / airlock')
room(F, 'IC1', 'ICU station + bed corridor', 'محطة الإنعاش', 'icu', [(-5.0, 15.4, 3.6, 21.5), (-9.0, 18.5, -5.0, 21.5), (3.6, 18.5, 8.0, 21.5)], 'icu', 'Central station sees all rooms', 'Alarm events (respond in time)', 'Counter, central monitor')
room(F, 'IC3', 'ICU room 5 (isolation + ante)', 'غرفة العزل 5', 'icu', (-9.0, 12.6, -5.0, 18.5), 'icu', 'Faces the courtyard', '', 'ICU bed', small='ICU 5\nisolation')
room(F, 'IC4', 'ICU support (clean/dirty)', 'دعم الإنعاش', 'icu', (3.6, 15.4, 8.0, 18.5), 'icu', '', '', 'Cabinets', small='ICU\nsupport')
room(F, 'IC2a', 'ICU room 1', 'إنعاش 1', 'icu', (-9.0, 21.5, -4.75, 27.0), 'icu', '23 m2, window north', 'Ventilated patient care', 'ICU bed, vent, pendant', small='ICU 1\n23 m²')
room(F, 'IC2b', 'ICU room 2', 'إنعاش 2', 'icu', (-4.75, 21.5, -0.5, 27.0), 'icu', '23 m2', '', 'ICU bed', small='ICU 2\n23 m²')
room(F, 'IC2c', 'ICU room 3', 'إنعاش 3', 'icu', (-0.5, 21.5, 3.75, 27.0), 'icu', '23 m2', '', 'ICU bed', small='ICU 3\n23 m²')
room(F, 'IC2d', 'ICU room 4', 'إنعاش 4', 'icu', (3.75, 21.5, 8.0, 27.0), 'icu', '23 m2', '', 'ICU bed', small='ICU 4\n23 m²')
# theatres
room(F, 'T0', 'Theatre family waiting', 'انتظار عائلات المرضى', 'pub', (2.0, -6.0, 8.0, 3.0), '', 'Next to theatre reception', 'RP: wait for news', 'Sofas, screen', small='Family\nwaiting')
room(F, 'T1', 'Theatre reception & holding', 'استقبال العمليات', 'surg', (8.0, -6.0, 14.0, 1.0), 'or', 'Check-in, 2 holding bays', 'Pre-op checklist step', '2 trolleys, desk')
room(F, 'T2', 'Theatre changing + scrub entry', 'ملابس وتعقيم', 'surg', (14.0, -6.0, 20.0, 1.0), 'or', 'Only way in for staff: change -> scrubs', 'Scrub-in hold 3 s (hands)', 'Lockers, scrub sinks')
room(F, 'T3', 'Recovery (PACU, 4 bays)', 'الإفاقة', 'surg', (8.0, 1.0, 20.0, 8.0), 'or', 'Post-op bays seen from a desk', 'Wake-up check, transfer to ward/ICU', '4 trolleys, monitors')
room(F, 'T4', 'Theatre corridor (clean)', 'ممر العمليات', 'surg', (11.6, 8.0, 14.0, 27.0), 'or', 'Restricted: scrubs only', '', '', small='')
room(F, 'T5', 'Operating room 1', 'غرفة العمليات 1', 'surg', (14.0, 8.0, 20.0, 15.0), 'or', '42 m2, laminar ceiling', 'Surgery steps: anaesthesia, incision, repair, suture', 'OR table, lights, anaesthesia machine')
room(F, 'T6', 'Sterile set-up (core)', 'التجهيز المعقّم', 'surg', (14.0, 15.0, 20.0, 18.0), 'or', 'Instrument trays for both ORs', 'Pick the right tray', 'Shelves, trolleys', small='Sterile core')
room(F, 'T7', 'Operating room 2', 'غرفة العمليات 2', 'surg', (14.0, 18.0, 20.0, 25.0), 'or', '42 m2', 'Surgery / emergency caesarean', 'OR table, lights')
room(F, 'T8', 'Dirty disposal', 'الإخلاء', 'surg', (14.0, 25.0, 20.0, 27.0), 'or', 'Used instruments out to CSSD', '', '', small='Disposal')
room(F, 'T9', 'Sterile services (CSSD)', 'التعقيم المركزي', 'surg', (8.0, 8.0, 11.6, 21.0), 'or', 'Dirty in (north) -> wash -> autoclave -> clean out', 'Autoclave cycle mini-task', 'Washer, 2 autoclaves', small='CSSD\nsterile\nservices')
room(F, 'T10', 'Theatre corridor north', '', 'surg', (8.0, 24.6, 11.6, 27.0), 'or', 'BL1 landing', '', '', small='')
room(F, 'G4', 'Gallery east', 'الرواق الشرقي', 'pub', (2.0, 3.0, 8.0, 7.6), '', '', '', '', small='')

# ======================================================================= ROOF (z 8.4) + level 2 pavilion + helideck (z 9.6)
Rf = 'R'
for c in ('C1', 'S1', 'S3', 'BL1'):
    src = [r for r in R if r['fl'] == G and r['id'] == c][0]
    room(Rf, c, src['en'], src['ar'], 'core', src['r'], src['perm'], small=src['small'])
room(Rf, 'HD', 'Helideck (z 9.6)', 'مهبط المروحيات', 'heli', (8.0, -2.0, 29.0, 19.0), 'roof', 'Deck 21 x 21: FATO 18 x 18, TLOF 12.2 x 12.2, safety net 1.5 m', 'Air ambulance (later), photo spot', 'H marking, lights, wind cone, net', label=False)
room(Rf, 'HL', 'Helideck lobby (z 9.6)', 'بهو المهبط', 'staff', (6.0, 19.0, 14.0, 27.0), 'roof', 'Lobby at deck level 9.6, BL1 + stair down to roof', 'Stretcher transfer', 'Doors, stretcher', small='Heli lobby z 9.6')
R[-1]['lab'] = (10.0, 25.8)
room(Rf, 'TER', "Director's balcony", 'شرفة المدير', 'direc', (-36.0, -8.0, -27.0, -6.0), 'direction', 'Cantilever balcony, city view', 'Photo / RP', 'Railing, planters', small='Balcony')
room(Rf, 'A1', "Hospital director's office", 'مكتب مدير المستشفى', 'direc', (-36.0, -6.0, -27.0, 1.0), 'direction', 'Top rank office (leader)', 'Hire / promote / appoint, faction management', 'Desk, flag stand, sofa set, bookcase')
room(Rf, 'A2', 'Deputy director 1', 'مكتب النائب الأول', 'direc', (-27.0, -6.0, -21.0, 1.0), 'direction', 'Appointed deputy', 'Deputy duties (appointments, schedules)', 'Desk, 2 chairs, shelf')
room(Rf, 'SCR', 'Direction corridor', 'ممر الإدارة العامة', 'direc', (-36.0, 1.0, -27.0, 3.0), 'direction', '', '', '', small='')
room(Rf, 'A0', 'Secretary & waiting', 'السكرتارية والانتظار', 'direc', (-27.0, 1.0, -21.0, 6.0), 'direction', 'Only entrance to the suite (intercom, badge)', 'Appointments with the director', 'Secretary desk, 4 waiting chairs')
room(Rf, 'A3', 'Deputy director 2', 'مكتب النائب الثاني', 'direc', (-36.0, 3.0, -31.0, 10.4), 'direction', 'Appointed deputy', '', 'Desk, 2 chairs', small='Deputy 2\nالنائب الثاني')
room(Rf, 'A4', 'Deputy director 3', 'مكتب النائب الثالث', 'direc', (-31.0, 3.0, -27.0, 10.4), 'direction', 'Appointed deputy', '', 'Desk, 2 chairs', small='Deputy 3\nالنائب الثالث')
room(Rf, 'A5', 'Direction meeting room', 'قاعة اجتماعات الإدارة', 'direc', (-27.0, 6.0, -21.0, 10.4), 'direction', '8-seat table', 'Direction meetings, appointments', 'Table x8, screen', small='Meeting\nقاعة الاجتماعات')
room(Rf, 'AC', 'Pavilion lobby', 'بهو الجناح', 'staff', (-21.0, 2.5, -14.0, 4.7), 'staff', 'From the roof walk', '', '', small='Lobby')
room(Rf, 'A6', 'HR & recruitment', 'التوظيف', 'staff', (-21.0, -6.0, -14.0, -1.5), 'admin', 'Interviews, promotions', 'Job interview RP', 'Desk, 2 chairs', small='HR\nالتوظيف')
room(Rf, 'A8', 'On-call rooms', 'غرف المناوبة', 'staff', (-21.0, -1.5, -14.0, 2.5), 'staff', '', 'Rest (stamina)', '2 beds', small='On-call\nغرف المناوبة')
room(Rf, 'A7', 'Staff & air-crew lounge', 'استراحة الطاقم', 'staff', (-21.0, 4.7, -14.0, 10.4), 'staff', 'Kitchenette, TV', 'Social', 'Sofas, kitchenette', small='Lounge\nاستراحة')
room(Rf, 'RT', 'Roof walk (pergola)', 'ممشى السطح', 'pub', (-14.0, 3.0, 8.0, 7.6), 'staff', 'Covered walk L1/L2 -> pavilion', '', '', small='Roof walk (covered)')
room(Rf, 'SK', 'Atrium skylight', 'سقف زجاجي', 'void', (-14.0, -3.0, 2.0, 3.0), '', '', '', '', small='Skylight')
room(Rf, 'PL', 'Plant (AHU, chillers)', 'التجهيزات التقنية', 'staff', (-9.0, 12.6, 6.0, 21.0), '', 'Mechanical plant, screened', '', 'AHU boxes', small='Plant')
room(Rf, 'PV', 'Solar panels', 'ألواح شمسية', 'staff', (-36.0, 13.2, -23.0, 27.0), '', '', '', 'PV rows (texture)', small='Solar PV')

def rooms(fl):
    return [r for r in R if r['fl'] == fl]

def rects(r):
    return r['r'] if isinstance(r['r'], list) else [r['r']]

def _ix(a, b):
    return max(0.0, min(a[2], b[2]) - max(a[0], b[0])) * max(0.0, min(a[3], b[3]) - max(a[1], b[1]))

def gross(r):
    return sum((q[2] - q[0]) * (q[3] - q[1]) for q in rects(r))

def area(r):
    # net area: gross minus the parts covered by smaller rooms drawn on top (desks, WCs, cores inside a hall)
    g = gross(r); sub = 0.0
    for o in rooms(r['fl']):
        if o is r or gross(o) >= g: continue
        for a in rects(r):
            for b in rects(o): sub += _ix(a, b)
    return max(0.0, g - sub)

def overlaps(fl):
    rs = rooms(fl); out = []
    for i, a in enumerate(rs):
        for b in rs[i + 1:]:
            if a['inside'] or b['inside'] or a['zone'] == 'void' or b['zone'] == 'void': continue
            for p in rects(a):
                for q in rects(b):
                    v = _ix(p, q)
                    if v > 0.01 and gross(a) < 300 and gross(b) < 300: out.append((a['id'], b['id'], round(v, 2)))
    return out

# ---------------------------------------------------------------- doors: (x, y, wall 'h' (wall along x) | 'v' (wall along y), clear width, kind)
# kinds: auto = automatic sliding, sw = swing (public), r = swing, access-controlled (perm of the room), dbl = double swing (bed route), lift = lift door, ext = exterior
DOORS = {
 'G': [(-6, -6, 'h', 3.0, 'auto'), (-6, -3, 'h', 3.0, 'auto'), (-15.5, -1, 'h', 1.2, 'sw'), (-11.5, -3, 'h', 1.0, 'r'), (-16.2, 3, 'h', 1.0, 'sw'), (-13.2, 3, 'h', 1.0, 'sw'),
       (-21, 7.6, 'h', 1.0, 'r'), (-24, 4, 'v', 1.0, 'r'), (-24, -3, 'v', 1.0, 'r'), (-36, -1, 'v', 1.8, 'ext'), (-33, 7.6, 'h', 1.2, 'r'),
       (-29.3, 10.4, 'h', 1.0, 'sw'), (-25, 10.4, 'h', 1.0, 'r'), (-29.3, 13.2, 'h', 1.0, 'r'), (-27, 15.5, 'v', 1.0, 'r'), (-25, 14, 'h', 1.0, 'r'),
       (-32.2, 10.4, 'h', 1.0, 'sw'), (-36, 9, 'v', 1.8, 'ext'), (-16, 12.6, 'h', 1.8, 'auto'),
       (-36, 18.75, 'v', 1.2, 'ext'), (-33.5, 20.5, 'h', 1.0, 'r'), (-33.5, 24.0, 'h', 1.0, 'r'), (-31, 25.8, 'v', 1.0, 'r'), (-28.5, 27, 'h', 2.0, 'ext'),
       (-28.5, 24.6, 'h', 1.4, 'dbl'), (-26, 22.5, 'v', 1.4, 'dbl'), (-24.5, 20.5, 'h', 1.4, 'dbl'), (-24.5, 24.6, 'h', 1.4, 'dbl'), (-31, 22.0, 'v', 0.1, 'win'),
       (-19.5, 24.6, 'h', 1.0, 'r'), (-12.5, 24.6, 'h', 1.0, 'r'), (-14, 27, 'h', 1.5, 'ext'), (-9, 8.6, 'v', 1.0, 'r'), (-7.5, 7.6, 'h', 1.0, 'r'), (-2, 8.3, 'v', 1.2, 'sw'),
       (-0.4, 12.6, 'h', 1.6, 'sw'), (-3, 14, 'v', 1.0, 'r'), (-6, 16, 'h', 1.2, 'r'), (0.3, 15.4, 'h', 1.4, 'dbl'), (-0.5, 18.4, 'h', 1.4, 'dbl'), (5, 18.4, 'h', 1.4, 'dbl'),
       (8, 15.8, 'v', 1.4, 'dbl'), (8, 20, 'v', 1.4, 'dbl'), (4.3, 15.4, 'h', 1.0, 'r'), (-6, 24.6, 'h', 1.2, 'r'), (5, 24.6, 'h', 1.4, 'dbl'),
       (10, -6, 'h', 2.4, 'auto'), (10, -3.5, 'h', 2.0, 'auto'), (13.75, -6, 'h', 1.8, 'ext'), (15.5, -4, 'v', 1.4, 'dbl'), (17.75, -6, 'h', 3.6, 'auto'), (17.25, -2, 'h', 3.0, 'auto'),
       (12, 0, 'v', 1.0, 'r'), (12, 4, 'v', 1.0, 'r'), (14.5, 0, 'v', 1.0, 'r'), (14.5, 4, 'v', 1.0, 'r'), (10, 3, 'h', 1.0, 'sw'), (15.25, 6, 'h', 1.5, 'dbl'), (8, 1.5, 'v', 1.0, 'r'),
       (11.5, 8, 'v', 1.2, 'r'), (11.5, 12, 'v', 1.2, 'r'), (11.5, 15.1, 'v', 2.0, 'dbl'), (11.5, 17.6, 'v', 1.0, 'r'), (11.5, 20, 'v', 1.2, 'dbl'),
       (11.6, 22.8, 'v', 1.4, 'lift'), (13.75, 21, 'h', 2.4, 'dbl'), (11.6, 25.8, 'v', 1.6, 'dbl'), (4.6, 7.6, 'h', 4.6, 'lift'), (-7.5, 9.6, 'h', 1.2, 'lift')],
 '1': [(-28.8, 7.6, 'h', 1.8, 'dbl'), (-30, -3.3, 'v', 1.6, 'dbl'), (-30, 2.1, 'v', 1.6, 'dbl'), (-30, 6.2, 'v', 1.2, 'r'), (-27.6, -4.5, 'v', 1.0, 'r'), (-27.6, 0, 'v', 1.4, 'dbl'),
       (-27.6, 5, 'v', 1.2, 'r'), (-25, 7.6, 'h', 3.0, 'win'), (-18, -3.75, 'v', 1.0, 'r'), (-18, 0.75, 'v', 1.0, 'r'), (-18, 5.3, 'v', 1.0, 'r'),
       (-29.8, 10.4, 'h', 2.0, 'dbl'), (-30.5, 15.5, 'v', 1.2, 'dbl'), (-30.5, 20.1, 'v', 1.2, 'dbl'), (-30.5, 24.7, 'v', 1.2, 'dbl'), (-28, 12.4, 'v', 1.2, 'sw'),
       (-28, 17.2, 'v', 1.6, 'dbl'), (-28, 22.3, 'v', 1.2, 'dbl'), (-28, 25.8, 'v', 1.6, 'dbl'), (-23, 25.8, 'v', 1.6, 'dbl'), (-32.2, 10.4, 'h', 1.0, 'sw'), (-4, 7.6, 'h', 1.2, 'sw'),
       (0.8, 12.6, 'h', 1.8, 'dbl'), (0.8, 15.4, 'h', 1.8, 'dbl'), (-7, 18.5, 'h', 1.4, 'dbl'), (5.8, 18.5, 'h', 1.0, 'r'),
       (-6.9, 21.5, 'h', 1.6, 'dbl'), (-2.6, 21.5, 'h', 1.6, 'dbl'), (1.6, 21.5, 'h', 1.6, 'dbl'), (5.9, 21.5, 'h', 1.6, 'dbl'),
       (8, -2.5, 'v', 1.6, 'dbl'), (11, 1, 'h', 1.8, 'dbl'), (14, -2.5, 'v', 1.0, 'r'), (17, 1, 'h', 1.0, 'r'), (12.8, 8, 'h', 1.8, 'dbl'),
       (14, 11.5, 'v', 1.8, 'auto'), (14, 21.5, 'v', 1.8, 'auto'), (17, 15, 'h', 1.2, 'r'), (17, 18, 'h', 1.2, 'r'), (14, 16.5, 'v', 1.2, 'r'), (17, 25, 'h', 1.2, 'r'), (14, 26, 'v', 1.2, 'r'),
       (11.6, 10, 'v', 1.2, 'r'), (11.6, 19.5, 'v', 1.2, 'r'), (9.8, 24.6, 'h', 1.4, 'lift'), (11.6, 25.8, 'v', 1.6, 'dbl'), (4.6, 7.6, 'h', 4.6, 'lift'), (-7.5, 9.6, 'h', 1.2, 'lift'), (4.3, 12.6, 'h', 1.0, 'r'), (-9, 8.6, 'v', 1.0, 'r')],
 'R': [(4.6, 7.6, 'h', 4.6, 'lift'), (-14, 3.6, 'v', 1.6, 'auto'), (-4, 7.6, 'h', 1.2, 'sw'), (-21, 3.6, 'v', 1.2, 'r'), (-24, 1.0, 'h', 1.0, 'r'), (-27, 2.0, 'v', 1.2, 'r'),
       (-31.5, 1.0, 'h', 1.2, 'r'), (-33.5, 3.0, 'h', 1.0, 'r'), (-29, 3.0, 'h', 1.0, 'r'), (-24, 6.0, 'h', 1.2, 'r'), (-31.5, -6.0, 'h', 1.6, 'ext'),
       (-17.5, -1.5, 'h', 1.0, 'r'), (-17.5, 2.5, 'h', 1.0, 'r'), (-17.5, 4.7, 'h', 1.2, 'sw'), (-32.2, 13.2, 'h', 1.0, 'ext'),
       (9.8, 21.0, 'h', 1.4, 'lift'), (10, 19, 'h', 3.0, 'auto'), (13, 25, 'v', 1.2, 'ext')],
}
