import csv
import json
from collections import Counter
from pathlib import Path

def write_queue_report(queues, output_dir):
    dest=Path(output_dir); dest.mkdir(parents=True,exist_ok=True)
    summary={k:len(v) for k,v in queues.items()}
    rows=[]
    for queue,offers in queues.items():
        for offer in offers:
            rows.append({'cola':queue,'titulo':offer.get('titulo',''), 'url':offer.get('url',''), 'elegibilidad':offer.get('elegibilidad',''), 'motivo':offer.get('motivo_integracion') or offer.get('motivo_ubicacion','')})
    with (dest/'informe_colas.csv').open('w',encoding='utf-8-sig',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=['cola','titulo','url','elegibilidad','motivo']);writer.writeheader();writer.writerows(rows)
    (dest/'informe_colas.json').write_text(json.dumps({'resumen':summary,'ofertas':rows},ensure_ascii=False,indent=2),encoding='utf-8')
    lines=['# Informe de colas','',f"- Continuar/evaluadas: {summary.get('continuar',summary.get('evaluadas',0))}",f"- Verificar: {summary.get('verificar',0)}",f"- Descartar: {summary.get('descartar',0)}",'', 'Detalle completo: `informe_colas.csv`.']
    (dest/'informe_colas.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    return summary
