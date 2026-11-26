"""Exportiert zuerst die leere Architektur, mit einer Variantendatei auch die Einrichtung."""
import argparse
import hashlib
import json
import math
import os
import re
import tempfile
from collections import Counter
from html import escape
from pathlib import Path
from xml.etree import ElementTree as ET

from geometrie import door_sectors, edges, footprint, overlap, within, triangles, wallframe
from modell import Scene

def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def plan_digest(plan):
    data = json.dumps(plan, sort_keys=True, ensure_ascii=False, allow_nan=False).encode('utf-8')
    return hashlib.sha256(data).hexdigest()


def check_plan(plan):
    questions = plan.get('offene_modellfragen', [])
    if not isinstance(questions, list) or any(not isinstance(q, str) or not q.strip() for q in questions):
        raise ValueError('offene_modellfragen als Liste konkreter Fragen eintragen.')
    questions = list(questions)
    if not str(plan.get('quelle') or '').strip() or not plan.get('raeume') or not plan.get('waende'):
        questions.append('Kannst du die lesbare Grundrissseite der gewünschten Wohnung anhängen?')
    scale_reference = plan.get('massbezug')
    if not isinstance(scale_reference, str) or scale_reference.strip().casefold() in {
        '', '?', 'offen', 'unbekannt', 'fehlt', 'kein massstab', 'ohne massstab', 'unklar'
    }:
        questions.append('Wie lang ist eine auf dem Grundriss eindeutig erkennbare Wand innen, und welche Wand ist es?')
    height = plan.get('hoehe')
    if type(height) not in (float, int) or not math.isfinite(height) or height <= 0:
        questions.append('Wie hoch ist der Raum vom fertigen Boden bis zur Decke?')
    if questions:
        raise ValueError('Vor dem 3D-Modell klären:\n' + '\n'.join(dict.fromkeys(questions)))
    if len({r['name'] for r in plan['raeume']}) != len(plan['raeume']):
        raise ValueError('Raumnamen müssen eindeutig sein.')


def candidates(poly, width, depth):
    # Along the walls, with the front towards the room. Long walls first.
    for a,b in sorted(edges(poly),key=lambda e:-math.dist(*e)):
        length=math.dist(a,b)
        if length < width+.08:
            continue
        dx,dz=(b[0]-a[0])/length,(b[1]-a[1])/length
        last=(length-width)/2-.03
        offsets=[0] + [s*n*.15 for n in range(1,int(last/.15)+1) for s in (1,-1)]
        for offset in offsets:
            for side in (1,-1):
                gap=(depth/2+.04)*side
                angle=math.degrees(math.atan2(-dz*side,dx*side))
                yield ((a[0]+b[0])/2+offset*dx-gap*dz,(a[1]+b[1])/2+offset*dz+gap*dx,angle)
    xs,zs=zip(*poly)
    for j in range(math.ceil((max(zs)-min(zs))/.30)):
        for i in range(math.ceil((max(xs)-min(xs))/.30)):
            for yaw in (0,90):
                yield (min(xs)+(i+.5)*.30,min(zs)+(j+.5)*.30,yaw)


def dimensions(item, owned):
    model=item['dimension']
    measured=owned.get('istmass_cm',model)
    check=measured if 'istmass_cm' in owned else owned.get('pruefmass_cm',model)
    if len(measured)!=3 or len(check)!=3 or min(*measured,*check)<=0:
        raise ValueError('Ungültige Möbelmasse: '+item['id'])
    return [x/100 for x in check], [measured[i]/model[i] for i in (0,2,1)]


def blockers(plan, include_walls=False):
    blocked=[]
    for wall in plan['waende']:
        if include_walls:
            length,point=wallframe(wall)
            prev=0
            half=wall['dicke']/2
            def block(start,end,low,high):
                if end>start and high>low:
                    poly=[point(start,-half),point(end,-half),point(end,half),point(start,half)]
                    blocked.append((poly,low,high,wall['name']))
            for op in sorted(wall.get('oeffnungen',[]),key=lambda o:o['von']):
                block(prev,op['von'],0,plan['hoehe'])
                if op['art']=='fenster':
                    block(op['von'],op['bis'],0,plan['hoehe'])
                else:
                    block(op['von'],op['bis'],0,op['unten'])
                    block(op['von'],op['bis'],op['oben'],plan['hoehe'])
                prev=op['bis']
            block(prev,length,0,plan['hoehe'])
        for opening in wall.get('oeffnungen',[]):
            for poly in door_sectors(wall,opening):
                blocked.append((poly,opening['unten'],opening['oben'],opening['name']))
    for zone in [*plan.get('einbauten',[]),*plan.get('freihalten',[])]:
        poly=zone['polygon']
        parts=([poly[i] for i in tri] for tri in triangles(poly)) if include_walls else [poly]
        for part in parts:
            blocked.append((part,zone.get('unten',0),zone.get('oben',plan['hoehe']),zone['name']))
    return blocked


