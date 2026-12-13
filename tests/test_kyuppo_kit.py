#!/usr/bin/env python3
"""キュッポ工房キットの組み込みの確かめ（帯・刻印・?tutorial=1・キュッポの一言・キットが読めないとき）。
使い方: python3 tests/test_kyuppo_kit.py   （サーバーは自分で立てる。キットは手元の kenji111w-tech.github.io/kit を使う）
写真: ../brand/shots/kit_<名前>.png（そのフォルダがあるときだけ）"""
import functools, http.server, os, pathlib, socketserver, sys, threading
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kyuppo_kit_pw as KIT
from playwright.sync_api import sync_playwright

# ---- ゲームごとの設定 ----
GAME_ID = 'iro-kasane'
SHOT = 'iro-kasane'
SERVE_UP = 1
PAGE = ''
SLOT_SEL = '#other-games-slot'
SIZES = [(390, 844), (360, 640), (320, 568)]
SEEN_JS = "localStorage.setItem('irokasane_state', JSON.stringify({tutorialSeen:true}))"
TUT_OPEN_JS = "document.getElementById('tutorialModal').classList.contains('show')"
PLAYING_JS = "document.getElementById('gameScreen').classList.contains('on')"
PRE = None
def START(pg):
    pg.click('#stageBtn')
def RESULT(pg):
    pg.click('#stageBtn')
    pg.wait_for_timeout(300)
    btns = pg.locator('#tray button')
    for i in range(min(2, btns.count())):
        btns.nth(i).click()
    pg.click('#checkBtn')
    pg.wait_for_selector('#resultScreen.on', timeout=8000)
# --------------------------

REPO = pathlib.Path(__file__).resolve().parent.parent
SERVE = REPO.parents[SERVE_UP - 1] if SERVE_UP else REPO
URLPATH = str(REPO.relative_to(SERVE)).replace(os.sep, '/') + '/' if SERVE_UP else ''
SHOTS = None
for p in REPO.parents:
    if (p / 'brand' / 'shots').is_dir():
        SHOTS = p / 'brand' / 'shots'; break

fails = []
def ok(cond, msg, info=''):
    print(('  OK  ' if cond else '  NG  ') + msg + (('  … ' + str(info)) if info and not cond else ''), flush=True)
    if not cond: fails.append(msg)

class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
    def end_headers(self):
        self.send_header('Cache-Control', 'no-store'); super().end_headers()
srv = socketserver.ThreadingTCPServer(('127.0.0.1', 0), functools.partial(Q, directory=str(SERVE)))
srv.daemon_threads = True
threading.Thread(target=srv.serve_forever, daemon=True).start()
BASE = 'http://127.0.0.1:%d/%s' % (srv.server_address[1], URLPATH)
PORTAL = 'https://kenji111w-tech.github.io/'

OVERLAP_JS = '''() => {
  const bar = document.querySelector('.kyb-bar'); if (!bar) return ['帯なし'];
  const r = bar.getBoundingClientRect(), bad = [];
  if (r.left < -0.5 || r.right > innerWidth + 0.5) bad.push('帯が画面からはみ出す');
  document.querySelectorAll('button,a,input,select,[role=button],canvas,h1,h2').forEach(e => {
    if (bar.contains(e) || e.contains(bar)) return;
    const q = e.getBoundingClientRect(); if (!q.width || !q.height) return;
    const s = getComputedStyle(e); if (s.visibility === 'hidden' || s.display === 'none') return;
    if (q.left < r.right - 1 && q.right > r.left + 1 && q.top < r.bottom - 1 && q.bottom > r.top + 1) bad.push(e.id || e.className || e.tagName);
  });
  const sw = document.documentElement.scrollWidth; if (sw > innerWidth + 0.5) bad.push('横スクロール ' + sw);
  return bad;
}'''


def kit_route(ctx, mode):
    """mode: 'local'（手元のキット）/ 'off'（読めない）。あとで足した route が先に効く"""
    if mode == 'off':
        ctx.route(KIT.PATTERN, lambda r: r.abort())
    else:
        ctx.route(KIT.PATTERN, KIT._sync_handler)


def open_page(b, mode, query='', w=390, h=844, seen=True, mobile=True):
    ctx = b.new_context(viewport={'width': w, 'height': h}, device_scale_factor=2 if SHOTS else 1,
                        has_touch=mobile, is_mobile=mobile, locale='ja-JP', timezone_id='Asia/Tokyo')
    kit_route(ctx, mode)
    if seen and SEEN_JS:
        ctx.add_init_script("try{ if(!sessionStorage.getItem('__kseed')){ " + SEEN_JS + " ; sessionStorage.setItem('__kseed','1'); } }catch(e){}")
    pg = ctx.new_page()
    errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    def con(m):
        if m.type != 'error': return
        url = (m.location or {}).get('url', '')
        if mode == 'off' and url.startswith(KIT.PREFIX): return  # キットを読めなかったこと自体は数えない
        errs.append(m.text)
    pg.on('console', con)
    pg.goto(BASE + PAGE + query, wait_until='load')
    pg.wait_for_timeout(700)
    return ctx, pg, errs


H1_JS = "(()=>{const h=document.querySelector('h1');return h?[Math.round(h.getBoundingClientRect().width),Math.round(h.getBoundingClientRect().height)]:null})()"

