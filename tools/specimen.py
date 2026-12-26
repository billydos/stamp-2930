"""Three-page type specimen. Run with Python and PyMuPDF on Windows."""
from pathlib import Path
import sys
import json
import pymupdf as pdf

ROOT = Path(sys.argv[1])
family, version = sys.argv[2:4]
config = Path(__file__).resolve().parents[1]/'config'
styles = json.loads((config/'weights.json').read_text(encoding='utf8'))['styles']
segments = json.loads((config/'segments.json').read_text(encoding='utf8'))
curve = family == 'Bezier'
name = 'Stamp2930Bezier' if curve else 'Stamp2930'
OUT = ROOT / 'specimens' / (name + '.pdf')
ink = (0.075,0.135,0.17)
sub = (.29,.37,.40)
grid = (.81,.84,.83)
paper = (.978,.974,.95)
doc=pdf.open()
for index,style in enumerate(styles):
    p=doc.new_page(width=700,height=910)
    accent=[(.13,.33,.51),(0,.37,.35),(.69,.23,.09)][index]
    p.draw_rect(p.rect,color=None,fill=paper)
    path=ROOT/'fonts'/family/f'{name}-{style}.ttf'
    face=pdf.Font(fontfile=str(path))
    p.insert_font(fontname='stamp',fontfile=str(path))
    for label,file in [('ui','segoeui'),('bold','segoeuib')]:
        p.insert_font(fontname=label,fontfile='C:/Windows/Fonts/'+file+'.ttf')
    def stamp(x,y,text,size,limit=620,color=ink):
        assert all(face.has_glyph(ord(c)) for c in text), text
        size=min(size,limit/face.text_length(text,fontsize=1))
        p.insert_text((x,y),text,fontname='stamp',fontsize=size,color=color)
    def label(x,y,text,size=10,color=sub,bold=False):
        p.insert_text((x,y),text,fontname='bold' if bold else 'ui',fontsize=size,color=color)
    def rule(y):
        p.draw_line((40,y),(660,y),color=grid,width=.72)
    label(40,38,'ПРИБОРНЫЙ ШРИФТ     /     ПО МОТИВАМ ГОСТ 2930-62',10,accent,True)
    label(567,38,f'ОБРАЗЕЦ    0{index+1} / 03',10,accent,True)
    rule(52)
    stamp(38,113,'Stamp 2930',62,352)
    stamp(415,113,style,54,245,accent)
    label(40,141,'Bezier    /    Квадратичные кривые Безье' if curve else
          f"Segments    /    Прямые отрезки    /    steps {segments['steps']}    /    cap_steps {segments['cap_steps']}",11)
    stroke = styles[style]['stroke']
    label(416,141,f'Штрих {stroke}    •    Высота {640+stroke}    /    1000 ед.',10)
    p.draw_rect((40,164,660,283),color=None,fill=ink)
    stamp(58,217,'КР580ВМ80А',46,334,(1,1,1))
    stamp(58,258,'К155ЛА3     09 86',29,296,(1,1,1))
    p.draw_line((388,182),(388,265),color=sub,width=.9)
    stamp(411,204,'ПИТАНИЕ   +5 В',24,228,(1,1,1))
    stamp(411,233,'R1   4,7 кОм   ±5%',22,228,(1,1,1))
    stamp(411,262,'С2   100 мкФ   25 В',22,228,(1,1,1))
    label(40,313,'01     РУССКИЙ АЛФАВИТ',10,accent,True)
    stamp(39,350,'АБВГДЕЁЖЗИЙКЛМНОПРСТУФХЦЧШЩЪЫЬЭЮЯ',31)
    stamp(39,386,'абвгдеёжзийклмнопрстуфхцчшщъыьэюя',31)
    rule(406)
    label(40,429,'02     ЛАТИНИЦА',10,accent,True)
    stamp(39,466,'ABCDEFGHIJKLMNOPQRSTUVWXYZ',34)
    stamp(39,503,'abcdefghijklmnopqrstuvwxyz',34)
    rule(524)
    label(40,547,'03     ГРЕЧЕСКИЙ АЛФАВИТ',10,accent,True)
    stamp(39,584,'ΑΒΓΔΕΖΗΘΙΚΛΜΝΞΟΠΡΣΤΥΦΧΨΩ',34)
    stamp(39,621,'αβγδεζηθικλμνξοπρσςτυφχψω',34)
    rule(642)
    label(40,665,'04     ЦИФРЫ И ЗНАКИ',10,accent,True)
    stamp(39,705,'0123456789   №  %  °  µ  Ω  +  −  ±  ×  ÷  =  ≠  ≈  ≤  ≥  √  ∞',30)
    stamp(39,739,'! ? . , : ; … « » “ ” ( ) [ ] { } * # / '+chr(92)+' | & @ $ ← →',25)
    rule(758)
    label(40,782,'05     НАБОР В МАЛОМ РАЗМЕРЕ',10,accent,True)
    stamp(40,811,'Ёмкость   •   Выходное напряжение   •   Частота   •   Мощность'.replace('•','·'),19)
    stamp(40,838,'Предел измерений 0–12 В     Ток нагрузки 150 мА     Температура −25…+70 °C',15)
    rule(861)
    label(40,884,('STAMP 2930 BEZIER' if curve else 'STAMP 2930')+'    /    '+style.upper(),10,ink,True)
    label(451,884,'Цифровая реконструкция    •    Версия '+version,10)
doc.set_metadata({'title':('Stamp 2930 Bezier' if curve else 'Stamp 2930')+' — Light, Regular и Bold'})
doc.subset_fonts()
doc.save(str(OUT),garbage=4,deflate=True,no_new_id=True)
