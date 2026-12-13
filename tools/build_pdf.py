"""PDF de la misma revisión de 71 principios. Requiere pdflatex local."""
from pathlib import Path
import subprocess,tempfile
from collections import Counter
from build_guides import BASE,get_rows,INTRO,AUTHORS,capture_note,picture_path,FORMAT_NOTE

def tex(text):
 replacements={'\\':r'\textbackslash{}','&':r'\&','%':r'\%','$':r'\$','#':r'\#','_':r'\_\allowbreak{}','/':r'/\allowbreak{}','{':r'\{','}':r'\}','~':r'\textasciitilde{}','^':r'\textasciicircum{}','→':' -- ','–':'--','—':'---','“':'``','”':"''",'…':'...'}
 return ''.join(replacements.get(c,c) for c in str(text))

if __name__=='__main__':
 rows=get_rows();counts=Counter(r['status'] for r in rows)
 content=[r'\documentclass[10pt,a4paper]{article}',r'\usepackage[utf8]{inputenc}',r'\usepackage[T1]{fontenc}',r'\usepackage[margin=2cm]{geometry}',r'\usepackage{xcolor}',r'\usepackage{hyperref}',r'\usepackage{graphicx}',r'\usepackage{fancyhdr}',r'\definecolor{teal}{HTML}{0B665D}',r'\hypersetup{colorlinks=true,linkcolor=teal,urlcolor=teal}',r'\pagestyle{fancy}\fancyhf{}\fancyhead[L]{\small Lingua IA · Guía de principios IHC}\fancyfoot[C]{\thepage}\setlength{\headheight}{14pt}',r'\setlength{\parindent}{0pt}',r'\setlength{\parskip}{6pt}',r'\setlength{\emergencystretch}{3em}',r'\newcommand{\field}[1]{\par\vspace{5pt}{\color{teal}\textbf{#1}}\par\nopagebreak}',r'\begin{document}',r'\hypersetup{pdfauthor={'+tex(AUTHORS)+'},pdftitle={Guía de principios IHC}}',r'\section*{Lingua IA -- Guía de principios IHC}',tex('Alumnos: '+AUTHORS)+r'\par',tex('Revisión técnica: 12/12/2026. Correo y vocabulario. Prototipo local.')+r'\par',tex(INTRO),r'\par',tex(FORMAT_NOTE),r'\subsection*{Estados actuales}']
 content.extend(tex(f'{k}: {v}.')+r'\par' for k,v in counts.items())
 content.append(tex('La matriz conserva su clasificación original de 44 Cumple y 27 No cumple. La valoración actual se contrasta con la condición completa y no hereda ese cumplimiento. No se declara aprobación docente ni validación experimental. Los recorridos exactos están en guia.md.'))
 for r in rows:
  content += [r'\clearpage',r'\hypertarget{'+r['id']+'}{}',r'\subsection*{'+tex(r['id']+' -- '+r['title'])+'}',r'\field{1. Principio}',tex(r['condition'])+r'\par',r'{\small '+tex('Matriz original: '+r['baseline']+'. Estado actual: '+r['status']+'.')+r'}\par',r'\field{2. Por qué}',tex(r['reason'])+r'\par',r'{\footnotesize '+tex('Localización real: '+r['selector'])+r'}\par',r'\field{3. Captura}']
  path=picture_path(r)
  if path:content += [r'\begin{center}\includegraphics[width=.98\linewidth,height=.35\textheight,keepaspectratio]{'+(BASE/path).as_posix()+r'}\end{center}']
  content += [r'{\footnotesize '+tex(capture_note(r))+r'}\par',r'\field{4. Principios relacionados}',r'{\small']
  for rel in r['related']:
   content.append(r'\hyperlink{'+rel['id']+r'}{\textbf{'+tex(rel['id']+' -- '+rel['title'])+'}}: '+tex(rel['reason'])+r'\par')
  content.append('}')
 content += [r'\end{document}']
 with tempfile.TemporaryDirectory(prefix='lingua-pdf-') as tmp:
  source=Path(tmp)/'guia.tex';source.write_text('\n'.join(content))
  for _ in range(2):
   result=subprocess.run(['pdflatex','-interaction=nonstopmode','-halt-on-error','-output-directory',tmp,str(source)],capture_output=True,text=True,errors='replace')
   if result.returncode:raise RuntimeError(result.stdout[-2500:])
  assert 'Overfull \\hbox' not in result.stdout,'Hay texto que rebasa el ancho del PDF.'
  assert 'Overfull \\vbox' not in result.stdout,'Hay contenido que rebasa el alto del PDF.'
  (BASE/'GUIA_PRINCIPIOS_IHC.pdf').write_bytes((Path(tmp)/'guia.pdf').read_bytes())
 print('PDF actual actualizado con los 71 principios.')
