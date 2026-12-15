"""Reordenar el Word editado conservando sus imágenes, estilos y demás partes OOXML.

La copia manual previa en docs/originales/hta-interfaz-2026-12-14 es la fuente.
No ejecutar el generador DOCX antiguo sobre la entrega manual: perdería entrevistas.
"""
from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
from xml.dom import minidom
import json,re,difflib,hashlib

BASE=Path(__file__).resolve().parents[1]
ORIGINAL=BASE/'docs/originales/hta-interfaz-2026-12-14/antes-de-reordenar.docx'
SOURCE=BASE/'docs/originales/hta-interfaz-2026-12-14/contenido-antes-de-reordenar.json'
DEST=BASE/'HTA_INTERFAZ_MOCKEADA_LINGUA_IA_V1.docx'
DATA=BASE/'docs/hta_interfaz_mockeada_v1/contenido.json'
W='http://schemas.openxmlformats.org/wordprocessingml/2006/main'
MAP={'1':'1','2':'3','3':'2'}

def flatten(n):
 yield n
 for c in n.get('children',[]):yield from flatten(c)

def refs(s,bare=False):
 pattern=r'(?<![\w.])([23])(?=\.\d|\b)' if bare else r'(?<![\w.])([23])(?=\.\d)'
 return re.sub(pattern,lambda m:MAP[m[1]],s)

def text(p):return ''.join(t.firstChild.data if t.firstChild else '' for t in p.getElementsByTagNameNS(W,'t'))

def set_text(p,new):
 nodes=list(p.getElementsByTagNameNS(W,'t'));old=text(p)
 if old==new:return
 assert nodes
 bounds=[];position=0
 for node in nodes:
  value=node.firstChild.data if node.firstChild else ''
  bounds.append((position,position+len(value)));position+=len(value)
 out=['']*len(nodes)
 def owner(pos):
  return next((i for i,(a,b) in enumerate(bounds) if a<=pos<b),len(nodes)-1)
 for tag,a,b,c,d in difflib.SequenceMatcher(None,old,new,autojunk=False).get_opcodes():
  if tag=='equal':
   for i,(left,right) in enumerate(bounds):
    x,y=max(a,left),min(b,right)
    if x<y:out[i]+=old[x:y]
  elif tag in ('replace','insert'):out[owner(a)]+=new[c:d]
 for node,value in zip(nodes,out):
  while node.firstChild:node.removeChild(node.firstChild)
  if value:node.appendChild(node.ownerDocument.createTextNode(value))

