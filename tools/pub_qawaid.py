# ينتج النسخة المنشورة من «قواعد الموجز» في media/files/qawaid-mujaz/ من نسخة العمل (لا يغيّرها).
# يحذف ملاحظات العمل (مفتاح البطاقة، تحقيق اللفظ، تنبيهات التصحيح الآلي)، ويضيف شريط «تحت المراجعة»، وشريط الأبواب.
import re, shutil, sys, pathlib
sys.path.insert(0, '/Users/test/Desktop/التراث الطبي/.أدوات شريط الأبواب'); from babbar import add as babbar
SRC = pathlib.Path('/Users/test/Desktop/التراث الطبي/قواعد الموجز - العمل/site')
OUT = pathlib.Path.home() / 'turath-al-tibb/media/files/qawaid-mujaz'
BASE = '/media/files/qawaid-mujaz/'
PAGE = '/research/qawaid-mujaz/'
REVIEW = ('<div class="review-note" style="background:#fff4d6;border:1px solid #d9b45a;color:#5a3d0a;padding:.7rem 1rem;margin:1rem 0;'
          'border-radius:6px;font-size:1.05rem;text-align:center">هذا العمل <b>تحت المراجعة</b>، وقد تتغيّر بعض مواضعه.</div>')
if OUT.exists(): shutil.rmtree(OUT)
(OUT / 'src').mkdir(parents=True)
shutil.copy2(SRC / 'style.css', OUT / 'style.css')
h = (SRC / 'index.html').read_text(encoding='utf-8')
n0 = len(h)
h = re.sub(r'<details class="key">.*?</details>\s*', '', h, flags=re.S)
h = re.sub(r'<div class="blk"><div class="lab">تحقيق اللفظ</div><p class="tah">.*?</p></div>', '', h, flags=re.S)
h = re.sub(r'<div class="fix">.*?</div>', '', h, flags=re.S)
h = h.replace('، وتحقيق لفظها على نسخة ثانية', '')
h = h.replace('افتح المصدر من جهازك ←', 'نص المصدر ←')
h = re.sub(r'(?<=["\'])src/', BASE + 'src/', h)
h = h.replace('href="style.css"', f'href="{BASE}style.css"')
h = h.replace('<p class="byline">إعداد: التراث الطبي</p>', '<p class="byline">إعداد: التراث الطبي</p>' + REVIEW, 1)
for bad in ('مفتاح البطاقة', '>تحقيق اللفظ<', 'class="fix"', 'من جهازك'):
    assert bad not in h, bad
assert 'totop' in h and 'تحت المراجعة' in h
h = babbar(h)
(OUT / 'index.html').write_text(h, encoding='utf-8')
for f in (SRC / 'src').iterdir():
    t = f.read_text(encoding='utf-8')
    t = t.replace('href="../index.html"', f'href="{PAGE}"').replace('المصدر من جهازك', 'نص المصدر')
    t = t.replace('<head>', '<head><meta name="robots" content="noindex,follow">', 1)
    (OUT / 'src' / f.name).write_text(t, encoding='utf-8')
print('index', n0, '->', len(h), '| src', len(list((OUT / 'src').iterdir())), '| babbar', 'babbar' in h)
