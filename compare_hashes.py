import hashlib, os

base_dir = r'C:\Users\Edward\Tec Semestre 6\Ingenieria de Software\Sistema hermila\codigo'
comp_dir = r'C:\Users\Edward\Tec Semestre 6\Ingenieria de Software\Sistema hermila\codigo_companera'

files_to_check = [
    "static/css/hermila.css",
    "sistema_hermila/middleware/inactividad.py",
    "sistema_hermila/middleware/visibilidad.py",
    "usuarios/backends.py",
    "usuarios/forms.py",
    "usuarios/context_processors.py",
    "sistema_hermila/urls.py",
    "sistema_hermila/asgi.py",
    "sistema_hermila/wsgi.py",
    "manage.py",
    "usuarios/admin.py",
    "usuarios/migrations/0001_initial.py",
    "usuarios/migrations/__init__.py",
]

for f in files_to_check:
    p1 = os.path.join(base_dir, f)
    p2 = os.path.join(comp_dir, f)
    if not os.path.exists(p1) or not os.path.exists(p2):
        print(f"FALTANTE: {f}")
        continue
    with open(p1, 'rb') as fh: h1 = hashlib.sha256(fh.read()).hexdigest()
    with open(p2, 'rb') as fh: h2 = hashlib.sha256(fh.read()).hexdigest()
    if h1 == h2:
        print(f"IDÉNTICO: {f}")
    else:
        print(f"DIFERENTE: {f}")
