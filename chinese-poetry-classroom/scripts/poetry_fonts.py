"""Series typography. Only bundled, hash-checked font files may be used."""
from functools import lru_cache
from pathlib import Path
import hashlib, json

SOURCE = Path(__file__).resolve()
ROOT = (SOURCE.parent / 'fonts' if (SOURCE.parent / 'fonts').is_dir()
        else SOURCE.parents[1] / 'assets' / 'fonts')
A = 'ZhiMangXing-Regular.ttf'
B = 'MaShanZheng-Regular.ttf'
N = 'NotoSansSC.ttf'
PDF_N = 'PoetrySansSC-Regular.ttf'
BY_ROLE = {'brush':A, 'kai':B, 'song':B, 'sans':N, 'latin':N, 'norm':N, 'bold':N}
PDF = {'br':B, 'kai':B, 'st':B, 'he':PDF_N, 'py':PDF_N}
lock = json.loads((ROOT / 'lock.json').read_text())
required = {A,B,N,PDF_N,'ZhiMangXing-OFL.txt','MaShanZheng-OFL.txt','NotoSansSC-OFL.txt'}
if set(lock) != required:
    raise RuntimeError('字库清单不完整，请还原整套 fonts 目录')
for filename, rec in lock.items():
    if hashlib.sha256((ROOT / filename).read_bytes()).hexdigest() != rec['sha256']:
        raise RuntimeError('字体或许可文件校验失败，请还原 ' + filename)
coverage = {k:frozenset(v.pop('glyphs')) for k,v in lock.items() if k.endswith('.ttf')}
fonts = {role:(ROOT / name, 0) for role,name in BY_ROLE.items()}

def check(filename, text):
    missing = set(text).difference(coverage[filename], '\r\n\t')
    if missing:
        raise ValueError(filename + ' 缺字 ' + ''.join(sorted(missing)) + '，请核对排版或字库')

@lru_cache(4096)
def role_for(role, text):
    filename=BY_ROLE[role]
    missing=set(text).difference(coverage[filename], '\r\n\t')
    if missing and filename in (A,B) and missing.issubset(set('·①②③④⑤⑥⑦⑧⑨⑩•‧⸱')):
        check(N,text)
        return 'sans'
    check(filename, text)
    return role

def check_lesson(d):
    check(A,d['title'])
    for row in d['lines']:
        for f in [A,B]:
            check(f,row['text'])
        check(N,row['pinyin'])
        check(PDF_N,row['pinyin'])

@lru_cache(256)
def font(name, size):
    from PIL import ImageFont
    filename=BY_ROLE[name]
    face=ImageFont.truetype(str(ROOT / filename), int(size))
    if filename==N:
        face.set_variation_by_axes([620 if name=='bold' else 460])
    return face

def register_worksheet():
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    for name,filename in PDF.items():
        pdfmetrics.registerFont(TTFont(name,str(ROOT / filename),validate=0))
def worksheet_role(role,text):
    if role in ('br','kai','st') and not set(text).issubset(coverage[B]):
        if set(text).difference(coverage[B]).issubset(set('·①②③④⑤⑥⑦⑧⑨⑩•‧⸱')):
            role='he'
    check(PDF[role], text)
    return role

