"""Generate a new PDF and editable Word in the format of the original v7 HTA.

Source: docs/hta_interfaz_mockeada_v1/contenido.json. Originals stay untouched.
"""
from pathlib import Path
import hashlib
import json
import re
import subprocess
import tempfile
from xml.etree import ElementTree as ET
from zipfile import ZipFile

import build_hta_v8 as layout

BASE = Path(__file__).resolve().parents[1]
SOURCE = BASE / 'docs/hta_interfaz_mockeada_v1'
STEM = 'HTA_INTERFAZ_MOCKEADA_LINGUA_IA_V1'
TIMING_SECTION = '4. Estimaciones de tiempo por tarea y subtarea'


def flatten(node):
    yield node
    for child in node.get('children', []):
        yield from flatten(child)


def validate(data):
    nodes = list(flatten(data['root']))
    assert len(nodes) == len({n['id'] for n in nodes}), 'Repeated task identifier'
    ids = {n['id'] for n in nodes}
    assert data['root']['id'] == '0'
    assert [n['id'] for n in data['root']['children']] == ['1', '2', '3']
    assert len(data['users']) == 9
    assert len(data['tasks']) == len(data['root']['children'])
    verbs = {'Realizar','Preparar','Establecer','Localizar','Seleccionar','Reconocer','Expresar','Escribir','Elegir','Precisar','Valorar','Leer','Añadir','Editar','Descartar','Deshacer','Confirmar','Enviar','Corregir','Aprender','Delimitar','Identificar','Comprender','Contrastar','Relacionar','Comparar','Distinguir','Interpretar','Explicar','Producir','Redactar','Compartir','Reformular','Resolver','Solicitar','Consultar','Justificar','Decidir','Aplicar','Conservar','Recuperar','Activar','Transferir','Abrir','Inferir','Examinar','Proponer','Registrar','Guardar','Retirar','Recordar','Revelar','Usar','Anotar','Retomar','Explorar','Volver','Restaurar','Cerrar','Iniciar','Descargar','Observar','Acordar','Permitir','Calibrar','Mantener','Seguir','Comprobar','Repetir','Detener','Configurar','Ocultar','Mostrar','Alternar','Indicar','Restablecer','Exportar','Apagar','Limpiar','Revisar'}
    for node in nodes:
        timing = node['timing']
        if 'included_in' in timing:
            assert timing['included_in'] in ids
            assert node['id'].startswith(timing['included_in'] + '.')
        else:
            assert 0 < timing['min_seconds'] <= timing['max_seconds']
        assert timing['note']
        assert node['title'].split()[0] in verbs, node['title']
        children = node.get('children', [])
        if children:
            assert node.get('plan'), f'Missing plan: {node["id"]}'
            references = set(re.findall(r'(?<!\w)[1-5](?:\.\d+)+(?!\w)', node['plan']))
            assert references <= ids, (node['id'], references - ids)
            for child in children:
                assert re.search(r'(?<![\d.])' + re.escape(child['id']) + r'(?!\d|\.\d)', node['plan']), (node['id'], child['id'])
                assert node['id'] == '0' or child['id'].startswith(node['id'] + '.')
    actual = hashlib.sha256((BASE / data['original']).read_bytes()).hexdigest()
    assert actual == data['original_sha256'], 'The original v7 changed'
    return nodes


