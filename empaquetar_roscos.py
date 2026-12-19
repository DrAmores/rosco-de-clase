#!/usr/bin/env python3
"""Empaqueta los roscos del documento Word dentro de index.html.

Uso:  python3 empaquetar_roscos.py [documento.docx]

Lee cada tabla del documento (Letra | Definición | Solución), precedida de un
título del tipo "1.º-2.º ESO · Rosco 1", y sustituye la constante PACK de
index.html. El contenido va ofuscado (XOR + base64) para que las soluciones no
se lean a simple vista en la web publicada; no es un cifrado seguro.
"""
import base64, glob, json, os, re, sys, zipfile
from xml.etree import ElementTree as ET

AQUI = os.path.dirname(os.path.abspath(__file__))
W = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
CLAVE = b'rosco'
MAX = 20

# Letras que se quitan de un rosco concreto cuando tiene más de 20 (decisión de la profesora).
QUITAR = {('1.º–2.º ESO', 'Rosco 1'): ['K']}
# Erratas del documento que se corrigen al empaquetar.
ERRATAS = {'Infinitio': 'Infinitivo'}


def texto(p):
    return ''.join(t.text or '' for t in p.iter(W + 't')).strip()


def leer(docx):
    raiz = ET.fromstring(zipfile.ZipFile(docx).read('word/document.xml'))
    titulo, roscos = '', []
    for el in raiz.find(W + 'body'):
        if el.tag == W + 'p':
            if texto(el):
                titulo = texto(el)
        elif el.tag == W + 'tbl':
            filas = []
            for tr in el.iter(W + 'tr'):
                c = [' '.join(texto(p) for p in tc.iter(W + 'p') if texto(p)) for tc in tr.findall(W + 'tc')]
                if len(c) >= 3 and len(c[0]) == 1 and c[1] and c[2]:
                    filas.append({'l': c[0].upper(), 'd': c[1], 's': ERRATAS.get(c[2], c[2])})
            if filas:
                roscos.append((titulo, filas))
    return roscos


def main():
    docx = sys.argv[1] if len(sys.argv) > 1 else sorted(glob.glob(os.path.join(AQUI, '*.docx')))[0]
    pack = []
    for titulo, filas in leer(docx):
        cursos = re.findall(r'\d', titulo.split('·')[0])
        nivel = '–'.join(c + '.º' for c in cursos) + ' ESO'
        m = re.search(r'Rosco\s*\d+', titulo)
        nombre = m.group(0) if m else 'Rosco'
        for letra in QUITAR.get((nivel, nombre), []):
            filas = [f for f in filas if f['l'] != letra]
        if len(filas) > MAX:
            print('  AVISO: %s · %s tiene %d letras; se quitan las últimas: %s'
                  % (nivel, nombre, len(filas), ' '.join(f['l'] for f in filas[MAX:])))
            filas = filas[:MAX]
        if len(filas) < MAX:
            print('  AVISO: %s · %s solo tiene %d letras (hacen falta %d) y NO se incluye' % (nivel, nombre, len(filas), MAX))
            continue
        ident = ''.join(cursos) + '-' + re.sub(r'\D', '', nombre)
        pack.append({'id': ident, 'lvl': nivel, 'name': nombre, 'items': filas})
        print('  %s · %s: %s' % (nivel, nombre, ' '.join(f['l'] for f in filas)))
    crudo = json.dumps(pack, ensure_ascii=False, separators=(',', ':')).encode('utf-8')
    b64 = base64.b64encode(bytes(b ^ CLAVE[i % len(CLAVE)] for i, b in enumerate(crudo))).decode('ascii')
    ruta = os.path.join(AQUI, 'index.html')
    html = open(ruta, encoding='utf-8').read()
    nuevo, n = re.subn(r"const PACK = '[^']*';", "const PACK = '%s';" % b64, html)
    if n != 1:
        sys.exit('No encuentro la constante PACK en index.html')
    open(ruta, 'w', encoding='utf-8', newline='\n').write(nuevo)
    print('%d roscos empaquetados en index.html' % len(pack))


if __name__ == '__main__':
    main()
