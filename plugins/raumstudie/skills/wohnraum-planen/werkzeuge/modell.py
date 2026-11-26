"""Erstellt eine eigenständige GLB-Szene mit den Originalmeshes des Möbelkatalogs."""
import json
import math
import struct
from geometrie import triangles, edges, wallframe, door_sectors, footprint


class Scene:
    def __init__(self):
        self.data = bytearray()
        self.doc = {'asset': {'version':'2.0', 'generator':'Raumstudie'}, 'scene':0,
                    'scenes':[{'nodes':[]}], 'nodes':[], 'meshes':[], 'materials':[],
                    'bufferViews':[], 'accessors':[], 'images':[], 'textures':[], 'samplers':[]}
        self.cache = {}
        self.ceiling_nodes = []
        for name, color in [('Boden',[.62,.43,.26,1]), ('Wand',[.90,.89,.85,1]),
                            ('Fenster',[.36,.65,.72,.26]), ('Einbau',[.40,.43,.40,1])]:
            self.doc['materials'].append({'name':name,'doubleSided':True,
                'pbrMetallicRoughness':{'baseColorFactor':color,'metallicFactor':0,'roughnessFactor':.8},
                **({'alphaMode':'BLEND'} if color[-1]<1 else {})})

    def append(self, data):
        self.data.extend(bytes(-len(self.data) % 4))
        offset = len(self.data)
        self.data.extend(data)
        return offset

    def add_node(self, node):
        self.doc['scenes'][0]['nodes'].append(len(self.doc['nodes']))
        self.doc['nodes'].append(node)

    def volume(self, name, poly, low, high, material):
        if high <= low:
            return
        verts = []
        def face(a,b,c):
            verts.extend([a,b,c])
        for i,j,k in triangles(poly):
            for height, order in [(high,(k,j,i)),(low,(i,j,k))]:
                face(*[(poly[n][0],height,poly[n][1]) for n in order])
        for (x,z),(xx,zz) in edges(poly):
            a,b,c,d=(x,low,z),(xx,low,zz),(xx,high,zz),(x,high,z)
            face(a,c,b)
            face(a,d,c)
        raw = b''.join(struct.pack('<3f',*v) for v in verts)
        view = len(self.doc['bufferViews'])
        self.doc['bufferViews'].append({'buffer':0,'byteOffset':self.append(raw),'byteLength':len(raw),'target':34962})
        accessor = len(self.doc['accessors'])
        self.doc['accessors'].append({'bufferView':view,'componentType':5126,'count':len(verts),'type':'VEC3',
                                      'min':list(map(min,zip(*verts))),'max':list(map(max,zip(*verts)))})
        mesh = len(self.doc['meshes'])
        self.doc['meshes'].append({'name':name,'primitives':[{'attributes':{'POSITION':accessor},'material':material}]})
        self.add_node({'name':name,'mesh':mesh})

    def architecture(self, plan):
        self.doc['asset']['extras'] = {k:plan[k] for k in ('quelle','massbezug','annahmen')}
        for room in plan['raeume']:
            self.volume(room['name'],room['polygon'],-.05,0,0)
            if not room.get('offen_nach_oben',False):
                self.volume('Decke '+room['name'],room['polygon'],plan['hoehe'],plan['hoehe']+.045,1)
                self.ceiling_nodes.append(self.doc['scenes'][0]['nodes'].pop())
        for obj in plan.get('einbauten',[]):
            self.volume(obj['name'],obj['polygon'],obj.get('unten',0),obj['oben'],3)
        for w in plan['waende']:
            length, point = wallframe(w)
            def segment(left,right,bottom,top,mat=1,depth=None):
                if right-left < 1e-6 or top-bottom < 1e-6:
                    return
                t = (w['dicke']/2 if mat==1 else .008) if depth is None else depth/2
                poly = [point(left,-t),point(right,-t),point(right,t),point(left,t)]
                self.volume(w['name'], poly,bottom,top,mat)
            prev = 0
            for op in sorted(w.get('oeffnungen',[]),key=lambda o:o['von']):
                l,r,b,t = (op[k] for k in ('von','bis','unten','oben'))
                if not (prev <= l < r <= length+.001 and 0 <= b < t <= plan['hoehe']):
                    raise ValueError('Öffnung ausserhalb der Wand oder überlappend: '+w['name'])
                segment(prev,l,0,plan['hoehe'])
                segment(l,r,0,b)
                segment(l,r,t,plan['hoehe'])
                if op['art']=='fenster':
                    segment(l,r,b,t,2)
                    profile = op.get('rahmenbreite_m', 0)
                    if profile:
                        if not 0 < 2*profile < min(r-l, t-b):
                            raise ValueError('Rahmenbreite am Fenster prüfen: '+op['name'])
                        def frame(left, right, bottom, top):
                            segment(left, right, bottom, top, depth=profile)
                        frame(l,l+profile,b,t)
                        frame(r-profile,r,b,t)
                        frame(l+profile,r-profile,b,b+profile)
                        frame(l+profile,r-profile,t-profile,t)
                        for offset in op.get('pfosten_m', []):
                            if not profile < offset < r-l-profile:
                                raise ValueError('Fensterpfosten ausserhalb der Verglasung: '+op['name'])
                            frame(l+offset-profile/2,l+offset+profile/2,b+profile,t-profile)
                        for offset in op.get('riegel_m', []):
                            if not profile < offset < t-b-profile:
                                raise ValueError('Fensterriegel ausserhalb der Verglasung: '+op['name'])
                            frame(l+profile,r-profile,b+offset-profile/2,b+offset+profile/2)
                for sector in door_sectors(w, op):
                    hx,hz=sector[0]
                    ex,ez=sector[-1]
                    # Offener Türflügel auf der Innenseite des Schwenkbereichs.
                    dx,dz=ex-hx,ez-hz
                    leaf_radius=math.hypot(dx,dz)
                    tx,tz=-dz/leaf_radius*.018,dx/leaf_radius*.018
                    leaf_width=(r-l)/op['fluegel']
                    ex,ez=hx+dx/leaf_radius*leaf_width,hz+dz/leaf_radius*leaf_width
                    self.volume(op['name'],[(hx+tx,hz+tz),(ex+tx,ez+tz),
                                           (ex-tx,ez-tz),(hx-tx,hz-tz)],b,t,1)
                prev = r
            segment(prev,length,0,plan['hoehe'])

    def catalog_mesh(self, path):
        if path in self.cache:
            return self.cache[path]
        raw=path.read_bytes()
        n=struct.unpack_from('<I',raw,12)[0]
        src=json.loads(raw[20:20+n])
        if len(src['nodes'])!=1 or set(src['nodes'][0])-{'name','mesh','extras'} or src.get('extensionsRequired'):
            raise ValueError(f'{path.name}: für den Katalog als einzelnes, untransformiertes Mesh exportieren.')
        if len(src.get('buffers',[]))!=1 or 'uri' in src['buffers'][0]:
            raise ValueError('Katalogmodell braucht einen eingebetteten Binärpuffer.')
        if any('sparse' in a for a in src['accessors']) or any('bufferView' not in im for im in src.get('images',[])):
            raise ValueError('Modell mit eingebetteten Texturen und regulären Accessors exportieren.')
        if src.get('skins') or src.get('animations') or src.get('extensionsUsed'):
            raise ValueError('Katalogmodell als statisches Standard-glTF ohne Erweiterungen exportieren.')
        offsets={k:len(self.doc[k]) for k in ('bufferViews','accessors','images','textures','samplers','materials','meshes')}
        binary=raw[28+n:28+n+src['buffers'][0]['byteLength']]
        offset=self.append(binary)
        for v in src['bufferViews']:
            v['byteOffset']=offset+v.get('byteOffset',0)
        for a in src['accessors']:
            a['bufferView']+=offsets['bufferViews']
        for im in src.get('images',[]):
            im['bufferView']+=offsets['bufferViews']
        for t in src.get('textures',[]):
            t['source']+=offsets['images']
            if 'sampler' in t: t['sampler']+=offsets['samplers']
        for m in src.get('materials',[]):
            for source in (m,m.get('pbrMetallicRoughness', {})):
                for key, value in source.items():
                    if key.endswith('Texture') and isinstance(value,dict):
                        value['index']+=offsets['textures']
        for m in src['meshes']:
            for p in m['primitives']:
                if 'indices' in p:
                    p['indices']+=offsets['accessors']
                if 'material' in p:
                    p['material']+=offsets['materials']
                p['attributes']={k:v+offsets['accessors'] for k,v in p['attributes'].items()}
        for k in offsets:
            self.doc[k].extend(src.get(k,[]))
        mesh=offsets['meshes']+src['nodes'][0]['mesh']
        self.cache[path]=mesh
        return mesh

    def furniture(self, item, place, directory, scale):
        x,z,angle=place['pose']
        a=math.radians(angle)/2
        if not item.get('modell'):
            w,d,h=[n/100 for n in item['dimension']]
            idx=len(self.doc['materials'])
            self.doc['materials'].append({'name':item['name'],'doubleSided':True,
                'pbrMetallicRoughness':{'baseColorFactor':[*item.get('farbe',[.58,.42,.30]),1],
                                        'metallicFactor':0,'roughnessFactor':.85}})
            # Werte der Bauteile beziehen sich auf die unskalierte Modellhülle.
            for ux,uz,bw,bd,low,high in item.get('teile',[[0,0,1,1,0,1]]):
                self.volume(item['name'],footprint(ux*w,uz*d,0,bw*w,bd*d),low*h,high*h,idx)
                self.doc['nodes'][-1].update(translation=[x,place['y'],z],
                    rotation=[0,math.sin(a),0,math.cos(a)],scale=scale,
                    extras={'katalogId':item['id'],'raum':place['raum']})
            return
        path=(directory/item['modell']).resolve()
        if not path.is_relative_to(directory.resolve()):
            raise ValueError('Möbelmodelle müssen im Inventar des Projekts liegen.')
        self.add_node({'name':item['name'],'mesh':self.catalog_mesh(path),
                       'translation':[x,place['y'],z],'rotation':[0,math.sin(a),0,math.cos(a)],
                       'scale':scale,'extras':{'katalogId':item['id'],'raum':place['raum']}})

    def save(self, path):
        doc={k:v for k,v in self.doc.items() if v != []}
        open_nodes=self.doc['scenes'][0]['nodes']
        doc['scenes']=[{'name':'Stellmodell','nodes':open_nodes},
                       {'name':'Innenraum','nodes':open_nodes+self.ceiling_nodes}]
        doc['buffers']=[{'byteLength':len(self.data)}]
        header=json.dumps(doc,separators=(',',':'),ensure_ascii=False).encode()
        header+=b' '*(-len(header)%4)
        data=self.data+bytes(-len(self.data)%4)
        path.write_bytes(struct.pack('<4sII',b'glTF',2,28+len(header)+len(data))+
                         struct.pack('<I4s',len(header),b'JSON')+header+
                         struct.pack('<I4s',len(data),b'BIN\0')+data)