def blocks(data):
    def timed_title(node):
        timing = node['timing']
        if 'included_in' in timing:
            duration = 'Tiempo incluido en ' + timing['included_in']
        else:
            low, high = timing['min_seconds'], timing['max_seconds']
            duration = (f'{low // 60}–{high // 60} min' if low % 60 == high % 60 == 0
                        else f'{low}–{high} s')
            duration = 'Tiempo estimado: ' + duration
        return node['title'] + '. ' + duration + '. ' + timing['note']

    result = [
        ('label', ('Alumnos:', data['authors'])),
        ('h1', '1. Análisis de potenciales grupos de usuarios (Usuarios objetivo)'),
        ('p', 'Estudiante universitario de 18 a 25 años con nivel B1–B2 de inglés.'),
        ('h2', 'Características generales del usuario objetivo'),
    ]
    result += [('p', f'{chr(97+i)}) {label}: {text}') for i, (label, text) in enumerate(data['users'])]
    result += [
        ('page', None),
        ('h1', '2. Enfoque del análisis de la interfaz mockeada'),
        ('p', data['scope']), ('p', data['format']),
        ('label', ('Rol principal:', 'Estudiante que busca comprender y reutilizar recursos del inglés.')),
        ('h2', 'Objetivo raíz de la sesión'),
        ('node', (0, '0', data['root']['title'])),
    ]
    for child in data['root']['children']:
        result.append(('node', (1, child['id'], child['title'])))
    result += [('h2', 'Plan general de la sesión'), ('label', ('Plan 0:', data['root']['plan']))]
    for node, info in zip(data['root']['children'], data['tasks']):
        result += [('page', None), ('h1', f'Tarea {node["id"]}. {node["title"]}'),
                   ('label', (info.get('objective_label', 'Objetivo de aprendizaje:'), info['objective']))]
        if info.get('role'):
            result.append(('label', ('Rol:', info['role'])))
        result.append(('h2', 'Precondiciones'))
        result += [('bullet', p) for p in info['preconditions']]
        result += [('label', (label, info[key])) for label, key in [('Frecuencia:', 'frequency'), ('Restricciones:', 'restrictions'), ('Excepciones:', 'exceptions')]]
        result.append(('h2', 'Análisis jerárquico de tareas'))

        def walk(n, depth):
            result.append(('node', (depth, n['id'], n['title'])))
            for c in n.get('children', []):
                walk(c, depth + 1)
        walk(node, 0)
        result.append(('h2', 'Planes de aprendizaje' if node['id'] in ('2', '3') else 'Planes de ejecución'))
        for n in flatten(node):
            if n.get('plan'):
                result.append(('label', (f'Plan {n["id"]}:', n['plan'])))
        result += [('h2', 'Evidencias de aprendizaje' if node['id'] in ('2', '3') else 'Evidencias de actividad'), ('p', info['evidence'])]
    result += [
        ('page', None), ('h1', '3. Alcance y límites del documento'),
        ('p', 'Las tareas y los planes describen recorridos posibles del prototipo inspeccionado. No constituyen observación de hábitos, aprobación docente, una evaluación de usabilidad ni una demostración de aprendizaje. La frecuencia es una condición de uso propuesta, no una medición.'),
        ('p', 'Las cuatro etapas visibles de cada actividad agrupan apoyos. No sustituyen los planes del HTA ni obligan a completar una secuencia. El mapa de ideas representa la exploración del chat.'),
        ('p', 'Los ejemplos concretos son material de demostración, no una lista exhaustiva de expresiones que el usuario conoce. Si una consulta excede las respuestas preparadas, se conserva el aporte o la hipótesis pendiente de contraste; no se atribuye al modo mockeado una revisión general con IA.'),
        ('h2', 'Fuentes revisadas'),
        ('p', 'Referencia de formato: ' + data['original'] + '. El archivo original se conserva sin modificación.'),
    ]
    result += [('bullet', path) for path in data['sources']]
    result.append(('p', 'Los nombres de controles citados corresponden a la interfaz activa. Las rutas de las fuentes permiten verificar el alcance; los documentos previos pueden describir estados históricos. Ante una diferencia, este análisis toma como base el código activo del modo mockeado.'))
    result += [
        ('page', None), ('h1', TIMING_SECTION),
        ('p', 'Las estimaciones se presentan después del HTA completo. Se mantienen los mismos identificadores para localizar cada tarea, sin modificar su jerarquía ni sus planes.'),
        ('h2', 'Criterio de estimación del tiempo'),
        *[('p', paragraph) for paragraph in data['timing_method']],
        ('h2', 'Duración orientativa de la sesión'),
        ('node', (0, '0', timed_title(data['root']))),
    ]
    def timed_walk(node, depth=0):
        result.append(('node', (depth, node['id'], timed_title(node))))
        for child in node.get('children', []):
            timed_walk(child, depth + 1)
    for node in data['root']['children']:
        result += [('page', None), ('h2', f'Estimaciones de la tarea {node["id"]}. {node["title"]}')]
        timed_walk(node)
    return result


