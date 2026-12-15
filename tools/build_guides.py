"""Guía concisa: nueva evaluación de 71 condiciones y recortes sin Mirada."""
from pathlib import Path
from collections import Counter
import json,html,re
from zipfile import ZipFile
from xml.etree import ElementTree as ET
BASE=Path(__file__).resolve().parent.parent
MATRIX_SOURCE=BASE/'Matriz_reglas_condicion_Lingua_IA.docx'
AUTHORS=json.loads((BASE/'docs/hta_v8/contenido.json').read_text())['authors']
REVIEW=json.loads((BASE/'docs/evaluacion-principios-v5.json').read_text())
DATE=REVIEW['date']
INTRO='Evaluación técnica de la interfaz actual de correo y vocabulario. El módulo Mirada queda fuera de la valoración y de todas las capturas. La matriz original (44 Cumple y 27 No cumple) se conserva intacta.\n\nAplicado: evidencia de diseño inspeccionable. Parcial: cobertura incompleta. Pendiente: comprobación con usuarios o dispositivos. No aplica: situación ausente. No se afirma validación experimental.'
FORMAT_NOTE='Formato: Principio → Por qué → Captura → Relacionados. Evidencias recortadas; las relaciones orientan la lectura y no prueban cumplimiento.'
def matrix_rows():
 ns={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
 catalog=json.loads((BASE/'docs/principios-base.json').read_text())
 index={item['id']:item for item in catalog}
 with ZipFile(MATRIX_SOURCE) as z:
  root=ET.fromstring(z.read('word/document.xml'))
 rows=[]
 for row in root.findall('.//w:tbl/w:tr',ns):
  cells=[' '.join(t.text or '' for t in cell.findall('.//w:t',ns)) for cell in row.findall('./w:tc',ns)]
  if not cells:continue
  match=re.match(r'(C[1-8]\.\d+)\s*·\s*',cells[0])
  if not match:continue
  item=index[match[1]]
  rule=cells[0][match.end():]
  assert rule.startswith(item['title']+' '),('Nombre distinto en la matriz',item['id'])
  assert cells[1]==item['baseline'],('Clasificación distinta en la matriz',item['id'])
  rows.append({**item,'condition':rule[len(item['title']):].strip()})
 assert len(rows)==71 and len({r['id'] for r in rows})==71
 return rows

def relation_index(catalog):
 index={r['id']:[] for r in catalog}
 titles={r['id']:r['title'] for r in catalog}
 seen=set()
 for link in json.loads((BASE/'docs/relaciones-principios.json').read_text()):
  a,b=link['principios'];reason=link['motivo']
  assert a in index and b in index and a!=b,link
  pair=tuple(sorted((a,b)))
  assert pair not in seen and reason.strip(),link
  seen.add(pair)
  index[a].append({'id':b,'title':titles[b],'reason':reason})
  index[b].append({'id':a,'title':titles[a],'reason':reason})
 assert all(index.values()),'Hay principios sin relaciones.'
 return index


def picture_path(row):
 return row.get('capture_path')

def capture_note(row):
 if not row['picture']:return 'Sin captura: situación no aplicable.'
 if row['status']=='Pendiente':return 'Contexto; no demuestra la comprobación pendiente.'
 if row['id']=='C5.2':return 'Error del tutor simulado para inspeccionar su presentación.'
 return ''

def get_rows():
 catalog=matrix_rows();relations=relation_index(catalog)
 manifest=json.loads((BASE/'docs/screenshots/principios-v5/manifest.json').read_text())
 assert set(REVIEW['rows'])=={r['id'] for r in catalog}
 rows=[]
 for item in catalog:
  assessment=REVIEW['rows'][item['id']]
  crop=assessment['crop']
  row={**item,**assessment,'picture':crop,'capture_path':manifest[crop]['path'] if crop else None,'related':relations[item['id']][:2]}
  if crop:assert (BASE/row['capture_path']).is_file()
  rows.append(row)
 return rows

def related_text(row):
 return ', '.join(r['id'] for r in row['related'])

def main():
 rows=get_rows();counts=Counter(r['status'] for r in rows)
 md=['# Guía de principios IHC · evaluación de la interfaz','',f'Revisión: {DATE}. Alumnos: {AUTHORS}.','',INTRO,'',FORMAT_NOTE,'','## Resultado','', '| Estado actual | Cantidad |','|---|---:|']+[f'| {k} | {v} |' for k,v in counts.items()]
 md+=['','## Los 71 principios','']
 blocks=[]
 for row in rows:
  code=row['id'];pic=picture_path(row)
  md += [f"#### {code} · {row['title']}",'',f"**Principio:** {row['condition']}",'',f"**Por qué — {row['status']}:** {row['reason']}",'',f"Matriz original: {row['baseline']}.",'']
  if pic:md += [f"![{code}: evidencia recortada]({pic})",'']
  md += [capture_note(row),'',f"**Relacionados:** {related_text(row)}.",'']
  picture=f'<img loading="lazy" src="{pic}" alt="{code}: evidencia recortada">' if pic else ''
  related=', '.join(f'<a href="#{r["id"]}">{r["id"]}</a>' for r in row['related'])
  blocks.append(f'<article id="{code}"><h2>{code} · {html.escape(row["title"])}</h2><p><b>Principio:</b> {html.escape(row["condition"])}</p><p><b>Por qué — {row["status"]}:</b> {html.escape(row["reason"])}</p><p>Matriz original: {row["baseline"]}.</p><figure>{picture}<figcaption>{capture_note(row)}</figcaption></figure><p><b>Relacionados:</b> {related}.</p></article>')
 (BASE/'GUIA_PRINCIPIOS_IHC.md').write_text('\n'.join(md).rstrip()+'\n')
 style='body{font:11pt/1.2 "Times New Roman",serif;max-width:18cm;margin:24px auto;color:#111;padding:0 16px}h1,h2{font-size:11pt}article{padding:8px 0;border-top:1px solid #bbb;break-inside:avoid}p{margin:5px 0}figure{margin:7px 0}img{display:block;max-width:min(100%,11cm);max-height:3.5cm;width:auto;height:auto;object-fit:contain;object-position:left}code{font:inherit;overflow-wrap:anywhere}table{border-collapse:collapse}td,th{padding:3px 12px;border:1px solid #ccc}a{color:#14544b}@media print{button{display:none}body{margin:0;max-width:none}article{break-inside:avoid}}'
 doc='<!doctype html><html lang="es"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Guía de principios IHC</title><style>'+style+'</style><h1>Lingua IA · Guía de principios IHC</h1><p>Alumnos: '+html.escape(AUTHORS)+'</p><p>Revisión: '+DATE+'</p>'
 doc+=''.join('<p>'+html.escape(p)+'</p>' for p in INTRO.split('\n\n'))
 doc+='<p>'+html.escape(FORMAT_NOTE)+'</p><p><a href="GUIA_PRINCIPIOS_IHC.docx">Word editable</a> · <a href="GUIA_PRINCIPIOS_IHC.pdf">PDF</a></p><table><tr><th>Estado</th><th>Cantidad</th></tr>'+''.join(f'<tr><td>{k}</td><td>{v}</td></tr>' for k,v in counts.items())+'</table>'+''.join(blocks)+'</html>'
 for name in ('GUIA_PRINCIPIOS_IHC.html','guia.html'):(BASE/name).write_text(doc)
 print('Reevaluación:',dict(counts))

if __name__=='__main__':main()
