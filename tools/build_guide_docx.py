"""Word editable de la guía vigente, con capturas incrustadas y relaciones.

Genera OOXML estándar con la biblioteca de Python; no necesita python-docx.
El texto permanece editable y las imágenes viajan dentro del documento.
"""
from collections import Counter
from html import escape
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
from xml.etree import ElementTree as ET
import struct

from build_guides import BASE, AUTHORS, INTRO, FORMAT_NOTE, get_rows, picture_path, capture_note

W = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'
R = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships'
NS = f'xmlns:w="{W}" xmlns:r="{R}"'
XML = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'


def run(text, bold=False):
    return '<w:r>'+('<w:rPr><w:b/></w:rPr>' if bold else '')+'<w:t xml:space="preserve">'+escape(text)+'</w:t></w:r>'


def paragraph(text='', style='Normal', runs=None, bookmark=None, number=0):
    anchor = (f'<w:bookmarkStart w:id="{number}" w:name="{bookmark}"/>' if bookmark else '')
    end = f'<w:bookmarkEnd w:id="{number}"/>' if bookmark else ''
    return f'<w:p><w:pPr><w:pStyle w:val="{style}"/></w:pPr>'+anchor+(run(text) if runs is None else runs)+end+'</w:p>'


def bookmark_name(code):
    return 'principio_'+code.replace('.', '_')


def image_xml(path, rel, number):
    width, height = struct.unpack('>II', path.read_bytes()[16:24])
    scale = min(6.6 / width, 3.35 / height)
    cx, cy = round(width*scale*914400), round(height*scale*914400)
    return f'''<w:p><w:pPr><w:jc w:val="center"/><w:keepNext/></w:pPr><w:r><w:drawing>
    <wp:inline xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing" distT="0" distB="0" distL="0" distR="0">
    <wp:extent cx="{cx}" cy="{cy}"/><wp:docPr id="{number}" name="Captura {number}" descr="{escape(path.stem)}"/>
    <wp:cNvGraphicFramePr><a:graphicFrameLocks xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" noChangeAspect="1"/></wp:cNvGraphicFramePr>
    <a:graphic xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"><a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture">
    <pic:pic xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture"><pic:nvPicPr><pic:cNvPr id="{number}" name="{escape(path.name)}"/><pic:cNvPicPr/></pic:nvPicPr>
    <pic:blipFill><a:blip r:embed="{rel}"/><a:stretch><a:fillRect/></a:stretch></pic:blipFill>
    <pic:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="{cx}" cy="{cy}"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom></pic:spPr>
    </pic:pic></a:graphicData></a:graphic></wp:inline></w:drawing></w:r></w:p>'''


def styles_xml():
    styles = [('Normal',21,'202C2C',False),('Title',36,'0B665D',True),
              ('Heading1',29,'0B665D',True),('Heading2',22,'0B665D',True),
              ('Caption',18,'596968',False),('Related',19,'202C2C',False)]
    parts = [f'<w:styles xmlns:w="{W}"><w:docDefaults><w:rPrDefault><w:rPr><w:rFonts w:ascii="Calibri" w:hAnsi="Calibri"/><w:sz w:val="21"/><w:lang w:val="es-PE"/></w:rPr></w:rPrDefault><w:pPrDefault><w:pPr><w:spacing w:after="100" w:line="255" w:lineRule="auto"/><w:widowControl/></w:pPr></w:pPrDefault></w:docDefaults>']
    for name,size,color,bold in styles:
        props = '<w:keepNext/>' if name in ('Title','Heading1','Heading2') else ''
        if name=='Heading1':props+='<w:pageBreakBefore/><w:outlineLvl w:val="0"/>'
        if name=='Heading2':props+='<w:outlineLvl w:val="1"/><w:spacing w:before="120" w:after="60"/>'
        if name=='Related':props+='<w:spacing w:after="80" w:line="240" w:lineRule="auto"/>'
        parts.append(f'<w:style w:type="paragraph" w:styleId="{name}"'+(' w:default="1"' if name=='Normal' else '')+f'><w:name w:val="{name}"/>'+('' if name=='Normal' else '<w:basedOn w:val="Normal"/>')+f'<w:pPr>{props}</w:pPr><w:rPr><w:sz w:val="{size}"/><w:color w:val="{color}"/>'+('<w:b/>' if bold else '')+'</w:rPr></w:style>')
    return ''.join(parts)+'</w:styles>'