def arrange(plan, variant, catalog, profile):
    rooms={r['name']:r for r in plan['raeume']}
    owned=profile['bestand']
    entries=[dict(e) for e in variant['auswahl']]
    excluded={brand.casefold() for brand in profile.get('ausgeschlossene_moebelmarken', [])}
    skipped=variant.get('auslassen',{})
    counts=Counter(e['id'] for e in entries)
    unresolved=[]
    for key,rec in owned.items():
        if key not in catalog or rec['anzahl']<1 or counts[key]>rec['anzahl']:
            raise ValueError('Katalog-ID oder verfügbare Stückzahl prüfen: '+key)
        if key in skipped:
            if counts[key] or not skipped[key]:
                raise ValueError('Auslassung widersprüchlich oder ohne Grund: '+key)
            unresolved.append({'id':key,'anzahl':rec['anzahl'],'grund':skipped[key]})
        else:
            entries.extend({'id':key} for _ in range(rec['anzahl']-counts[key]))
    # Reserve space for owned pieces first, honouring fixed positions within each group.
    entries.sort(key=lambda e:(e['id'] not in owned, 'pose' not in e))
    placed=[]
    occupied=blockers(plan, include_walls=True)
    for entry in entries:
        key=entry['id']
        item=catalog[key]
        if key not in owned and item.get('marke', '').casefold() in excluded:
            unresolved.append({'id':key, 'grund':'Marke für Neukäufe im Profil ausgeschlossen. Passende Alternative auswählen.'})
            continue
        options=entry.get('raeume',[name for name,r in rooms.items() if r.get('wohnbereich')])
        if any(name not in rooms for name in options):
            raise ValueError('Unbekannter Raum für '+key)
        if 'pose' in entry and len(options)!=1:
            raise ValueError('Eine feste Position benötigt genau einen Raum: '+key)
        (w,d,h),scale=dimensions(item,owned.get(key,{}))
        y=entry.get('y',0)
        reason='Kein passender Raum zur Auswahl.'
        found=False
        for name in options:
            room=rooms[name]['polygon']
            poses=[entry['pose']] if 'pose' in entry else candidates(room,w,d)
            reason='Keine konfliktfreie Position im geprüften Suchraster. Andere Anordnung prüfen.'
            for x,z,angle in poses:
                rect=footprint(x,z,angle,w,d)
                if not within(rect,room):
                    if 'pose' in entry:
                        reason='Prüfhülle ausserhalb der Raumkontur.'
                    continue
                if y<0 or y+h>plan['hoehe']+.001:
                    reason='Höhe ausserhalb des Raums.'
                    continue
                conflict=next((tag for poly,lo,hi,tag in occupied
                               if y<hi-.0001 and y+h>lo+.0001 and overlap(rect,poly)),None)
                if conflict:
                    if 'pose' in entry:
                        reason='Überschneidung mit '+conflict+'.'
                    continue
                placed.append({'id':key,'raum':name,'pose':[x,z,angle],'y':y,
                               'pruefhuelle':rect,'skala':scale,
                               **({'funktion':entry['funktion']} if 'funktion' in entry else {})})
                occupied.append((rect,y,y+h,item['name']))
                found=True
                break
            if found:
                break
        if not found:
            unresolved.append({'id':key,'raeume':options,'grund':reason})
    return placed,unresolved


