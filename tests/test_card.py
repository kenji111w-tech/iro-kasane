#!/usr/bin/env python3
"""結果を画像で保存の確かめ（きょうの1問は もとから あるので 画像だけ 足した）。
使い方: python3 tests/test_card.py
  C1 きょうの1問の結果に「画像で保存」：720x960 の PNG（点・★・おだいと あなたの色・キュッポのしるし）・保存（共有が使えないときは ダウンロード）
  C2 ステージの結果にも 同じボタン（まん中に 小さく）
  C3 画像で保存のボタンと 右下の刻印が 重ならない・画面の中（320x568 / 375x667 / 390x844）
写真：/home/claude/ui-refresh/shots/daily-iro-kasane.png（390x844 の結果）・daily-iro-kasane-card.png（画像）"""
import base64, functools, http.server, os, pathlib, socketserver, sys, threading
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kyuppo_kit_pw as KIT
KIT.install()
from playwright.sync_api import sync_playwright

REPO = pathlib.Path(__file__).resolve().parent.parent
OUT = pathlib.Path(os.environ.get('DAILY_SHOTS', '/home/claude/ui-refresh/shots'))
OUT.mkdir(parents=True, exist_ok=True)
SEEN_JS = "localStorage.setItem('irokasane_state', JSON.stringify({tutorialSeen:true}))"
fails = []
def ok(cond, msg, info=''):
    print(('  OK  ' if cond else '  NG  ') + msg + (('  … ' + str(info)) if info and not cond else ''), flush=True)
    if not cond: fails.append(msg)

class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = socketserver.ThreadingTCPServer(('127.0.0.1', 0), functools.partial(Q, directory=str(REPO)))
srv.daemon_threads = True
threading.Thread(target=srv.serve_forever, daemon=True).start()
URL = 'http://127.0.0.1:%d/index.html' % srv.server_address[1]


def play(pg, btn):
    pg.click(btn)
    pg.wait_for_timeout(300)
    if pg.evaluate("document.getElementById('tutorialModal').classList.contains('show')"):
        pg.click('#closeTutorialBtn'); pg.wait_for_timeout(200)
    t = pg.locator('#tray button')
    for i in range(min(2, t.count())):
        t.nth(i).click()
    pg.click('#checkBtn')
    pg.wait_for_selector('#resultScreen.on', timeout=8000)
    pg.wait_for_timeout(400)


def main():
    errs = []
    with sync_playwright() as p:
        b = p.chromium.launch()
        def page(w, h):
            ctx = b.new_context(viewport={'width': w, 'height': h}, device_scale_factor=2, accept_downloads=True)
            ctx.add_init_script(SEEN_JS.join(["if(!sessionStorage.getItem('__s')){", ";sessionStorage.setItem('__s','1')}"]))
            pg = ctx.new_page()
            pg.on('pageerror', lambda e: errs.append(str(e)))
            pg.on('console', lambda m: m.type == 'error' and not KIT.is_kit_noise(m) and errs.append(m.text))
            pg.goto(URL); pg.wait_for_timeout(500)
            return ctx, pg
        ctx, pg = page(390, 844)
        play(pg, '#dailyModeBtn')
        ok(pg.is_visible('#cardBtn'), 'C1 きょうの1問の結果に「画像で保存」')
        info = pg.evaluate("(()=>{const c=__iro.makeCard();const g=c.getContext('2d');const px=g.getImageData(142,856,1,1).data;return {w:c.width,h:c.height,url:c.toDataURL('image/png'),mark:[px[0],px[1],px[2]]}})()")
        open(OUT / 'daily-iro-kasane-card.png', 'wb').write(base64.b64decode(info['url'].split(',')[1]))
        ok(info['w'] == 720 and info['h'] == 960 and len(info['url']) > 20000 and info['mark'][0] > 200 and info['mark'][2] < 120, 'C1 720x960 の PNG（キュッポのしるし入り）', (info['w'], info['h'], info['mark']))
        with pg.expect_download() as dl:
            pg.click('#cardBtn')
        name = dl.value.suggested_filename
        ok(name.startswith('iro-kasane-') and name.endswith('.png'), 'C1 保存（共有が使えないときは ダウンロード）', name)
        pg.screenshot(path=str(OUT / 'daily-iro-kasane.png'))
        ctx.close()
        for w, h in ((320, 568), (375, 667), (390, 844)):
            ctx, pg = page(w, h)
            play(pg, '#stageBtn')
            pg.evaluate("window.scrollTo(0, document.documentElement.scrollHeight)"); pg.wait_for_timeout(200)
            r = pg.evaluate("""(()=>{const R=e=>e.getBoundingClientRect();const s=document.querySelector('.kyb-stamp');const sr=s&&s.getClientRects().length?R(s):null;
              const out=[];const ids=['cardBtn'];
              for(const id of ids){const q=R(document.getElementById(id));
                if(q.right>innerWidth+0.5||q.left<-0.5) out.push(id+':はみ出し');
                if(sr&&!(sr.right<=q.left||sr.left>=q.right||sr.bottom<=q.top||sr.top>=q.bottom)) out.push(id+':刻印');}
              const c=R(document.getElementById('cardBtn'));
              return {out, h:c.height, stamp:!!sr}})()""")
            ok(pg.is_visible('#cardBtn') and r['h'] < 56, 'C2 %dx%d：ステージの結果にも 画像で保存' % (w, h), r)
            ok(not r['out'], 'C3 %dx%d：画像で保存のボタンが 画面の中・刻印と重ならない' % (w, h), r)
            ctx.close()
        b.close()
    ok(not errs, 'ページのエラー 0', errs[:3])
    print('ぜんぶ OK（NG 0）' if not fails else 'NG %d 件' % len(fails))
    sys.exit(1 if fails else 0)

main()
