"""Build a reflowable editorial copy from the same report sources and BibTeX outputs."""
from pathlib import Path as P
import re, os
from docx import Document
from docx.shared import Mm, Pt, RGBColor
from docx.oxml import OxmlElement as E
from docx.oxml.ns import qn
from PIL import Image
os.chdir(P(__file__).resolve().parents[1])
d=Document()
s=d.sections[0]
s.page_width,s.page_height=Mm(210),Mm(297)
s.left_margin,s.right_margin=Mm(27),Mm(23)
s.top_margin,s.bottom_margin=Mm(22),Mm(22)
forest=RGBColor.from_string('183E35')
for style in ['Heading 1','Heading 2','Heading 3','Title','Caption']:
 d.styles[style].font.color.rgb=forest
style=d.styles['Normal']
style.font.name='Cambria'
style.font.size=Pt(11)
style.paragraph_format.space_after=Pt(7)
style.paragraph_format.line_spacing=1.1
s.header.paragraphs[0].text='ENSIAS    /    Maroc Affiliate                                           Engineering internship report'
foot=s.footer.paragraphs[0]
foot.alignment=1
e=E('w:fldSimple');e.set(qn('w:instr'),'PAGE');foot._p.append(e)
s.different_first_page_header_footer=True
meta=dict(re.findall(r'\\newcommand{\\(\w+)}{([^}]+)}',P('metadata.tex').read_text()))
for k,sz,sp in [('school',22,20),('fieldofstudy',14,8),('reporttitle',25,90),('host',16,30),('student',16,12),('dates',12,60),('academicsupervisor',12,10),('companysupervisor',12,10),('academicyear',12,22)]:
 p=d.add_paragraph()
 p.paragraph_format.space_before=Pt(sp)
 r=p.add_run(meta[k]);r.font.size=Pt(sz);r.font.color.rgb=forest;r.bold=sz>14
 if k=='fieldofstudy':d.add_paragraph('ENGINEERING INTERNSHIP REPORT')
aux=P('main.aux').read_text()
refs=dict(re.findall(r'\\newlabel{([^}]+)}{{([^}]+)}',aux))
cites=dict(re.findall(r'\\bibcite{([^}]+)}{(\d+)}',aux))
def clean(t):
 t=re.sub(r'\\cite{([^}]+)}',lambda m:'['+', '.join(cites[a] for a in m[1].split(','))+']',t)
 t=re.sub(r'\\ref{([^}]+)}',lambda m:refs[m[1]],t)
 t=re.sub(r'\\(code|source|textbf|emph|url|textit){([^}]+)}',r'\2',t)
 for a,b in [(r'\%','%'),(r'\_','_'),(r'\&','&'),(r'\quad','   '),(r'\medskip',''),(r'\newblock',' '),(r'\em ',''),(r'\itshape',''),(r'\leq','≤'),(r'\geq','≥'),(r'\times','×'),(r'\mathrm',''),(r'\operatorname',''),(r'\bigl',''),(r'\bigr',''),(r'\sum','Σ'),(r'\begin{quote}',''),(r'\end{quote}',''),('~',' '),('$',''),('{',''),('}',''),('--','–'),("''",'”'),(chr(96)*2,'“')]:t=t.replace(a,b)
 return ' '.join(t.split())
def heading(t,l=1):
 p=d.add_heading(t,level=l)
 if l==1:p.paragraph_format.page_break_before=True
def cap(t,keep=False):
 p=d.add_paragraph(t,'Caption');p.alignment=1;p.paragraph_format.keep_with_next=keep
def table(rows):
 tab=d.add_table(rows=0,cols=len(rows[0]));tab.style='Light Shading Accent 1'
 for j,row in enumerate(rows):
  r=tab.add_row()
  r._tr.get_or_add_trPr().append(E('w:cantSplit'))
  if not j:r._tr.get_or_add_trPr().append(E('w:tblHeader'))
  assert len(row)==len(r.cells), row
  for c,v in zip(r.cells,row):
   p=c.paragraphs[0];p.paragraph_format.space_after=Pt(4)
   run=p.add_run(clean(v));run.font.size=Pt(9)
 d.add_paragraph().paragraph_format.space_after=Pt(0)
def code(t,caption):
 p=d.add_paragraph()
 p.paragraph_format.keep_together=True;p.paragraph_format.keep_with_next=True
 p.paragraph_format.line_spacing=1
 r=p.add_run(t.rstrip());r.font.name='Consolas';r.font.size=Pt(8)
 cap(caption)
