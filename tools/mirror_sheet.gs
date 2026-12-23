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
  row[0] = (d.k === READ_KEY && d.time) ? new Date(d.time) : new Date();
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

// قراءة النتائج لصفحة «نتائج المرآة» على جهاز صاحب العمل؛ لا تُقرأ إلا بالمفتاح
const READ_KEY = 'ضع_المفتاح_هنا'; // المفتاح الحقيقي على جهاز صاحب العمل وحده، لا في هذا المستودع
function doGet(e) {
  const p = (e && e.parameter) || {};
  if (p.k !== READ_KEY) return ContentService.createTextOutput('no');
  const sh = SpreadsheetApp.openById(SHEET_ID).getSheetByName(p.s === 'old' ? SHEET : (READABLE[p.s || 'mizan'] || ''));
  if (p.op === 'del' && sh && p.name) {
    // حذف الأسطر التي اسمها كذا بالضبط (للتجارب)
    const lock = LockService.getScriptLock(); lock.waitLock(10000);
    try {
      const v = sh.getDataRange().getDisplayValues(), c = v[0].indexOf('الاسم'); let n = 0;
      for (let i = v.length - 1; i >= 1; i--) if (c >= 0 && v[i][c] === p.name) { sh.deleteRow(i + 1); n++; }
      return ContentService.createTextOutput('deleted ' + n);
    } finally { lock.releaseLock(); }
  }
  if (p.op === 'dedup' && sh) {
    // حذف النتائج المكررة: ما طابق سطراً قبله في كل شيء إلا الوقت، ويبقى أوله
    const lock = LockService.getScriptLock(); lock.waitLock(10000);
    try {
      const v = sh.getDataRange().getDisplayValues(), seen = {}, dup = [];
      for (let i = 1; i < v.length; i++) { const k = JSON.stringify(v[i].slice(1)); if (seen[k]) dup.push(i + 1); else seen[k] = 1; }
      for (let j = dup.length - 1; j >= 0; j--) sh.deleteRow(dup[j]);
      return ContentService.createTextOutput('deduped ' + dup.length);
    } finally { lock.releaseLock(); }
  }
  let rows = [];
  if (sh && sh.getLastRow() > 1) {
    const v = sh.getDataRange().getDisplayValues();
    const head = v[0];
    rows = v.slice(1).map(function (r) { const o = {}; head.forEach(function (h, i) { o[h] = r[i]; }); return o; });
  }
  const out = JSON.stringify(rows);
  if (p.cb && /^[A-Za-z_$][\w$]*$/.test(p.cb)) return ContentService.createTextOutput(p.cb + '(' + out + ')').setMimeType(ContentService.MimeType.JAVASCRIPT);
  return ContentService.createTextOutput(out).setMimeType(ContentService.MimeType.JSON);
}
