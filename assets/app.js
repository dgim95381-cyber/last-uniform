/* 교복 마지막 날 — 졸업식 준비표
   * 서버(정적 생성)가 그린 내용을 그대로 두고, 날짜·대상·도장·캘린더·이미지·최신 측정 주 확인만 브라우저에서 다룬다.
   * 저장은 이 브라우저의 localStorage에만 한다. 서버로 보내는 개인 정보 없음. */
(function () {
  'use strict';
  var CFG = window.LM_CONFIG || {};
  var BASE = CFG.base || '';
  var STORE_KEY = 'lm_state_v1';
  var CHOSEN_KEY = 'lm_chosen_v1';
  var CHECK_KEY = 'lm_check_v1';

  function $(sel, root) { return (root || document).querySelector(sel); }
  function $all(sel, root) { return Array.prototype.slice.call((root || document).querySelectorAll(sel)); }
  function readJSON(key, fallback) {
    try { var raw = localStorage.getItem(key); return raw ? JSON.parse(raw) : fallback; } catch (e) { return fallback; }
  }
  function writeJSON(key, val) {
    try { localStorage.setItem(key, JSON.stringify(val)); } catch (e) { /* 저장 못 해도 화면은 계속 */ }
  }
  function parseYMD(s) {
    var m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(s || '');
    if (!m) return null;
    var d = new Date(Number(m[1]), Number(m[2]) - 1, Number(m[3]));
    if (d.getFullYear() !== Number(m[1]) || d.getMonth() !== Number(m[2]) - 1 || d.getDate() !== Number(m[3])) return null;
    return d;
  }
  function pad2(n) { return (n < 10 ? '0' : '') + n; }
  function ymd(d) { return d.getFullYear() + '-' + pad2(d.getMonth() + 1) + '-' + pad2(d.getDate()); }
  function ymdCompact(d) { return '' + d.getFullYear() + pad2(d.getMonth() + 1) + pad2(d.getDate()); }
  function addDays(d, n) { var x = new Date(d.getFullYear(), d.getMonth(), d.getDate()); x.setDate(x.getDate() + n); return x; }
  function diffDays(from, to) { // to - from, 날짜 경계 기준
    var a = new Date(from.getFullYear(), from.getMonth(), from.getDate());
    var b = new Date(to.getFullYear(), to.getMonth(), to.getDate());
    return Math.round((b - a) / 86400000);
  }
  var WEEKDAYS = ['일', '월', '화', '수', '목', '금', '토'];
  function fmtShort(d) { return (d.getMonth() + 1) + '월 ' + d.getDate() + '일 (' + WEEKDAYS[d.getDay()] + ')'; }
  function fmtDot(d) { return (d.getMonth() + 1) + '.' + d.getDate() + ' (' + WEEKDAYS[d.getDay()] + ')'; }
  function fmtLong(d) { return d.getFullYear() + '년 ' + (d.getMonth() + 1) + '월 ' + d.getDate() + '일 (' + WEEKDAYS[d.getDay()] + ')'; }

  /* ---------------- 랜딩: 신청서 ---------------- */
  function initHome() {
    var form = $('#order-form');
    if (!form) return;
    form.addEventListener('submit', function (ev) {
      ev.preventDefault();
      var slug = $('#f-region').value;
      var date = $('#f-date').value;
      var roleEl = form.querySelector('input[name="role"]:checked');
      var role = roleEl ? roleEl.value : 'student';
      var err = $('#form-error');
      if (!slug) { if (err) { err.textContent = '동네를 골라 주세요.'; err.hidden = false; } $('#f-region').focus(); return; }
      if (!parseYMD(date)) { if (err) { err.textContent = '졸업식 날짜를 정확히 넣어 주세요.'; err.hidden = false; } $('#f-date').focus(); return; }
      if (err) err.hidden = true;
      writeJSON(STORE_KEY, { region: slug, date: date, role: role });
      window.location.href = BASE + '/r/' + encodeURIComponent(slug) + '/?date=' + encodeURIComponent(date) + '&role=' + encodeURIComponent(role);
    });
  }

  /* ---------------- 동네(지역) 페이지: 준비표 ---------------- */
  function initPlan() {
    var dataEl = document.getElementById('plan-data');
    var slotsWrap = $('#slots');
    if (!slotsWrap) return;
    if (!dataEl) {
      var box = $('#plan-error');
      if (box) { box.textContent = '준비표 자료를 읽지 못했어요. 페이지를 다시 불러와 주세요.'; box.hidden = false; }
      return;
    }
    var DATA;
    try { DATA = JSON.parse(dataEl.textContent); } catch (e) { DATA = null; }
    if (!DATA || !DATA.region) {
      var box2 = $('#plan-error');
      if (box2) { box2.textContent = '준비표 자료가 깨졌어요. 페이지를 다시 불러와 주세요.'; box2.hidden = false; }
      return;
    }
    var region = DATA.region;
    var slots = $all('.slot', slotsWrap);
    var saved = readJSON(STORE_KEY, {});
    var chosen = readJSON(CHOSEN_KEY, {});
    var checked = readJSON(CHECK_KEY, {});
    var params = new URLSearchParams(window.location.search);
    var dateStr = params.get('date') || saved.date || CFG.defaultDate || '2027-02-05';
    var role = params.get('role') || saved.role || 'student';
    if (role !== 'parent') role = 'student';
    if (!parseYMD(dateStr)) dateStr = CFG.defaultDate || '2027-02-05';

    var dateInput = $('#plan-date');
    var roleInputs = $all('input[name="plan-role"]');
    var dateError = $('#date-error');
    var countEl = $('#chosen-count');
    var picksEl = $('#my-picks');
    var headDday = $('#head-dday');
    var headDate = $('#head-date');

    if (dateInput) dateInput.value = dateStr;
    roleInputs.forEach(function (r) { r.checked = (r.value === role); });

    function slotDate(dMinus, grad) { return addDays(grad, -dMinus); }

    function applyDate() {
      var grad = parseYMD(dateInput ? dateInput.value : dateStr);
      if (!grad) {
        if (dateError) { dateError.textContent = '졸업식 날짜를 정확히 넣어 주세요. (예: 2027-02-05)'; dateError.hidden = false; }
        return false;
      }
      if (dateError) dateError.hidden = true;
      dateStr = ymd(grad);
      var today = new Date();
      var n = diffDays(today, grad);
      if (headDday) headDday.textContent = n > 0 ? ('졸업식까지 D-' + n) : (n === 0 ? '오늘이 졸업식입니다' : '졸업식이 ' + (-n) + '일 지났어요');
      if (headDate) headDate.textContent = fmtLong(grad);
      slots.forEach(function (slot) {
        var dm = Number(slot.getAttribute('data-d-minus') || '0');
        var d = slotDate(dm, grad);
        var dd = diffDays(today, d);
        var ddEl = $('.dday', slot);
        var wdEl = $('.when-date', slot);
        if (ddEl) ddEl.textContent = dm === 0 ? 'D-DAY' : (dd > 0 ? 'D-' + dd : (dd === 0 ? '오늘' : 'D+' + (-dd)));
        if (wdEl) wdEl.textContent = fmtDot(d) + (dm === 0 ? ' 졸업식' : '');
        slot.setAttribute('data-iso', ymd(d));
      });
      return true;
    }

    function applyRole() {
      slots.forEach(function (slot) {
        var ord = slot.getAttribute('data-order-' + role);
        if (ord) slot.style.order = ord;
        var note = $('.slot-note', slot);
        if (note) {
          var t = note.getAttribute('data-note-' + role);
          if (t) note.textContent = t;
        }
        var titleEl = $('.slot-title', slot);
        if (titleEl) {
          var tt = titleEl.getAttribute('data-title-' + role);
          if (tt) titleEl.textContent = tt;
        }
      });
    }

    function chosenKey(btn) {
      return [region.slug, btn.getAttribute('data-slot'), btn.getAttribute('data-leaf'), btn.getAttribute('data-entity')].join('|');
    }
    function updateChosenUI() {
      var active = $all('.stamp-btn[aria-pressed="true"]', slotsWrap);
      if (countEl) countEl.textContent = String(active.length);
      if (picksEl) {
        picksEl.innerHTML = '';
        if (!active.length) {
          var em = document.createElement('p');
          em.className = 'small';
          em.style.margin = '0';
          em.textContent = '아직 정한 곳이 없어요. 위 준비표에서 후보를 보고 "정함" 도장을 눌러 보세요.';
          picksEl.appendChild(em);
        } else {
          var ul = document.createElement('ul');
          active.forEach(function (b) {
            var li = document.createElement('li');
            var slotEl = b.closest('.slot');
            var title = slotEl ? ($('h3', slotEl) ? $('h3', slotEl).textContent : '') : '';
            li.textContent = (title ? title + ' — ' : '') + (b.getAttribute('data-entity-name') || '');
            ul.appendChild(li);
          });
          picksEl.appendChild(ul);
        }
      }
    }

    function applyChosen() {
      $all('.stamp-btn', slotsWrap).forEach(function (btn) {
        var key = chosenKey(btn);
        var on = !!chosen[key];
        btn.setAttribute('aria-pressed', on ? 'true' : 'false');
        var lbl = $('.stamp-label', btn);
        if (lbl) lbl.textContent = on ? '찍음' : '정함';
      });
      updateChosenUI();
    }

    function applyChecked() {
      $all('.checklist input[type="checkbox"]', slotsWrap).forEach(function (cb) {
        var key = region.slug + '|' + cb.getAttribute('data-check');
        cb.checked = !!checked[key];
      });
    }

    function saveState() {
      writeJSON(STORE_KEY, { region: region.slug, date: dateStr, role: role });
      var u = new URL(window.location.href);
      u.searchParams.set('date', dateStr);
      u.searchParams.set('role', role);
      try { window.history.replaceState(null, '', u.toString()); } catch (e) { /* noop */ }
    }

    slotsWrap.addEventListener('click', function (ev) {
      var btn = ev.target.closest ? ev.target.closest('.stamp-btn') : null;
      if (!btn) return;
      var key = chosenKey(btn);
      if (chosen[key]) { delete chosen[key]; } else { chosen[key] = btn.getAttribute('data-entity-name') || '1'; }
      writeJSON(CHOSEN_KEY, chosen);
      applyChosen();
    });

    slotsWrap.addEventListener('change', function (ev) {
      var cb = ev.target;
      if (!cb || cb.type !== 'checkbox') return;
      var key = region.slug + '|' + cb.getAttribute('data-check');
      if (cb.checked) checked[key] = true; else delete checked[key];
      writeJSON(CHECK_KEY, checked);
    });

    if (dateInput) dateInput.addEventListener('change', function () { if (applyDate()) { saveState(); } });
    roleInputs.forEach(function (r) {
      r.addEventListener('change', function () { if (r.checked) { role = r.value; applyRole(); saveState(); } });
    });

    /* ---- .ics 캘린더 저장 ---- */
    function icsEscape(s) { return String(s || '').replace(/\\/g, '\\\\').replace(/;/g, '\\;').replace(/,/g, '\\,').replace(/\r?\n/g, '\\n'); }
    function downloadBlob(name, mime, text) {
      var blob = new Blob([text], { type: mime });
      var a = document.createElement('a');
      a.href = URL.createObjectURL(blob);
      a.download = name;
      document.body.appendChild(a); a.click(); a.remove();
      setTimeout(function () { URL.revokeObjectURL(a.href); }, 3000);
    }
    function sortedSlots() {
      return slots.slice().sort(function (a, b) {
        return Number(b.getAttribute('data-d-minus') || '0') - Number(a.getAttribute('data-d-minus') || '0');
      });
    }
    function buildICS() {
      var grad = parseYMD(dateStr);
      if (!grad) return null;
      var lines = ['BEGIN:VCALENDAR', 'VERSION:2.0', 'PRODID:-//교복 마지막 날//졸업식 준비표//KO', 'CALSCALE:GREGORIAN', 'METHOD:PUBLISH', 'X-WR-CALNAME:졸업식 준비표 (' + region.name_ko + ')'];
      sortedSlots().forEach(function (slot) {
        var dm = Number(slot.getAttribute('data-d-minus') || '0');
        var d = slotDate(dm, grad);
        var titleEl = $('h3', slot);
        var title = titleEl ? titleEl.textContent.trim() : '졸업식 준비';
        var noteEl = $('.slot-note', slot);
        var desc = (noteEl ? noteEl.textContent.trim() : '');
        var picks = $all('.stamp-btn[aria-pressed="true"]', slot).map(function (b) { return b.getAttribute('data-entity-name'); });
        if (picks.length) desc += '\n정한 곳: ' + picks.join(', ');
        if (dm === 0) {
          desc += '\n교복 마지막 날. 꽃다발·카메라를 챙기고 가족과의 시간을 확인하세요.';
        }
        desc += '\n데이터: GenRank.com (측정 주 ' + CFG.weekStart + '~' + CFG.weekEnd + ', 출처: GenRank.com)';
        var start = ymdCompact(d) + 'T090000', end = ymdCompact(d) + (dm === 0 ? 'T210000' : 'T093000');
        lines.push('BEGIN:VEVENT');
        lines.push('UID:lm-' + region.slug + '-' + slot.getAttribute('data-slot') + '-' + ymdCompact(d) + '@last-uniform');
        lines.push('DTSTAMP:' + new Date().toISOString().replace(/[-:]/g, '').replace(/\.\d+Z$/, 'Z'));
        lines.push('DTSTART;TZID=Asia/Seoul:' + start);
        lines.push('DTEND;TZID=Asia/Seoul:' + end);
        lines.push('SUMMARY:' + icsEscape((dm === 0 ? '' : '[졸업식 준비] ') + title));
        lines.push('DESCRIPTION:' + icsEscape(desc));
        lines.push('URL:' + (window.location.href.split('?')[0]));
        lines.push('END:VEVENT');
      });
      lines.push('END:VCALENDAR');
      return lines.join('\r\n') + '\r\n';
    }
    var icsBtn = $('#btn-ics');
    if (icsBtn) icsBtn.addEventListener('click', function () {
      var ics = buildICS();
      if (!ics) { if (dateError) { dateError.textContent = '날짜를 먼저 정확히 넣어 주세요.'; dateError.hidden = false; } return; }
      downloadBlob('졸업식-준비표-' + region.slug + '.ics', 'text/calendar;charset=utf-8', ics);
      icsBtn.textContent = '캘린더 파일을 내려받았어요';
      setTimeout(function () { icsBtn.textContent = '.ics 캘린더에 넣기'; }, 2200);
    });

    /* ---- 공유 이미지(1080×1350 PNG) ---- */
    function wrapText(ctx, text, x, y, maxWidth, lineHeight, maxLines) {
      var words = String(text).split(' ');
      var line = '', lines = [];
      for (var i = 0; i < words.length; i++) {
        var test = line ? line + ' ' + words[i] : words[i];
        if (ctx.measureText(test).width > maxWidth && line) { lines.push(line); line = words[i]; }
        else { line = test; }
        if (maxLines && lines.length >= maxLines) break;
      }
      if (line && (!maxLines || lines.length < maxLines)) lines.push(line);
      lines.forEach(function (ln, idx) { ctx.fillText(ln, x, y + idx * lineHeight); });
      return y + lines.length * lineHeight;
    }
    function drawCard() {
      var W = 1080, H = 1350;
      var c = document.createElement('canvas'); c.width = W; c.height = H;
      var ctx = c.getContext('2d');
      ctx.fillStyle = '#f7f2e7'; ctx.fillRect(0, 0, W, H);
      ctx.strokeStyle = '#1b1a17'; ctx.lineWidth = 4; ctx.strokeRect(38, 38, W - 76, H - 76);
      ctx.lineWidth = 1; ctx.strokeRect(50, 50, W - 100, H - 100);
      ctx.fillStyle = '#6f6858'; ctx.font = '500 24px "IBM Plex Mono", monospace';
      ctx.fillText('GRADUATION PREP SHEET · 2027', 84, 104);
      ctx.fillStyle = '#1b1a17'; ctx.font = '900 78px "Noto Serif KR", serif';
      ctx.fillText('교복 마지막 날', 80, 200);
      ctx.font = '700 44px "Noto Serif KR", serif';
      ctx.fillText(region.name_ko + ' 졸업식 준비표', 84, 264);
      var grad = parseYMD(dateStr) || parseYMD('2027-02-05');
      ctx.fillStyle = '#b3261e'; ctx.font = '600 30px "IBM Plex Mono", monospace';
      var today = new Date(); var n = diffDays(today, grad);
      ctx.fillText(fmtLong(grad) + ' · ' + (n > 0 ? 'D-' + n : (n === 0 ? 'D-DAY' : 'D+' + (-n))), 84, 314);
      ctx.strokeStyle = '#1b1a17'; ctx.beginPath(); ctx.moveTo(84, 344); ctx.lineTo(W - 84, 344); ctx.stroke();

      var y = 400;
      sortedSlots().forEach(function (slot) {
        var dm = Number(slot.getAttribute('data-d-minus') || '0');
        var d = slotDate(dm, grad);
        var t = $('h3', slot) ? $('h3', slot).textContent.trim() : '';
        var active = $all('.stamp-btn[aria-pressed="true"]', slot);
        var picks = active.map(function (b) { return b.getAttribute('data-entity-name'); });
        var cand = $('.cand-name', slot) ? $('.cand-name', slot).textContent.trim() : '';
        var colX = 84, bodyX = 330, bodyW = W - 84 - bodyX - 96;
        ctx.fillStyle = '#b3261e'; ctx.font = '600 24px "IBM Plex Mono", monospace';
        ctx.fillText((dm === 0 ? 'D-DAY' : 'D-' + dm) + '  ' + fmtDot(d), colX, y);
        ctx.fillStyle = '#1b1a17'; ctx.font = '700 34px "Noto Serif KR", serif';
        ctx.fillText(t.length > 26 ? t.slice(0, 25) + '…' : t, bodyX, y);
        ctx.fillStyle = '#6f6858'; ctx.font = '400 26px "Noto Sans KR", sans-serif';
        var line = picks.length ? picks.join(', ') : (cand ? '후보: ' + cand : '아직 정하지 않음');
        wrapText(ctx, (picks.length ? '정함 · ' : '') + line, bodyX, y + 42, bodyW, 34, 2);
        // 도장
        if (picks.length) {
          ctx.save(); ctx.translate(W - 108, y + 4); ctx.rotate(-0.1);
          ctx.strokeStyle = '#b3261e'; ctx.lineWidth = 3; ctx.strokeRect(-31, -31, 62, 62);
          ctx.fillStyle = '#b3261e'; ctx.font = '700 24px "Noto Serif KR", serif'; ctx.textAlign = 'center';
          ctx.fillText('정함', 0, 9); ctx.restore(); ctx.textAlign = 'left';
        }
        ctx.strokeStyle = '#c9bfa9'; ctx.lineWidth = 1; ctx.beginPath(); ctx.moveTo(84, y + 112); ctx.lineTo(W - 84, y + 112); ctx.stroke();
        y += 148;
      });
      // 아래 정리
      ctx.strokeStyle = '#1b1a17'; ctx.lineWidth = 2; ctx.beginPath(); ctx.moveTo(84, 1236); ctx.lineTo(W - 84, 1236); ctx.stroke();
      ctx.fillStyle = '#1b1a17'; ctx.font = '600 24px "IBM Plex Mono", monospace';
      ctx.fillText('출처: GenRank.com', 84, 1278);
      ctx.fillStyle = '#6f6858'; ctx.font = '400 20px "IBM Plex Mono", monospace';
      ctx.fillText('측정 주 ' + CFG.weekStart + ' ~ ' + CFG.weekEnd + ' · 방법론 v' + CFG.methodology + ' · AI 답변 언급 횟수 기준, 품질 순위 아님', 84, 1312);
      return c;
    }
    var cardBtn = $('#btn-card');
    if (cardBtn) cardBtn.addEventListener('click', function () {
      var run = function () {
        try {
          var c = drawCard();
          c.toBlob(function (blob) {
            if (!blob) { cardBtn.textContent = '이미지를 만들지 못했어요'; return; }
            var a = document.createElement('a');
            a.href = URL.createObjectURL(blob);
            a.download = '졸업식-준비표-' + region.slug + '.png';
            document.body.appendChild(a); a.click(); a.remove();
            setTimeout(function () { URL.revokeObjectURL(a.href); }, 3000);
            cardBtn.textContent = '준비표 이미지를 저장했어요';
            setTimeout(function () { cardBtn.textContent = '준비표 이미지로 저장'; }, 2200);
          }, 'image/png');
        } catch (e) { cardBtn.textContent = '이미지를 만들지 못했어요'; }
      };
      if (document.fonts && document.fonts.ready) {
        Promise.race([document.fonts.ready, new Promise(function (r) { setTimeout(r, 1200); })]).then(run, run);
      } else { run(); }
    });

    var copyBtn = $('#btn-copy');
    if (copyBtn) copyBtn.addEventListener('click', function () {
      var url = window.location.href;
      var done = function () { copyBtn.textContent = '링크를 복사했어요'; setTimeout(function () { copyBtn.textContent = '이 준비표 링크 복사'; }, 2000); };
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(url).then(done, function () { window.prompt('아래 주소를 복사해 주세요', url); });
      } else { window.prompt('아래 주소를 복사해 주세요', url); }
    });

    /* ---- 처음 켤 때: 저장값 반영 ---- */
    applyRole();
    applyDate();
    applyChosen();
    applyChecked();
    saveState();

    /* ---- 최신 측정 주 확인 (느리거나 실패해도 화면은 그대로) ---- */
    var freshBanner = $('#fresh-banner');
    var freshFail = $('#fresh-fail');
    function checkFresh() {
      if (!window.fetch) return;
      var ctrl = ('AbortController' in window) ? new AbortController() : null;
      var timer = setTimeout(function () { if (ctrl) ctrl.abort(); }, 6000);
      var url = BASE + '/data/meta.json?t=' + Date.now();
      fetch(url, { cache: 'no-store', signal: ctrl ? ctrl.signal : undefined })
        .then(function (r) { if (!r.ok) throw new Error('HTTP ' + r.status); return r.json(); })
        .then(function (meta) {
          clearTimeout(timer);
          if (meta && meta.week_start && meta.week_start !== CFG.weekStart) {
            if (freshBanner) {
              freshBanner.textContent = '새 측정 주(' + meta.week_start + ') 자료가 나왔어요. 이 화면은 ' + CFG.weekStart + ' 기준입니다 — 다음 빌드에서 새 자료로 바뀝니다.';
              freshBanner.hidden = false;
            }
          }
        })
        .catch(function () {
          clearTimeout(timer);
          if (freshFail) freshFail.hidden = false;
        });
    }
    checkFresh();
  }

  document.addEventListener('DOMContentLoaded', function () {
    initHome();
    initPlan();
  });
})();
