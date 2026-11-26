"""Rendert eine geometrische Kontrollansicht aus einem vom Planer exportierten GLB."""
import argparse
import hashlib
import json
import math
import os
import shutil
import struct
import tempfile
from pathlib import Path


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def unit(v):
    import numpy as np
    length = np.linalg.norm(v)
    if not np.isfinite(length) or length < 1e-8:
        raise ValueError('Kamera und Blickrichtung prüfen.')
    return v / length


def clip_near(vertices, near=.03):
    """Schneidet ein Dreieck im Kameraraum an der vorderen Sichtgrenze."""
    result = []
    for a, b in zip(vertices, [*vertices[1:], vertices[0]]):
        if a[2] >= near:
            result.append(a)
        if (a[2] >= near) != (b[2] >= near):
            result.append(a + (b - a) * ((near - a[2]) / (b[2] - a[2])))
    return result


def fill_triangle(points, width, height, focal, shade, frame, depths):
    import numpy as np
    p = np.asarray(points)
    reciprocal = 1 / p[:, 2]
    x = width / 2 + p[:, 0] * focal * reciprocal
    y = height / 2 - p[:, 1] * focal * reciprocal
    left, right = max(0, math.floor(min(x))), min(width, math.ceil(max(x)) + 1)
    top, bottom = max(0, math.floor(min(y))), min(height, math.ceil(max(y)) + 1)
    if left >= right or top >= bottom:
        return
    area = (y[1]-y[2])*(x[0]-x[2]) + (x[2]-x[1])*(y[0]-y[2])
    if abs(area) < 1e-8:
        return
    yy, xx = np.ogrid[top:bottom,left:right]
    dx, dy = xx + .5 - x[2], yy + .5 - y[2]
    a = ((y[1]-y[2])*dx + (x[2]-x[1])*dy) / area
    b = ((y[2]-y[0])*dx + (x[0]-x[2])*dy) / area
    c = 1 - a - b
    invz = a*reciprocal[0] + b*reciprocal[1] + c*reciprocal[2]
    buffer = depths[top:bottom,left:right]
    visible = (a >= 0) & (b >= 0) & (c >= 0) & (invz > buffer)
    buffer[visible] = invz[visible]
    frame[top:bottom,left:right][visible] = shade


def render(model, camera, image):
    import numpy as np
    from PIL import Image
    data = model.read_bytes()
    magic, version, total, size, chunk = struct.unpack_from('<4sIII4s',data)
    if (magic, version, total, chunk) != (b'glTF', 2, len(data), b'JSON'):
        raise ValueError('Ein eigenständiges GLB aus dem Planer wählen.')
    doc = json.loads(data[20:20+size])
    binary = memoryview(data)[28+size:]
    def accessor(i):
        a = doc['accessors'][i]
        view = doc['bufferViews'][a['bufferView']]
        dim = {'VEC3':3, 'SCALAR':1}[a['type']]
        dtype = np.dtype({5126:'<f4',5125:'<u4',5123:'<u2',5121:'u1'}[a['componentType']])
        stride = view.get('byteStride', dtype.itemsize * dim)
        return np.ndarray((a['count'],dim), dtype, binary,
                          offset=view.get('byteOffset',0)+a.get('byteOffset',0),
                          strides=(stride,dtype.itemsize))
    width, height = camera['breite'], camera['hoehe']
    fov = camera['bildwinkel_horizontal_grad']
    if not (64 <= width <= 4096 and 64 <= height <= 4096 and 5 <= fov <= 150):
        raise ValueError('Bildgrösse (64–4096 px) und horizontalen Bildwinkel (5–150°) prüfen.')
    eye = np.array(camera['auge_m'], dtype=float)
    front = unit(np.asarray(camera['ziel_m']) - eye)
    right = unit(np.cross(front,[0.,1.,0.]))
    up = unit(np.cross(right,front))
    axes = np.column_stack([right,up,front])
    focal = .5 * width / math.tan(math.radians(fov/2))
    frame = np.full((height,width,3),[231,236,235],dtype='uint8')
    depths = np.zeros((height,width),dtype='float32')
    light = unit(np.array([-.35,.85,.41]))
    scene = next((i for i, item in enumerate(doc['scenes']) if item.get('name')=='Innenraum'),doc.get('scene',0))
    for idx in doc['scenes'][scene]['nodes']:
        node = doc['nodes'][idx]
        if node.get('children') or 'matrix' in node:
            raise ValueError('Diese Modellhierarchie in einem GLB-Renderer öffnen.')
        if 'mesh' not in node:
            continue
        translation = np.array(node.get('translation',[0.,0.,0.]))
        scale = np.array(node.get('scale',[1.,1.,1.]))
        # Der Planer setzt Möbel mit einer Drehung um die vertikale Achse.
        qx,qy,qz,qw = node.get('rotation',[0,0,0,1])
        if abs(qx)+abs(qz) > 1e-7:
            raise ValueError('Die Kontrollkamera erwartet eine Drehung um die Y-Achse.')
        cosine, sine = 1-2*qy*qy, 2*qy*qw
        rotation = np.array([[cosine,0,sine],[0,1,0],[-sine,0,cosine]])
        for prim in doc['meshes'][node['mesh']]['primitives']:
            if prim.get('mode',4) != 4:
                raise ValueError('Kontrollrenderer unterstützt Dreiecksmeshes.')
            mat = doc['materials'][prim['material']] if 'material' in prim else {}
            rgba = mat.get('pbrMetallicRoughness',{}).get('baseColorFactor',[.8,.8,.8,1])
            if rgba[3] < .5:
                continue
            world = (accessor(prim['attributes']['POSITION'])*scale) @ rotation.T + translation
            camera_points = (world - eye) @ axes
            indices = accessor(prim['indices']).reshape(-1,3) if 'indices' in prim else np.arange(len(world)).reshape(-1,3)
            for tri in indices:
                v = camera_points[tri]
                if v[:,2].max() < .03:
                    continue
                polygon = list(v) if v[:,2].min() >= .03 else clip_near(list(v))
                if len(polygon) < 3:
                    continue
                a,b,c = world[tri]
                normal = np.cross(b-a,c-a)
                length = np.linalg.norm(normal)
                if length < 1e-12:
                    continue
                lum = .56 + .44 * abs(np.dot(normal,light)/length)
                shade = np.uint8(255*np.clip(np.array(rgba[:3])*lum,0,1)**(1/2.2))
                for n in range(1,len(polygon)-1):
                    fill_triangle([polygon[0],polygon[n],polygon[n+1]],width,height,focal,shade,frame,depths)
    if not np.any(depths):
        raise ValueError('Kamera zeigt an der Szene vorbei.')
    Image.fromarray(frame).save(image)
    return scene


