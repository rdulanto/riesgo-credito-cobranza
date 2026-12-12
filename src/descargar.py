"""Descarga el dataset UCI Default of Credit Card Clients (CC BY 4.0) en data/ccd.xls."""
import io, os, urllib.request, zipfile
URL = 'https://archive.ics.uci.edu/static/public/350/default+of+credit+card+clients.zip'
os.makedirs('data', exist_ok=True)
z = zipfile.ZipFile(io.BytesIO(urllib.request.urlopen(URL).read()))
name = [n for n in z.namelist() if n.endswith('.xls')][0]
open('data/ccd.xls', 'wb').write(z.read(name))
print('data/ccd.xls listo')
