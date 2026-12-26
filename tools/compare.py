"""Generate the side-by-side comparison from the six release files."""
from pathlib import Path
import json
import sys
import pymupdf as pdf

ROOT = Path(sys.argv[1])
config = Path(__file__).resolve().parents[1]/'config'
styles = json.loads((config/'weights.json').read_text(encoding='utf8'))['styles']
segments = json.loads((config/'segments.json').read_text(encoding='utf8'))
doc = pdf.open()
p = doc.new_page(width=800, height=838)
ink = (.074,.137,.17)
teal = (0,.36,.33)
rust = (.68,.23,.09)
rule = (.78,.81,.80)
p.draw_rect(p.rect, color=None, fill=(.98,.978,.96))
for key, file in [('ui','segoeui'),('bold','segoeuib')]:
    p.insert_font(fontname=key,fontfile='C:/Windows/Fonts/'+file+'.ttf')

def label(x,y,s,size=12,color=ink,bold=False):
    p.insert_text((x,y),s,fontname='bold' if bold else 'ui',fontsize=size,color=color)

label(39,46,'Stamp 2930',25,ink,True)
label(516,43,'СРАВНЕНИЕ КОНТУРОВ    /    1000 ЕД.',12,teal,True)
for y in (65,331,559,792):
    p.draw_line((40,y),(760,y),color=rule,width=.8)
p.draw_line((400,83),(400,773),color=rule,width=.8)
for i,(folder,stem,title) in enumerate([
    ('Segments','Stamp2930','Отрезки'),
    ('Bezier','Stamp2930Bezier','Кривые Безье')]):
    x = 40 + i*386
    label(x,100,title,18,ink,True)
    if folder == 'Segments':
        label(x+92,99,f"steps {segments['steps']}    /    cap_steps {segments['cap_steps']}",12,teal)
    for j,style in enumerate(styles):
        font = f'F{i}{j}'
        path = ROOT/'fonts'/folder/f'{stem}-{style}.ttf'
        p.insert_font(fontname=font,fontfile=str(path))
        face=pdf.Font(fontfile=str(path))
        y=131+j*228
        label(x,y,style.upper() + '    /    ' + str(styles[style]['stroke']),12,[(.13,.33,.51),teal,rust][j],True)
        for text,size,dy in [('BCD',147,121),('0123456789',44,175)]:
            assert face.text_length(text,fontsize=size)<328
            p.insert_text((x-3,y+dy),text,fontname=font,fontsize=size,color=ink)
label(40,819,'Совпадают ширины символов и кернинг. Образцы слева и справа набраны одним кеглем.',12)
doc.set_metadata({'title':'Stamp 2930  /  Отрезки и кривые Безье'})
doc.subset_fonts()
doc.save(str(ROOT/'specimens'/'Comparison.pdf'),garbage=4,deflate=True,no_new_id=True)
with pdf.open(ROOT/'specimens'/'Comparison.pdf') as saved:
    saved[0].get_pixmap(matrix=pdf.Matrix(1.5,1.5)).save(ROOT/'specimens'/'Comparison.png')