def pdf(data, content):
    text = layout.tex
    output = [r'''\documentclass[10pt,a4paper]{article}
\usepackage[utf8]{inputenc}
\usepackage[T1]{fontenc}
\usepackage[left=1.8cm,right=1.8cm,top=2.06cm,bottom=1.8cm,headsep=24.3pt]{geometry}
\usepackage{xcolor,titlesec,hyperref,fancyhdr,graphicx}
\definecolor{heading}{HTML}{0D4268}
\pagestyle{fancy}\fancyhf{}
\fancyhead[L]{\small Lingua IA \textperiodcentered{} Análisis de tareas}
\fancyhead[R]{\small HTA \textperiodcentered{} Interfaz mockeada}
\fancyfoot[C]{\thepage}
\setlength{\headheight}{12pt}
\setlength{\parindent}{0pt}
\setlength{\parskip}{2pt}
\setlength{\emergencystretch}{3em}
\titleformat{\section}{\Large\bfseries\color{heading}}{}{0pt}{}
\titleformat{\subsection}{\large\bfseries\color{heading}}{}{0pt}{}
\titlespacing*{\subsection}{0pt}{10.66pt}{5.13pt}
\newcommand{\HTAline}[2]{\par\noindent\hspace*{#1cm}\begin{minipage}{\dimexpr\linewidth-#1cm\relax}#2\end{minipage}\par}
\begin{document}''']
    output.append(r'\hypersetup{pdftitle={' + text(data['title']) + '},pdfauthor={' + text(data['authors']) + '}}')
    for kind, value in content:
        if kind in ('h1', 'h2'):
            output.append(('\\section*{' if kind == 'h1' else '\\subsection*{') + text(value) + '}')
        elif kind == 'p':
            output.append(text(value) + r'\par')
        elif kind == 'page':
            output.append(r'\clearpage')
        elif kind == 'bullet':
            output.append(r'{\setlength{\parskip}{2pt}\textbullet\ ' + text(value) + r'\par}')
        elif kind == 'label':
            label, body = value
            output.append(r'\textbf{' + text(label) + '} ' + text(body) + r'\par')
        elif kind == 'node':
            depth, code, title = value
            label = text(code) + '. '
            sentence = text(title) + ('.' if depth and not title.endswith('.') else '')
            body = (r'\textbf{' + label + sentence + '}' if depth < 2 else r'\textbf{' + label + '}' + sentence if depth == 2 else label + sentence)
            output.append(r'\HTAline{' + str(max(0, depth-1) * .4) + '}{' + body + '}')
        elif kind == 'image':
            output.append(r'\begin{center}\includegraphics[width=\linewidth,height=.48\textheight,keepaspectratio]{' + value.as_posix() + r'}\end{center}')
    output.append(r'\end{document}')
    source = SOURCE / (STEM + '.tex')
    source.write_text('\n'.join(output))
    with tempfile.TemporaryDirectory(prefix='lingua-hta-mock-') as directory:
        for _ in range(2):
            result = subprocess.run(['pdflatex', '-interaction=nonstopmode', '-halt-on-error', '-output-directory', directory, str(source)], capture_output=True, text=True, errors='replace')
            if result.returncode:
                raise RuntimeError(result.stdout[-4000:])
        assert 'Overfull \\hbox' not in result.stdout, 'PDF text exceeds the page width'
        assert 'Overfull \\vbox' not in result.stdout, 'PDF text exceeds the page height'
        (BASE / (STEM + '.pdf')).write_bytes((Path(directory) / (STEM + '.pdf')).read_bytes())
        (SOURCE / 'compilacion.log').write_text(result.stdout)