def create(model, camera_file, output):
    if output.exists():
        raise ValueError('Einen neuen Ansichtsordner wählen.')
    output.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        folder = Path(tmp)/'ansicht'
        folder.mkdir()
        camera = json.loads(camera_file.read_text(encoding='utf-8'))
        model_hash = digest(model)
        scene = render(model,camera,folder/'Original.png')
        if digest(model) != model_hash:
            raise ValueError('Modell während des Renderns verändert.')
        record = {'modell_sha256':model_hash,'original_sha256':digest(folder/'Original.png'),
                  'szene':scene,'kamera':camera}
        (folder/'Nachweis.json').write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
        os.rename(folder,output)


def check(model, folder):
    record = json.loads((folder/'Nachweis.json').read_text(encoding='utf-8'))
    if digest(model)!=record['modell_sha256'] or digest(folder/'Original.png')!=record['original_sha256']:
        raise ValueError('Modell oder Originalrender weicht vom Nachweis ab.')
    if (folder/'Vergleich.json').exists():
        comparison = json.loads((folder/'Vergleich.json').read_text(encoding='utf-8'))
        final = folder/comparison['datei']
        if digest(final)!=comparison['magazin_sha256'] or comparison['original_sha256']!=record['original_sha256']:
            raise ValueError('Magazinbild oder zugehöriger Originalrender verändert.')
    return record


def image_reference(model, folder, plan_path, architecture):
    from planen import read, plan_digest, check_plan

    plan = read(plan_path)
    check_plan(plan)
    report = read(model.parent/'Stellprobe.json')
    if report.get('plan_sha256') != plan_digest(plan):
        raise ValueError('Grundriss und Stellprobe gehören zu verschiedenen Ständen. Aktuelle Variante exportieren.')
    if report.get('architektur_sha256') != digest(architecture):
        raise ValueError('Die geprüfte leere Architektur gehört zu einem anderen Modellstand.')
    record = check(model, folder)
    variant = next((v for v in report['varianten'] if v['kennung'] == model.stem), None)
    if not variant or variant.get('modell_sha256') != record['modell_sha256']:
        raise ValueError('Die gerenderte Variante stimmt mit dem Modellexport der Stellprobe nicht überein.')
    return (folder/'Original.png').resolve()


def accept(model, folder, magazine, notes):
    from PIL import Image
    record = check(model,folder)
    with Image.open(magazine) as im:
        im.verify()
        extension={'JPEG':'.jpg','PNG':'.png','WEBP':'.webp'}[im.format]
    if not notes.strip():
        raise ValueError('Den tatsächlichen visuellen Befund angeben.')
    final = folder/('Magazin'+extension)
    if final.exists() or (folder/'Vergleich.json').exists():
        raise ValueError('Für Änderungen eine eigene Ansichtsrevision verwenden.')
    with final.open('xb') as dst, magazine.open('rb') as src:
        shutil.copyfileobj(src,dst)
    comparison={'datei':final.name,'magazin_sha256':digest(final),
                'original_sha256':record['original_sha256'],'sichtbefund':notes}
    try:
        with (folder/'Vergleich.json').open('x',encoding='utf-8') as f:
            json.dump(comparison,f,indent=2,ensure_ascii=False)
    except Exception:
        final.unlink()
        raise


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest='action',required=True)
    for cmd,args in [('rendern',['modell','kamera','ordner']),('pruefen',['modell','ordner']),
                     ('bildvorlage',['modell','ordner','plan','architektur']),
                     ('zuordnen',['modell','ordner','magazin'])]:
        p=sub.add_parser(cmd)
        for arg in args:
            p.add_argument(arg,type=Path)
        if cmd=='zuordnen':
            p.add_argument('--sichtbefund',required=True)
    args=parser.parse_args()
    if args.action=='rendern':
        create(args.modell,args.kamera,args.ordner)
    elif args.action=='bildvorlage':
        try:
            print(image_reference(args.modell, args.ordner, args.plan, args.architektur))
        except (OSError, ValueError, KeyError) as exc:
            parser.exit(1, f'Keine geprüfte Bildvorlage. {exc}\n')
    elif args.action=='zuordnen':
        accept(args.modell,args.ordner,args.magazin,args.sichtbefund)
    else:
        check(args.modell,args.ordner)
        print('Dateizuordnung bestätigt.')
