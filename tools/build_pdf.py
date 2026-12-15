"""PDF conciso de la reevaluación; 11 pt, Times New Roman si está instalada."""
from pathlib import Path
import json,subprocess,tempfile,struct
from collections import Counter
from build_guides import BASE,get_rows,INTRO,AUTHORS,capture_note,picture_path,FORMAT_NOTE,DATE,related_text


def tex(text):
 replacements={'\\':r'\textbackslash{}','&':r'\&','%':r'\%','$':r'\$','#':r'\#','_':r'\_\allowbreak{}','/':r'/\allowbreak{}','{':r'\{','}':r'\}','~':r'\textasciitilde{}','^':r'\textasciicircum{}','→':' → ','`':"'"}
 return ''.join(replacements.get(c,c) for c in str(text))


def main():
 rows=get_rows();counts=Counter(r['status'] for r in rows)
 matched=subprocess.check_output(['fc-match','-f','%{family}','Times New Roman'],text=True)
 font='Times New Roman' if 'Times New Roman' in matched else 'Liberation Serif'
 content=[r'\documentclass[11pt,a4paper]{article}',r'\usepackage{fontspec}',r'\setmainfont{'+font+'}',r'\usepackage[margin=1.8cm]{geometry}',r'\usepackage{hyperref,graphicx,fancyhdr}',r'\pagestyle{fancy}\fancyhf{}\fancyhead[L]{Lingua IA · Guía de principios IHC}\fancyfoot[C]{\thepage}\setlength{\headheight}{15pt}',r'\setlength{\parindent}{0pt}\setlength{\parskip}{4pt}\setlength{\emergencystretch}{3em}',r'\begin{document}',r'\hypersetup{pdfauthor={'+tex(AUTHORS)+'},pdftitle={Guía de principios IHC}}',r'\textbf{Lingua IA · Guía de principios IHC}\par',tex('Alumnos: '+AUTHORS)+r'\par',tex('Revisión: '+DATE)+r'\par']
 content.extend(tex(p)+r'\par' for p in INTRO.split('\n\n'))
 content += [tex(FORMAT_NOTE)+r'\par',tex(' · '.join(f'{k}: {v}' for k,v in counts.items()))+r'\par']
 if font!='Times New Roman':
  content.append(tex('Tipografía del PDF: Liberation Serif 11 pt, sustituto compatible por ausencia de Times New Roman en este entorno. El Word está configurado en Times New Roman 11 pt.')+r'\par')
 for r in rows:
  content += [r'\par\vspace{8pt}\noindent\begin{minipage}{\linewidth}',r'\hypertarget{'+r['id']+'}{}',r'\textbf{'+tex(r['id']+' · '+r['title'])+r'}\par',r'\textbf{Principio:} '+tex(r['condition'])+r'\par',r'\textbf{Por qué — '+tex(r['status'])+':} '+tex(r['reason'])+r'\par',tex('Matriz original: '+r['baseline']+'.')+r'\par']
  path=picture_path(r)
  if path:
   w,h=struct.unpack('>II',(BASE/path).read_bytes()[16:24])
   scale=min(11/w,3.5/h,2.54/96)
   content.append(r'\includegraphics[width='+f'{w*scale:.3f}cm'+']{'+(BASE/path).as_posix()+r'}\par')
  if not path or r['status']=='Pendiente' or r['id']=='C5.2':content.append(tex(capture_note(r))+r'\par')
  content += [r'\textbf{Relacionados:} '+tex(related_text(r))+r'.\par',r'\end{minipage}\par']
 content.append(r'\end{document}')
 with tempfile.TemporaryDirectory(prefix='lingua-principios-') as tmp:
  source=Path(tmp)/'guia.tex';source.write_text('\n'.join(content))
  for _ in range(2):
   result=subprocess.run(['xelatex','-interaction=nonstopmode','-halt-on-error','-output-directory',tmp,str(source)],capture_output=True,text=True,errors='replace')
   if result.returncode:raise RuntimeError(result.stdout[-3000:])
  assert 'Overfull \\hbox' not in result.stdout,'Contenido fuera del ancho'
  assert 'Overfull \\vbox' not in result.stdout,'Contenido fuera del alto'
  (BASE/'GUIA_PRINCIPIOS_IHC.pdf').write_bytes((Path(tmp)/'guia.pdf').read_bytes())
  (BASE/'docs/evaluacion-principios-compilacion.log').write_text(result.stdout)
 (BASE/'docs/evaluacion-principios-formato.json').write_text(json.dumps({'date':DATE,'word_font':'Times New Roman','pdf_font':font,'font_size_pt':11,'excludes':'Mirada','principles':len(rows),'status_counts':dict(counts)},ensure_ascii=False,indent=2)+'\n')
 print('PDF actualizado:',font,'11 pt;',dict(counts))

if __name__=='__main__':main()