with sync_playwright() as p:
    b = p.chromium.launch()
    h1_off = {}
    for (w, h) in SIZES:
        ctx, pg, errs = open_page(b, 'off', w=w, h=h)
        if PRE: PRE(pg)
        h1_off[(w, h)] = pg.evaluate(H1_JS)
        ctx.close()
    print('[%s] キットあり（手元の kit）' % GAME_ID)
    for (w, h) in SIZES:
        ctx, pg, errs = open_page(b, 'local', w=w, h=h)
        tag = '%dx%d' % (w, h)
        if PRE: PRE(pg)
        ok(pg.locator(SLOT_SEL + ' .kyb-bar').count() == 1, tag + ' 空き場所に帯が入る（' + SLOT_SEL + '）')
        ok(pg.locator('.kyb-top').count() == 0, tag + ' 上に固定の帯は出さない（空き場所を使う）')
        href = pg.get_attribute('a.kyb-other', 'href') if pg.locator('a.kyb-other').count() else None
        ok(href == PORTAL + '?from=' + GAME_ID, tag + ' 「ほかのゲーム」→ 一覧?from=' + GAME_ID, href)
        ok(pg.is_visible('a.kyb-other'), tag + ' 「ほかのゲーム」ボタンが見える')
        bb = pg.locator('a.kyb-other').bounding_box()
        ok(bb and bb['height'] >= 30 and bb['width'] >= 80, tag + ' ボタンが押しやすい大きさ', bb)
        h1 = pg.evaluate(H1_JS)
        ok(h1 == h1_off[(w, h)], tag + ' 帯を入れても タイトルの大きさが変わらない', (h1, h1_off[(w, h)]))
        bad = pg.evaluate(OVERLAP_JS)
        ok(not bad, tag + ' 帯がほかのボタン・文字に重ならない／はみ出さない', bad)
        ok(pg.evaluate("(()=>{const s=document.querySelector('.kyb-stamp');return !!s&&getComputedStyle(s).opacity!=='0'})()"), tag + ' 右下の刻印が出る（スタート画面）')
        if (w, h) == SIZES[0] and SHOTS:
            pg.screenshot(path=str(SHOTS / ('kit_%s.png' % SHOT)))
        ok(not errs, tag + ' エラー 0', errs)
        if (w, h) == SIZES[0]:
            START(pg)
            pg.wait_for_timeout(900)
            ok(pg.evaluate("document.querySelector('.kyb-stamp').classList.contains('kyb-hide')"), 'ゲーム中は右下の刻印を隠す')
            ok(pg.evaluate("(()=>{const e=document.querySelector('" + SLOT_SEL + "');return !e||!e.getClientRects().length})()"), 'ゲーム中は帯を出さない')
            ok(not errs, 'ゲームを始めても エラー 0', errs)
        ctx.close()

    # 結果画面でキュッポの一言（RESULT があるゲームだけ）
    if globals().get('RESULT'):
        for mode in ('local', 'off'):
            ctx, pg, errs = open_page(b, mode)
            if PRE: PRE(pg)
            RESULT(pg)
            if mode == 'local':
                pg.wait_for_selector('.kyb-say.kyb-show', timeout=8000)
                print('      キュッポ（結果）：「%s」' % pg.locator('.kyb-say').inner_text())
                ok(True, '結果画面で キュッポの一言')
            ok(not errs, '結果まで エラー 0（キット%s）' % ('あり' if mode == 'local' else 'なし'), errs)
            ctx.close()

    # ?tutorial=1（遊び方を見たことがある人でも、最初にお手本／遊び方が出る）
    ctx, pg, errs = open_page(b, 'local', query='?tutorial=1')
    pg.wait_for_timeout(500)
    ok(pg.evaluate(TUT_OPEN_JS), '?tutorial=1 → 最初に お手本／遊び方が出る')
    ok(pg.locator('.kyb-say.kyb-show').count() == 1, '?tutorial=1 → キュッポの一言が出る', pg.locator('.kyb-say').inner_text() if pg.locator('.kyb-say').count() else '')
    if pg.locator('.kyb-say').count(): print('      キュッポ：「%s」' % pg.locator('.kyb-say').inner_text())
    if SHOTS:
        pg.screenshot(path=str(SHOTS / ('kit_%s_tutorial.png' % SHOT)))
    ok(not errs, '?tutorial=1 エラー 0', errs)
    ctx.close()
    ctx, pg, errs = open_page(b, 'local')
    ok(not pg.evaluate(TUT_OPEN_JS), '?tutorial=1 が無く、見たことがあるときは お手本を出さない')
    ctx.close()

    print('[%s] キットが読めないとき（オフライン・読みこみ失敗）' % GAME_ID)
    ctx, pg, errs = open_page(b, 'off')
    ok(pg.locator('.kyb-bar,.kyb-stamp').count() == 0, '帯・刻印は出ない（何も壊れない）')
    ok(pg.evaluate("(()=>{const e=document.querySelector('" + SLOT_SEL + "');return !!e&&e.getBoundingClientRect().height<1})()"), '空き場所は高さ0（すき間が空かない）')
    if PRE: PRE(pg)
    START(pg)
    pg.wait_for_timeout(900)
    ok(pg.evaluate(PLAYING_JS), 'キットなしでも ゲームを始められる')
    ok(not errs, 'キットなし エラー 0', errs)
    ctx.close()
    ctx, pg, errs = open_page(b, 'off', query='?tutorial=1')
    pg.wait_for_timeout(500)
    ok(pg.evaluate(TUT_OPEN_JS), 'キットなしでも ?tutorial=1 で お手本／遊び方が出る')
    ok(not errs, 'キットなし ?tutorial=1 エラー 0', errs)
    ctx.close()
    b.close()

print('\n%s（NG %d）' % ('ぜんぶ OK' if not fails else 'NG あり', len(fails)))
sys.exit(1 if fails else 0)
