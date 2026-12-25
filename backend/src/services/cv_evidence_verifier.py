"""Conservative CV evidence verification. Text matches are candidates, not proof of qualification."""
from __future__ import annotations
import re
import unicodedata

def norm(value):
    text=unicodedata.normalize('NFKD',str(value).casefold())
    return re.sub(r'\s+',' ',''.join(c for c in text if not unicodedata.combining(c))).strip()

def cv_texts(node, path='$'):
    """Traverse CV master and retain JSON paths for auditable citations."""
    if isinstance(node,dict):
        for key,value in node.items():
            if key in {'archivo_pdf','url','email','telefono','phone'}: continue
            yield from cv_texts(value,f'{path}.{key}')
    elif isinstance(node,list):
        for i,value in enumerate(node): yield from cv_texts(value,f'{path}[{i}]')
    elif isinstance(node,str) and node.strip():
        yield path,node

def verify_cv_evidence(extraction:dict, cv_master:dict)->dict:
    if not isinstance(extraction,dict) or not isinstance(extraction.get('requisitos'),list):
        raise ValueError('Extraccion invalida: requisitos debe ser una lista')
    if not isinstance(cv_master,dict): raise ValueError('CV maestro invalido')
    texts=list(cv_texts(cv_master))
    results=[]
    for req in extraction['requisitos']:
        if not isinstance(req,dict) or not isinstance(req.get('texto'),str):
            raise ValueError('Requisito invalido')
        phrase=norm(req['texto'])
        # Exact full-phrase evidence only. No keyword or semantic inference.
        hits=[]
        if phrase:
            pattern=re.compile(r'(?<!\w)'+re.escape(phrase)+r'(?!\w)')
            for path,text in texts:
                if pattern.search(norm(text)):
                    hits.append({'ruta_cv':path,'texto_cv':text[:300]})
        results.append({'requisito':req['texto'],'tipo':req.get('tipo','no_especificado'),
                        'estado':'coincidencia_textual_pendiente_revision' if hits else 'no_acreditado',
                        'evidencias_cv':hits[:5]})
    return {'requisitos_verificados':results,'evaluacion_completa':False,
            'nota':'Las coincidencias literales no acreditan por si solas experiencia, duracion, certificaciones ni dominio. Requieren contraste de significado y validacion.'}