def manual_interview_blocks():
    """Keep the user's interview text and original pictures in the PDF as well."""
    with ZipFile(BASE / (STEM + '.docx')) as archive:
        xml = ET.fromstring(archive.read('word/document.xml'))
        rels = ET.fromstring(archive.read('word/_rels/document.xml.rels'))
        targets = {r.attrib['Id']: r.attrib['Target'] for r in rels}
        active = False
        result = []
        ns = {'w': layout.W, 'a': 'http://schemas.openxmlformats.org/drawingml/2006/main'}
        folder = SOURCE / 'entrevistas'
        folder.mkdir(exist_ok=True)
        for paragraph in xml.findall('./w:body/w:p', ns):
            sentence = ''.join(t.text or '' for t in paragraph.findall('.//w:t', ns))
            if sentence == '5. Entrevistas y evidencias de uso':
                active = True
                result += [('page', None), ('h1', sentence)]
                continue
            if not active:
                continue
            if sentence:
                result.append(('p', sentence))
            for blip in paragraph.findall('.//a:blip', ns):
                target = targets[blip.attrib['{http://schemas.openxmlformats.org/officeDocument/2006/relationships}embed']]
                member = target.lstrip('/') if target.startswith('/') else 'word/' + target
                path = folder / Path(target).name
                path.write_bytes(archive.read(member))
                result.append(('image', path))
        assert sum(k == 'image' for k, _ in result) == 5
        return result


def main():
    data = json.loads((SOURCE / 'contenido.json').read_text())
    nodes = validate(data)
    content = blocks(data)
    timing_start = content.index(('h1', TIMING_SECTION))
    clean_nodes = [value for kind, value in content[:timing_start] if kind == 'node']
    assert all(title == next(n['title'] for n in nodes if n['id'] == code)
               for _, code, title in clean_nodes), 'HTA must keep clean task titles'
    timed_nodes = [value for kind, value in content[timing_start:] if kind == 'node']
    assert [code for _, code, _ in timed_nodes] == [n['id'] for n in nodes]
    pdf_content = content + manual_interview_blocks() if data.get('manual_docx_source') else content
    pdf(data, pdf_content)
    # Reuse the original Word layout without rewriting its source or outputs.
    layout.BASE = BASE
    layout.STEM = STEM
    if not data.get('manual_docx_source'):
        layout.docx(data, content)
    pdf_text = subprocess.run(['pdftotext', '-layout', str(BASE / (STEM + '.pdf')), '-'], capture_output=True, text=True, check=True).stdout
    with ZipFile(BASE / (STEM + '.docx')) as archive:
        assert archive.testzip() is None
        xml = ET.fromstring(archive.read('word/document.xml'))
        word_text = ' '.join(e.text or '' for e in xml.iter('{' + layout.W + '}t'))
        assert not xml.findall('.//{' + layout.W + '}tbl'), 'The reference format has no tables'
    clean_word, timing_word = word_text.split(TIMING_SECTION, 1)
    clean_pdf, timing_pdf = re.sub(r'\s+', ' ', pdf_text).split(TIMING_SECTION, 1)
    for clean in (clean_word, clean_pdf):
        assert 'Tiempo estimado:' not in clean and 'Tiempo incluido en' not in clean
        assert 'Criterio de estimación del tiempo' not in clean
    for node in nodes:
        assert re.search(r'(?m)^\s*' + re.escape(node['id']) + r'\. ', pdf_text), node['id']
        assert node['title'] in clean_word, node['title']
        assert node['title'] in timing_word, node['title']
        timing = node['timing']
        marker = ('Tiempo incluido en ' + timing['included_in'] if 'included_in' in timing
                  else 'Tiempo estimado:')
        assert marker in timing_word and marker in timing_pdf, node['id']
        if node.get('plan'):
            assert 'Plan ' + node['id'] + ':' in clean_pdf, node['id']
            assert 'Plan ' + node['id'] + ':' in clean_word, node['id']
    assert data['authors'] in re.sub(r'\s+', ' ', pdf_text)
    assert data['authors'] in word_text
    validate(data)
    report = {'document': STEM, 'nodes': len(nodes), 'plans': sum(bool(n.get('children')) for n in nodes), 'tasks': len(data['tasks']), 'original_unchanged': True, 'original_sha256': data['original_sha256'], 'pdf_pages': pdf_text.count('\f'), 'pdf_nodes_and_plans_verified': True, 'docx_nodes_and_plans_verified': True, 'pdf_layout_no_overflow': True, 'docx_native_render_verified': False}
    report.update(hta_without_inline_estimates=True, separate_timing_nodes=len(timed_nodes))
    (SOURCE / 'verificacion.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
