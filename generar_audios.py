#!/usr/bin/env python3
"""Genera un audio (MP3) con voz natural para cada definición de los roscos.

Uso:  python3 generar_audios.py [documento.docx]

Necesita el paquete edge-tts (pip install edge-tts) y conexión a internet:
el texto de cada definición se envía al servicio de voz de Microsoft.
Los archivos se guardan en audio/<rosco>-<nn>.mp3, con el mismo orden que usa
empaquetar_roscos.py. Solo se generan los que faltan o cuyo texto ha cambiado.
"""
import asyncio, glob, hashlib, json, os, re, sys

import edge_tts

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import empaquetar_roscos as emp

VOZ = 'es-ES-ElviraNeural'
AQUI = emp.AQUI
DEST = os.path.join(AQUI, 'audio')


def roscos(docx):
    """Mismos identificadores, recortes y orden que el paquete de la web."""
    out = []
    for titulo, filas in emp.leer(docx):
        cursos = re.findall(r'\d', titulo.split('·')[0])
        nivel = '–'.join(c + '.º' for c in cursos) + ' ESO'
        m = re.search(r'Rosco\s*\d+', titulo)
        nombre = m.group(0) if m else 'Rosco'
        for letra in emp.QUITAR.get((nivel, nombre), []):
            filas = [f for f in filas if f['l'] != letra]
        filas = filas[:emp.MAX]
        if len(filas) < emp.MAX:
            continue
        out.append((''.join(cursos) + '-' + re.sub(r'\D', '', nombre), filas))
    return out


def para_leer(texto):
    """Pequeños arreglos para que la lectura suene natural."""
    t = re.sub(r'[«»‘’“”"]', '', texto).strip()
    t = t.replace('…', '...')
    if t[-1] not in '.?!':
        t += '.'
    return t


async def main():
    docx = sys.argv[1] if len(sys.argv) > 1 else sorted(glob.glob(os.path.join(AQUI, '*.docx')))[0]
    os.makedirs(DEST, exist_ok=True)
    indice_ruta = os.path.join(DEST, 'indice.json')
    indice = json.load(open(indice_ruta, encoding='utf-8')) if os.path.exists(indice_ruta) else {}
    hechos = 0
    for ident, filas in roscos(docx):
        for i, f in enumerate(filas):
            nombre = '%s-%02d.mp3' % (ident, i)
            texto = para_leer(f['d'])
            huella = hashlib.sha1((VOZ + '|' + texto).encode('utf-8')).hexdigest()
            ruta = os.path.join(DEST, nombre)
            if indice.get(nombre) == huella and os.path.exists(ruta) and os.path.getsize(ruta) > 1000:
                continue
            for intento in range(4):
                try:
                    await edge_tts.Communicate(texto, VOZ).save(ruta)
                    if os.path.getsize(ruta) > 1000:
                        break
                except Exception as e:  # red inestable: reintentar
                    print('   reintento %s: %s' % (nombre, e))
                    await asyncio.sleep(2)
            else:
                sys.exit('No se pudo generar ' + nombre)
            indice[nombre] = huella
            hechos += 1
            print('  %s  %s' % (nombre, texto[:60]))
    json.dump(indice, open(indice_ruta, 'w', encoding='utf-8'), indent=0, sort_keys=True)
    print('%d audios nuevos; %d en total' % (hechos, len(indice)))


if __name__ == '__main__':
    asyncio.run(main())