def main():
 data=json.loads(SOURCE.read_text());old_nodes=list(flatten(data['root']))
 old_titles={n['id']:n['title'] for n in old_nodes}
 # Preserve the wording corrected manually by the user.
 for n in old_nodes:
  if n['id']=='3.5':n['title']='Recordar una palabra sin definición'
 children=data['root']['children'];info=data['tasks']
 data['root']['children']=[children[0],children[2],children[1]]
 data['tasks']=[info[0],info[2],info[1]]
 data['root']['plan']='Comenzar con 1 para preparar una consulta. Elegir 2 ante una dificultad de vocabulario o 3 ante una necesidad de correo; se permite abrir una conversación independiente para cambiar de actividad. Repetir los apoyos según la duda y finalizar con una producción o una necesidad pendiente identificada, sin certificar dominio.'
 for n in flatten(data['root']):
  if n['id']=='2.6':n['plan']=n['plan'].replace('; para conservar una duda o terminar, continuar en 4.4','; si queda una duda, registrarla antes de terminar')
  if n['id']!='0':n['id']=refs(n['id'],True);n['plan']=refs(n['plan'],True) if n.get('plan') else n.get('plan')
  if n.get('plan') is None:n.pop('plan',None)
  timing=n['timing']
  if timing.get('included_in'):timing['included_in']=refs(timing['included_in'],True)
  timing['note']=refs(timing['note']).replace('No incluye las ramas 1 y 4.','No incluye la preparación de la consulta.')
 data['root']['timing']={'min_seconds':600,'max_seconds':2340,'note':'Ruta de vocabulario: 10–19 min; ruta de correo: 12–24 min; ambas rutas: 20–39 min, compartiendo la preparación. No sumar estas alternativas.'}
 data['format']=data['format'].replace('ramas 1–4','ramas 1–3')
 data['manual_docx_source']=str(ORIGINAL.relative_to(BASE))
 with ZipFile(ORIGINAL) as archive:
  files={i.filename:(i,archive.read(i.filename)) for i in archive.infolist()}
 document=minidom.parseString(files['word/document.xml'][1]);body=document.getElementsByTagNameNS(W,'body')[0]
 elements=list(body.childNodes)
 def index(prefix):return next(i for i,p in enumerate(elements) if p.nodeType==p.ELEMENT_NODE and text(p).startswith(prefix))
 # Move complete task sections, preserving every paragraph and any drawing.
 a,b,c,d=map(index,['Tarea 2.','Tarea 3.','Tarea 4.','3. Alcance y límites'])
 elements=elements[:a]+elements[b:c]+elements[a:b]+elements[d:]
 # Move the time estimates independently; the removed fourth block is already absent.
 a,b,c=map(index,['Estimaciones de la tarea 2.','Estimaciones de la tarea 3.','Entrevistas:'])
 elements=elements[:a]+elements[b:c]+elements[a:b]+elements[c:]
 # Reorder the root summary as well.
 a=next(i for i,p in enumerate(elements) if text(p)=='2. Aprender expresiones para correos en inglés.')
 b=next(i for i,p in enumerate(elements) if text(p)=='3. Aprender vocabulario en contexto.')
 elements[a],elements[b]=elements[b],elements[a]
 for p in list(body.childNodes):body.removeChild(p)
 for p in elements:body.appendChild(p)
 canonical={n['id']:n for n in flatten(data['root'])}
 root_time='0. '+data['root']['title']+'. Tiempo estimado: 10–39 min. '+data['root']['timing']['note']
 for p in body.getElementsByTagNameNS(W,'p'):
  old=text(p);new=old
  if old.startswith('Plan '):
   match=re.match(r'Plan (\d+(?:\.\d+)*):',old)
   if match:
    code=refs(match[1],True)
    if code in canonical and canonical[code].get('plan'):new=f'Plan {code}: '+canonical[code]['plan']
  elif old.startswith('0. ') and 'Tiempo estimado:' in old:new=root_time
  elif old.startswith(('Tarea 2.','Tarea 3.','Estimaciones de la tarea 2.','Estimaciones de la tarea 3.')):
   new=re.sub(r'(?<=tarea )([23])|(?<=Tarea )([23])',lambda m:MAP[m[0]],old)
  else:
   match=re.match(r'([123](?:\.\d+)*)\. (.*)',old)
   if match and match[1] in old_titles and (match[2].startswith(old_titles[match[1]]) or (match[1]=='3.5' and match[2].startswith('Recordar una palabra sin definición'))):
    new_code=refs(match[1],True)
    new=new_code+'. '+match[2]
    # Only hierarchical references in the remaining timing note, never quantities.
    prefix=new_code+'. '
    new=prefix+refs(new[len(prefix):])
    new=new.replace('No incluye las ramas 1 y 4.','No incluye la preparación de la consulta.')
  new=new.replace('ramas 1–4','ramas 1–3')
  if new=='Entrevistas:':new='5. Entrevistas y evidencias de uso'
  if new=='Benjamin Palomino Rivadeneyra':new='Participante: Benjamin Palomino Rivadeneyra'
  if old.startswith('3.5.') and 'Recordar una palabra sin' in old:new=new.replace('sin la definición','sin definición')
  set_text(p,new)
 payload=document.toxml(encoding='UTF-8')
 # Validate relationships and prove that the five manual images are unchanged.
 ET=__import__('xml.etree.ElementTree',fromlist=['ElementTree']);ET.fromstring(payload)
 with ZipFile(DEST,'w',ZIP_DEFLATED) as out:
  for name,(info,blob) in files.items():out.writestr(info,payload if name=='word/document.xml' else blob)
 with ZipFile(DEST) as check:
  assert check.testzip() is None
  for name,(_,blob) in files.items():
   if name!='word/document.xml':assert check.read(name)==blob,name
 texts=[text(p) for p in body.getElementsByTagNameNS(W,'p')]
 assert [t for t in texts if t.startswith('Tarea ')]==['Tarea 1. Preparar una consulta de aprendizaje','Tarea 2. Aprender vocabulario en contexto','Tarea 3. Aprender expresiones para correos en inglés']
 assert not any(t.startswith(('Tarea 4.','Plan 4','4. Conservar')) for t in texts)
 assert len(body.getElementsByTagNameNS(W,'drawing'))==5
 DATA.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
 report={'source_docx_sha256':hashlib.sha256(ORIGINAL.read_bytes()).hexdigest(),'manual_images_preserved':5,'other_zip_parts_unchanged':True,'tasks':[n['title'] for n in data['root']['children']],'nodes':len(canonical),'plans':sum(bool(n.get('children')) for n in canonical.values())}
 (BASE/'docs/hta_interfaz_mockeada_v1/reordenacion-manual.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
 print(json.dumps(report,ensure_ascii=False,indent=2))

if __name__=='__main__':main()