def draw(path, plan, placed, catalog):
    points=[p for r in plan['raeume'] for p in r['polygon']]
    points.extend(p for w in plan['waende'] for p in (w['a'],w['b']))
    xs,zs=zip(*points)
    box=(min(xs)-.35,min(zs)-.35,max(xs)-min(xs)+.7,max(zs)-min(zs)+.7)
    e=ET.Element('svg',xmlns='http://www.w3.org/2000/svg',viewBox=' '.join(map(str,box)),width='100%',height='100%')
    def polygon(poly,fill,label):
        node=ET.SubElement(e,'polygon',points=' '.join(f'{x:.4f},{z:.4f}' for x,z in poly),fill=fill,stroke='#5d635c',**{'stroke-width':'.014'})
        ET.SubElement(node,'title').text=label
    for room in plan['raeume']:
        polygon(room['polygon'],'#f6f2e9',room['name'])
    for w in plan['waende']:
        length,point=wallframe(w)
        prev=0
        for opening in sorted(w.get('oeffnungen',[]),key=lambda o:o['von'])+[{'von':length,'bis':length}]:
            if opening['von']>prev:
                t=w['dicke']/2
                polygon([point(prev,-t),point(opening['von'],-t),point(opening['von'],t),point(prev,t)],'#454b46',w['name'])
            if opening.get('art')=='fenster':
                polygon([point(opening['von'],-.02),point(opening['bis'],-.02),point(opening['bis'],.02),point(opening['von'],.02)],'#8fb7c1',opening['name'])
            prev=opening['bis']
    for poly,_,__,tag in blockers(plan):
        polygon(poly,'#dedcca',tag)
    for item in sorted(placed,key=lambda p:p['y']):
        polygon(item['pruefhuelle'],'#c1d2c0',catalog[item['id']]['name'])
        x,z,_=item['pose']
        ET.SubElement(e,'text',x=str(x),y=str(z),fill='#20382e',**{'font-family':'sans-serif','font-size':'.14','text-anchor':'middle'}).text=item['id']
    ET.ElementTree(e).write(path,encoding='utf-8',xml_declaration=True)


def overview(out, report, catalog, owned):
    sections = []
    for variant in report['varianten']:
        key = escape(variant['kennung'])
        counts = Counter((p['raum'],p['id']) for p in variant['platziert'])
        rows = []
        for (room,item_id),number in counts.items():
            item = catalog[item_id]
            label = 'Bestand' if item_id in owned else ('Platzhalter' if item.get('marke')=='Planungsmodell' else 'Option')
            rows.append(f"<tr><td>{escape(room)}</td><td>{item_id}</td><td>{escape(item['name'])}</td><td>{number}</td><td>{label}</td></tr>")
        open_list = ''.join(f"<li>{escape(catalog[p['id']]['name'])} · {escape(p['grund'])}</li>" for p in variant['offen'])
        open_list += ''.join(f'<li>{escape(note)}</li>' for note in variant.get('offene_vorgaben',[]))
        sections.append(f"""<section><h2>{key}</h2><p>{escape(variant['wunsch'])}</p>
        <a href="{key}.svg"><img src="{key}.svg" alt="Grundriss der Variante {key}"></a>
        <p><a href="{key}.glb" download>3D-Modell herunterladen</a> · <a href="{key}.svg">Stellplan öffnen</a></p>
        <details><summary>Möbelliste ({len(variant['platziert'])} Platzierungen)</summary>
        <table><thead><tr><th>Raum</th><th>ID</th><th>Möbel</th><th>Anzahl</th><th>Status</th></tr></thead>
        <tbody>{''.join(rows)}</tbody></table></details>
        {('<h3>Offene Möbel und Vorgaben</h3><ul>'+open_list+'</ul>') if open_list else ''}</section>""")
    assumptions = ''.join(f'<li>{escape(a)}</li>' for a in report['annahmen'])
    html = f"""<!doctype html><html lang="de-CH"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
    <title>Einrichtungsvarianten</title><style>
    *{{box-sizing:border-box}} body{{font:16px/1.5 system-ui,sans-serif;color:#223930;background:#f8f7f2;max-width:1200px;margin:auto;padding:3vw}}
    h1,h2{{font-family:Georgia,serif;font-weight:500}}h1{{font-size:2.6rem;margin-bottom:0}}h2{{font-size:2rem;margin:.2em 0}}
    main{{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,400px),1fr));gap:2rem}}section{{border-top:2px solid #476553}}
    img{{width:100%;height:25rem}}a{{color:#215740}}th,td{{text-align:left;border-bottom:1px solid #d5d9d3;padding:.3em}}
    details{{overflow-x:auto}}summary{{cursor:pointer}}footer{{margin-top:3em;border-top:1px solid #a9b2a6}}
    </style><h1>Einrichtungsvarianten</h1><p><a href="Architektur.glb" download>Leeres 3D-Modell herunterladen</a></p>
    <main>{''.join(sections)}</main><footer><h2>Masse und Annahmen</h2><p>{escape(report['massbezug'])}</p><ul>{assumptions}</ul></footer></html>"""
    (out/'Vergleich.html').write_text(html,encoding='utf-8')


