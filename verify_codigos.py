import os, re
base_dir = r'C:\Users\Edward\Tec Semestre 6\Ingenieria de Software\Sistema hermila\codigo\templates'
patrones = [r'RF-\d+', r'RN-\d+', r'PRO-\d+', r'P-\d+', r'SEG-\d+', r'AC-\d+', r'CA-\d+']
encontrados = []
for root, dirs, files in os.walk(base_dir):
    for f in files:
        if f.endswith('.html'):
            path = os.path.join(root, f)
            with open(path, 'r', encoding='utf-8') as fh:
                contenido = fh.read()
            for p in patrones:
                matchs = re.findall(p, contenido)
                if matchs:
                    encontrados.append((path, matchs))
if encontrados:
    print('ADVERTENCIA: Se encontraron códigos técnicos en:')
    for archivo, matchs in encontrados:
        print(f'  {archivo}: {matchs}')
else:
    print('OK: No se encontraron códigos técnicos internos en las plantillas HTML.')