def index(suffix,title):
 heading(title)
 for l in P('main.'+suffix).read_text().splitlines():
  m=re.search(r'\\numberline \{([\d.]+)\}(?:\{\\ignorespaces )?(.*?)}+{[^}]+}{(chapter|section|figure|table)\.',l)
  if not m:continue
  p=d.add_paragraph();p.paragraph_format.space_after=Pt(2);p.paragraph_format.left_indent=Mm(6 if m[3]=='section' else 0)
  r=p.add_run(m[1]+'   '+clean(m[2]));r.bold=m[3]=='chapter';r.font.size=Pt(10)
chap=sec=sub=tn=ln=0
for name in ['frontmatter/acknowledgments','frontmatter/abstract','frontmatter/acronyms','chapters/general-introduction']+[str(x.with_suffix('')) for x in sorted(P('chapters').glob('chapter*.tex'))]+['chapters/general-conclusion']:
 if 'acronyms' in name:
  index('toc','Contents');index('lof','List of figures');index('lot','List of tables')
  heading('Abbreviations and Acronyms')
  table([['Term','Meaning']]+[x.rstrip('\\').split('&') for x in P(name+'.tex').read_text().splitlines() if ' & ' in x])
  continue
 data=P(name+'.tex').read_text()
 for block in data.split('\n\n'):
  b=block.strip()
  if not b or b.startswith((r'\clearpage',r'\FloatBarrier',r'\begingroup',r'\endgroup')):continue
  h=re.match(r'\\(chapter|front|section|subsection){(.+)}',b)
  if h:
   if h[1]=='chapter':
    chap+=1;sec=tn=ln=0;heading(str(chap)+'  '+h[2])
   elif h[1]=='front':heading(h[2])
   elif h[1]=='section':
    sec+=1;sub=0;heading(f'{chap}.{sec}  '+h[2],2)
   else:
    sub+=1;heading(f'{chap}.{sec}.{sub}  '+h[2],3)
   continue
  if r'\begin{figure}' in b:
   body,img=b.split(r'\begin{figure}')
   if body.strip():d.add_paragraph(clean(body))
   caption=re.search(r'\\caption{([^}]+)}\\label{([^}]+)}',img)
   path=re.search(r'\\includegraphics\[.*?\]{([^}]+)}',img)
   if path:
    png=P(path[1]).with_suffix('.png')
    with Image.open(png) as a:w,h=a.size
    p=d.add_paragraph();p.alignment=1;p.paragraph_format.keep_with_next=True
    p.add_run().add_picture(str(png),width=Mm(min(155,106*w/h)))
   else:table([['Route','Median ms'],['Readiness','3.78'],['Campaign list','5.86'],['Daily summary','9.66']])
   cap('Figure '+refs[caption[2]]+'   '+clean(caption[1]));continue
  if b.startswith(r'\begin{table}'):
   tn+=1
   cap(f'Table {chap}.{tn}   '+clean(re.search(r'\\caption{([^}]+)}',b)[1]),True)
   rows=b.split(r'\toprule')[1].split(r'\bottomrule')[0].replace(r'\midrule','').split('\\\\')
   table([r.split('&') for r in rows if r.strip()]);continue
  if b.startswith((r'\lstinputlisting',r'\begin{lstlisting}')):
   ln+=1
   m=re.search(r'caption={([^}]+)}',b)
   t=P(re.search(r'\]{([^}]+)}',b)[1]).read_text() if 'inputlisting' in b else '\n'.join(b.splitlines()[1:-1])
   code(t,f'Listing {chap}.{ln}   '+m[1]);continue
  if r'\begin{align}' in b:
   d.add_paragraph(clean(b.split(r'\begin{align}')[0]))
   for l in ['N = D − R       L = Σ nᵢ fᵢ','Contribution = N − G − L − S       Cost per delivery = S / n','Meta ROAS = V / S       Delivered ROAS = N / S']:d.add_paragraph(l).alignment=1
   continue
  b=b.replace(r'\[','').replace(r'\]','')
  d.add_paragraph(clean(b))
heading('Bibliography')
for m in re.finditer(r'\\bibitem{([^}]+)}(.*?)(?=\\bibitem|\\end{thebibliography})',P('main.bbl').read_text(),re.S):
 d.add_paragraph('['+cites[m[1]]+'] '+clean(m[2]))
assert len(d.inline_shapes)==68
d.core_properties.author=meta['student']
d.core_properties.title=meta['reporttitle']
d.save('output/Maroc_Affiliate_Internship_Report.docx')
