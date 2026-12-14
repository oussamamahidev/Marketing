import pymupdf as f
from pathlib import Path as P
for x in P(__file__).resolve().parents[1].joinpath('diagrams').rglob('*.svg'):
 d=f.open(x)
 pdf=f.open('pdf',d.convert_to_pdf())
 pdf.save(x.with_suffix('.pdf'))
 if 'eraser' in str(x):pdf[0].get_pixmap(matrix=f.Matrix(3,3)).save(x.with_suffix('.png'))
print('converted')