def main():
    rows=get_rows()
    counts=Counter(r['status'] for r in rows)
    body=[paragraph('Lingua IA · Guía de principios IHC','Title'),
          paragraph(runs=run('Alumnos: ',True)+run(AUTHORS)),
          paragraph('Revisión técnica: 12/12/2026 · Correo y vocabulario · Prototipo local','Caption')]
    body.extend(paragraph(p) for p in INTRO.split('\n\n'))
    body+=[paragraph(FORMAT_NOTE),paragraph('Resultado de la revisión','Heading2'),
           paragraph(' · '.join(f'{k}: {v}' for k,v in counts.items())),
           paragraph('Documento editable: puedes cambiar los textos y reemplazar las capturas en Word o LibreOffice. Las imágenes están incorporadas al archivo.','Caption')]
    media={}
    for i,row in enumerate(rows,1):
        body += [paragraph(row['id']+' · '+row['title'],'Heading1',bookmark=bookmark_name(row['id']),number=i),
                 paragraph('1. Principio','Heading2'),paragraph(row['condition']),
                 paragraph('Matriz original: '+row['baseline']+'. Estado actual: '+row['status']+'.','Caption'),
                 paragraph('2. Por qué','Heading2'),paragraph(row['reason']),
                 paragraph('Localización real: '+row['selector'],'Caption'),paragraph('3. Captura','Heading2')]
        picture=picture_path(row)
        if picture:
            path=BASE/picture
            if picture not in media:media[picture]=(f'image{len(media)+1}',path)
            body.append(image_xml(path,media[picture][0],i))
        body += [paragraph(capture_note(row),'Caption'),paragraph('4. Principios relacionados','Heading2')]
        for rel in row['related']:
            link=f'<w:hyperlink w:anchor="{bookmark_name(rel["id"])}" w:history="1">'+run(rel['id']+' · '+rel['title'],True)+'</w:hyperlink>'
            body.append(paragraph(style='Related',runs=link+run(': '+rel['reason'])))
    sect='<w:sectPr><w:headerReference w:type="default" r:id="header"/><w:footerReference w:type="default" r:id="footer"/><w:pgSz w:w="11906" w:h="16838"/><w:pgMar w:top="1134" w:right="1134" w:bottom="1134" w:left="1134" w:header="480" w:footer="480"/></w:sectPr>'
    parts={'word/document.xml':XML+f'<w:document {NS}><w:body>'+''.join(body)+sect+'</w:body></w:document>',
           'word/styles.xml':XML+styles_xml(),
           'word/header1.xml':XML+f'<w:hdr {NS}>'+paragraph('Lingua IA · Guía de principios IHC','Caption')+'</w:hdr>',
           'word/footer1.xml':XML+f'<w:ftr {NS}><w:p><w:pPr><w:jc w:val="center"/></w:pPr><w:fldSimple w:instr="PAGE">'+run('1')+'</w:fldSimple></w:p></w:ftr>'}
    rels=[('styles','styles','styles.xml'),('header','header','header1.xml'),('footer','footer','footer1.xml')]
    rels += [(rel,'image','media/'+path.name) for rel,path in media.values()]
    parts['word/_rels/document.xml.rels']=XML+'<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'+''.join(f'<Relationship Id="{name}" Type="{R}/{kind}" Target="{target}"/>' for name,kind,target in rels)+'</Relationships>'
    parts['_rels/.rels']=XML+f'<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="document" Type="{R}/officeDocument" Target="word/document.xml"/></Relationships>'
    types=[('document','document.main'),('styles','styles'),('header1','header'),('footer1','footer')]
    parts['[Content_Types].xml']=XML+'<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Default Extension="png" ContentType="image/png"/>'+''.join(f'<Override PartName="/word/{name}.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.{kind}+xml"/>' for name,kind in types)+'</Types>'
    output=BASE/'GUIA_PRINCIPIOS_IHC.docx'
    with ZipFile(output,'w',ZIP_DEFLATED) as archive:
        for name,value in parts.items():
            ET.fromstring(value)
            archive.writestr(name,value.encode('utf-8'))
        for _,path in media.values():archive.write(path,'word/media/'+path.name)
    print(f'Word editable generado: {len(rows)} principios, {sum(bool(r["picture"]) for r in rows)} capturas incorporadas, {len(media)} imágenes únicas.')


if __name__=='__main__':main()
