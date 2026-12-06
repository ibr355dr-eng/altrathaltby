// سكربت حفظ نتائج «المرآة المختصرة» في جدول Google.
// مشروع Apps Script مستقل مربوط بالجدول بمعرّفه؛ شغّل setup مرة، ثم «نشر ← نشر جديد ← تطبيق ويب»:
// التنفيذ بصفتي، والوصول: أي شخص. ورابط التطبيق يوضع في content/settings.json في mirror_sheet_url.
const SHEET_ID = '1WP-_k2H5g7CleMJgA5Zf4m1Uwsq3Py90SDrQw4ivX78';
const SHEET = 'النتائج';
const HEAD = ['الوقت', 'الاسم', 'الجنس', 'العمر', 'الطول', 'الوزن', 'الكتلة', 'اللون', 'الطبع',
  'الحرارة', 'الرطوبة', 'أسئلة الحرارة', 'أسئلة الرطوبة', 'الحال', 'الأجوبة'];

// يمنع أن تُفهم القيمة صيغةً في الجدول
function cell(v, max) {
  let s = v === undefined || v === null ? '' : String(v);
  s = s.slice(0, max || 200);
  return /^[=+\-@]/.test(s) ? "'" + s : s;
}

// تُشغَّل مرة واحدة من المحرر: تسمّي الجدول وتكتب رأسه وتطلب الصلاحية
function setup() {
  const ss = SpreadsheetApp.openById(SHEET_ID);
  ss.rename('نتائج المرآة');
  const sh = ss.getSheetByName(SHEET) || ss.insertSheet(SHEET);
  if (sh.getLastRow() === 0) { sh.appendRow(HEAD); sh.setFrozenRows(1); sh.setRightToLeft(true); }
  const first = ss.getSheets()[0];
  if (first.getName() !== SHEET && first.getLastRow() === 0 && ss.getSheets().length > 1) ss.deleteSheet(first);
}

function doPost(e) {
  const lock = LockService.getScriptLock();
  lock.waitLock(10000);
  try {
    const d = JSON.parse(e.postData.contents);
    if (d && d.v === 2) return writeReadable(d);
    if (!d || d.v !== 1) return ContentService.createTextOutput('bad');
    const ss = SpreadsheetApp.openById(SHEET_ID);
    const sh = ss.getSheetByName(SHEET) || ss.insertSheet(SHEET);
    if (sh.getLastRow() === 0) { sh.appendRow(HEAD); sh.setFrozenRows(1); sh.setRightToLeft(true); }
    const sex = d.sex === 'f' ? 'أنثى' : d.sex === 'm' ? 'ذكر' : '';
    const st = d.state || {};
    const state = [st.x > 0 ? 'حرّ' : st.x < 0 ? 'برد' : '', st.y > 0 ? 'رطوبة' : st.y < 0 ? 'يبس' : ''].filter(String).join(' و');
    sh.appendRow([
      new Date(), cell(d.name, 60), sex, cell(d.age, 5), cell(d.hgt, 6), cell(d.wgt, 6),
      d.bmi === null || d.bmi === undefined ? '' : Number(d.bmi) || '', cell(d.lawn, 20), cell(d.tab, 60),
      Number(d.h) || 0, Number(d.m) || 0, Number(d.hn) || 0, Number(d.mn) || 0, state,
      cell(JSON.stringify(d.ans || {}), 2000)
    ]);
    return ContentService.createTextOutput('ok');
  } catch (err) {
    return ContentService.createTextOutput('error');
  } finally {
    lock.releaseLock();
  }
}

// النسخة المقروءة: كل سؤال في عمود باسمه، والجواب بلفظه كما رآه العميل، والنتيجة بنصها
const READABLE = { mizan: 'مرآة ميزان العروق' };
function writeReadable(d) {
  const name = READABLE[d.sheet];
  if (!name || !Array.isArray(d.cols)) return ContentService.createTextOutput('bad');
  const ss = SpreadsheetApp.openById(SHEET_ID);
  let sh = ss.getSheetByName(name);
  if (!sh) { sh = ss.insertSheet(name); sh.setRightToLeft(true); }
  let head = sh.getLastRow() === 0 ? ['الوقت'] : sh.getRange(1, 1, 1, sh.getLastColumn()).getValues()[0].map(String);
  const row = new Array(head.length).fill('');
  row[0] = new Date();
  d.cols.slice(0, 60).forEach(function (c) {
    if (!Array.isArray(c)) return;
    const h = cell(c[0], 60);
    if (!h) return;
    let i = head.indexOf(h);
    if (i < 0) { head.push(h); row.push(''); i = head.length - 1; }
    const v = c[1];
    row[i] = typeof v === 'number' ? v : cell(v, h === 'النتيجة كما ظهرت' ? 5000 : 300);
  });
  sh.getRange(1, 1, 1, head.length).setValues([head]).setFontWeight('bold');
  sh.setFrozenRows(1);
  sh.appendRow(row);
  return ContentService.createTextOutput('ok');
}