def build(plan, variants, destination, project):
    check_plan(plan)
    if destination.exists():
        raise ValueError('Ausgabe existiert bereits. Für eine Revision einen neuen Ordner verwenden.')
    destination.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=destination.parent) as tmp:
        out=Path(tmp)/'Modelle'
        out.mkdir()
        arch=Scene()
        arch.architecture(plan)
        arch.save(out/'Architektur.glb')
        draw(out/'Architektur.svg',plan,[],{})
        report = None
        if variants is not None:
            report = furnish(plan, variants, project, out)
        os.rename(out,destination)
    return report


def furnish(plan, variants, project, out):
    catalog={i['id']:i for i in read(project/'Inventar/Katalog.json')}
    if any(not re.fullmatch('[A-Za-z0-9_-]+',key) for key in catalog):
        raise ValueError('Möbel-IDs benötigen Buchstaben, Zahlen, Bindestrich oder Unterstrich.')
    profile=read(project/'Profil.json')
    names=[v['kennung'] for v in variants]
    if not names or len(names)!=len(set(names)) or any(not re.fullmatch('[A-Za-z0-9_-]+',n) or n.casefold()=='architektur' for n in names) or len(set(n.casefold() for n in names))!=len(names):
        raise ValueError('Jede Variante braucht eine eigene eindeutige Dateikennung.')
    report={'massbezug':plan['massbezug'],'annahmen':plan['annahmen'],'varianten':[],
            'plan_sha256':plan_digest(plan),
            'architektur_sha256':hashlib.sha256((out/'Architektur.glb').read_bytes()).hexdigest()}
    for v in variants:
        name=v['kennung']
        scene=Scene()
        scene.architecture(plan)
        placed,missing=arrange(plan,v,catalog,profile)
        open_rules=[]
        for rule in profile.get('anforderungen',[]):
            count=sum(1 for p in placed if p.get('funktion',catalog[p['id']].get('funktion'))==rule['funktion']
                      and (not rule.get('raum') or p['raum']==rule['raum']))
            if count<rule['mindestens']:
                open_rules.append(f"{rule['funktion']}: {count} von {rule['mindestens']} platziert.")
        for p in placed:
            scene.furniture(catalog[p['id']],p,project/'Inventar',p['skala'])
        model_path = out/(name+'.glb')
        scene.save(model_path)
        draw(out/(name+'.svg'),plan,placed,catalog)
        report['varianten'].append({'kennung':name,'wunsch':v.get('wunsch',''),'platziert':placed,'offen':missing,'offene_vorgaben':open_rules,
                                    'modell_sha256':hashlib.sha256(model_path.read_bytes()).hexdigest()})
    overview(out,report,catalog,profile['bestand'])
    (out/'Stellprobe.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n')
    return report


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('grundriss', type=Path)
    parser.add_argument('varianten', type=Path, nargs='?', help='Für die leere Architektur weglassen.')
    parser.add_argument('ausgabe', type=Path)
    args=parser.parse_args()
    try:
        variants = read(args.varianten) if args.varianten is not None else None
        report = build(read(args.grundriss), variants, args.ausgabe, args.grundriss.resolve().parent)
    except (OSError, ValueError) as exc:
        parser.exit(1, f'{exc}\n')
    if report is None:
        print(f'Leeres 3D-Modell und Kontrollgrundriss: {args.ausgabe}')
        raise SystemExit(0)
    for v in report['varianten']:
        print(f"{v['kennung']}: {len(v['platziert'])} platziert, {len(v['offen']) + len(v['offene_vorgaben'])} offen")
        for note in v['offene_vorgaben']:
            print('  '+note)
        for item in v['offen']:
            print(f"  {item['id']}: {item['grund']}")
