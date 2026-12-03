"""PASSO 3a — xml_reframe.py IG01 : lê work/IGxx_revisado.xml (exportado do Premiere pelo Edit Link export_as_fcp_xml
DEPOIS da aprovação — o usuário pode ter mexido) e grava work/reframe_IGxx.json: cada clipe com tempo no episódio e a
posição X aprovada (centro horizontal do FCP XML -> x = 540 + h*1920)."""
import json, sys, xml.etree.ElementTree as ET
n = sys.argv[1]
r = ET.parse(f'{n}_revisado.xml').getroot(); seq = r.find('sequence')
tb = int(seq.findtext('rate/timebase')); F = 1001 / (tb * 1000) if seq.findtext('rate/ntsc') == 'TRUE' else 1 / tb
out = []
for c in seq.find('media/video/track').findall('clipitem'):
    st, i, o = (int(c.findtext(k)) * F for k in ('start', 'in', 'out'))
    cen = [p for p in c.iter('parameter') if p.findtext('parameterid') == 'center']
    h = float(cen[0].find('value').findtext('horiz')) if cen else 0.0
    out.append({'seq': round(st, 3), 'src': round(i, 3), 'srcEnd': round(o, 3), 'x': round(540 + h * 1920, 1)})
json.dump(out, open(f'reframe_{n}.json', 'w'), indent=0)
print(n, len(out), 'clipes,', round(sum(p['srcEnd'] - p['src'] for p in out), 2), 's')
