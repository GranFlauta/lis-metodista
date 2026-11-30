"""Deriva variantes LABMET nítidas desde la geometría de los SVG originales.

Ejecutar: python3 scripts/optimizar_marca.py
Rojo en claro/cargas, plateado en oscuro. Los originales se conservan.
"""
from pathlib import Path
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1] / 'frontend/public/branding'
SVG = 'http://www.w3.org/2000/svg'
ET.register_namespace('', SVG)


def agregar_reflejo(root: ET.Element, parent: ET.Element, prefix: str) -> None:
    """Una sola franja, recortada por la silueta, sin filtros ni halo."""
    defs = root.find(f'{{{SVG}}}defs')
    gradient = root.find(f'.//*[@id="{prefix}H"]')
    if gradient is None:
        gradient = ET.SubElement(defs, f'{{{SVG}}}linearGradient', {
            'id': f'{prefix}H', 'x1': '0', 'y1': '0', 'x2': '1', 'y2': '0',
        })
        for offset, opacity in [('0', '0'), ('.5', '.8'), ('1', '0')]:
            ET.SubElement(gradient, f'{{{SVG}}}stop', {
                'offset': offset, 'stop-color': '#fff', 'stop-opacity': opacity,
            })
    group = ET.SubElement(parent, f'{{{SVG}}}g', {'clip-path': f'url(#{prefix}C)'})
    skew = ET.SubElement(group, f'{{{SVG}}}g', {'transform': 'skewX(-18)'})
    shine = ET.SubElement(skew, f'{{{SVG}}}g', {'class': f'{prefix}shine'})
    ET.SubElement(shine, f'{{{SVG}}}rect', {
        'x': '0', 'y': '0', 'width': '170', 'height': '1300', 'fill': f'url(#{prefix}H)',
    })


for filename, source, prefix, color in [
    ('labmet-login-light', 'labmet-loader', 'r', '#ff2b3b'),
    ('labmet-login-dark', 'labmet-login-dark', 'd', '#ffffff'),
    ('labmet-loader', 'labmet-loader', 'r', '#ff2b3b'),
]:
    for static in (False, True):
        tree = ET.parse(ROOT / f'{source}.svg')
        root = tree.getroot()
        # Se eliminan los contornos superpuestos anchos y translúcidos,
        # además de la segunda capa de circuito y el dibujo de entrada.
        for parent in list(root.iter()):
            for child in list(parent):
                classes = child.get('class', '').split()
                if (child.tag == f'{{{SVG}}}metadata'
                    or any(f'{prefix}{suffix}' in classes for suffix in ('aura', 'br', 'o', 'tg', 'shine'))
                    or (static and f'{prefix}lights' in classes)):
                    parent.remove(child)

        body = root.find(f'.//*[@class="{prefix}body"]')
        if prefix == 'd':
            # Plateado opaco, sin azul ni transparencias en el cuerpo. El
            # degradado pertenece al metal, no a contornos difuminados.
            gradient = root.find(f'.//*[@id="{prefix}G"]')
            silver = ['#f4f5f6', '#b4b8bd', '#eceef0', '#c6cad1', '#f8f9fa']
            for stop, value in zip(gradient, silver):
                stop.set('stop-color', value)
                stop.attrib.pop('stop-opacity', None)
            body.clear()
            body.set('class', 'dbody')
            ET.SubElement(body, f'{{{SVG}}}use', {
                'href': '#dB', 'fill': 'url(#dG)', 'stroke': '#9ca3af',
                'stroke-width': '1.2', 'stroke-linejoin': 'round',
            })
        else:
            body.set('stroke', '#bd030a')
            body.set('stroke-width', '1.2')
            body.set('stroke-linejoin', 'round')

        # Quita gradientes de bisel/contorno que ya no se utilizan.
        defs = root.find(f'{{{SVG}}}defs')
        for child in list(defs):
            if child.tag == f'{{{SVG}}}linearGradient' and child.get('id') != f'{prefix}G':
                defs.remove(child)
        if not static:
            agregar_reflejo(root, body if prefix == 'd' else root, prefix)
        style = root.find(f'{{{SVG}}}style')
        style.text = '' if static else f'''
.{prefix}lights{{fill:none;stroke:{color};stroke-width:3.4;stroke-dasharray:.16 .84;stroke-linecap:round;stroke-linejoin:round;animation:circuito 1.6s steps(24) infinite}}
.{prefix}shine{{animation:reflejo 3.2s steps(48) infinite}}
@keyframes circuito{{from{{stroke-dashoffset:0}}to{{stroke-dashoffset:-1}}}}
@keyframes reflejo{{from{{transform:translateX(-300px)}}to{{transform:translateX(1700px)}}}}
@media(prefers-reduced-motion:reduce){{.{prefix}lights,.{prefix}shine{{display:none;animation:none}}}}
'''
        suffix = 'static' if static else 'optimized'
        tree.write(ROOT / f'{filename}-{suffix}.svg', encoding='utf-8', xml_declaration=False)
