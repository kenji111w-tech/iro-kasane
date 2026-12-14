#!/usr/bin/env python3
"""きょうの1問（日本時間の日付で 全員同じお題・1日1回）の確かめ（Playwright / python）
使い方: python3 tests/test_daily.py
  D1 お題は 日本時間の日付だけで決まる：むずかしさの設定（かんたん／天才）・端末の時刻帯が ちがっても 同じ。いつも「ふつう」のカード
  D2 1日1回：始めた時点で 使った印（irokasane_daily）・とちゅうで ホームへ もどっても もう始まらない
  D3 かさねた！で 今日の記録（点）が残る・やり直しなし・ホームは 今日の記録だけ・コインと れんぞくは 今まで通り
  D4 前の日の印なら また遊べる・前の記録（irokasane_state）も そのまま読める（れんぞく日数・コイン・むずかしさ）"""
import datetime, functools, http.server, json, os, pathlib, socketserver, sys, threading
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kyuppo_kit_pw as KIT
KIT.install()
from playwright.sync_api import sync_playwright

REPO = pathlib.Path(__file__).resolve().parent.parent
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
errs = []


def page(b, state, tz='Asia/Tokyo', when=None, extra=None):
    ctx = b.new_context(viewport={'width': 390, 'height': 844}, timezone_id=tz, locale='ja-JP')
    js = "localStorage.setItem('irokasane_state', %s);" % json.dumps(json.dumps(state))
    if extra: js += extra
    ctx.add_init_script("if(!sessionStorage.getItem('__s')){" + js + "sessionStorage.setItem('__s','1')}")
    pg = ctx.new_page()
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.on('console', lambda m: m.type == 'error' and not KIT.is_kit_noise(m) and errs.append(m.text))
    if when: pg.clock.set_fixed_time(when)
    pg.goto(URL); pg.wait_for_timeout(300)
    return ctx, pg


def daily(pg):
    return pg.evaluate("JSON.parse(localStorage.getItem('irokasane_daily')||'null')")


def target_at(b, level, tz, when):
    ctx, pg = page(b, {'tutorialSeen': True, 'level': level}, tz, when)
    pg.click('#dailyModeBtn'); pg.wait_for_timeout(200)
    r = pg.evaluate("({cards:__iro.target.cards, rgb:__iro.target.rgb, mode:__iro.mode, date:KyuDaily.jstDate(), local:new Date().getDate(), line:document.getElementById('modeLine').textContent, normal:__iro.LEVELS.normal.cards.map(c=>c.id)})")
    ctx.close()
    return r


def main():
    with sync_playwright() as p:
        b = p.chromium.launch()
        print('[D1] 日本時間の日付で 同じお題（むずかしさ・時刻帯に よらない）')
        t1 = datetime.datetime(2026, 12, 15, 20, 0, tzinfo=datetime.timezone.utc)  # 日本 12/16 05:00・ロサンゼルス 12/15 12:00
        a = target_at(b, 'easy', 'Asia/Tokyo', t1)
        c = target_at(b, 'genius', 'America/Los_Angeles', t1)
        e = target_at(b, 'hard', 'Europe/London', t1 + datetime.timedelta(hours=3))
        d = target_at(b, 'normal', 'Asia/Tokyo', datetime.datetime(2026, 12, 15, 14, 0, tzinfo=datetime.timezone.utc))  # 日本 12/15 23:00
        ok(a['date'] == c['date'] == '2026-12-16' and c['local'] == 15, 'D1 日付は 日本時間（ロサンゼルスでも 12/16）', (a['date'], c['date'], c['local']))
        ok(a['cards'] == c['cards'] == e['cards'] and a['rgb'] == c['rgb'], 'D1 むずかしさ（かんたん／天才／むずかしい）・時刻帯が ちがっても 同じお題', (a['cards'], c['cards'], e['cards']))
        ok(all(x in a['normal'] for x in a['cards']) and len(a['cards']) == 3 and 'ふつう' in a['line'] and 'ふつう' in c['line'], 'D1 いつも「ふつう」（3まい）', (a['cards'], a['line']))
        ok(d['date'] == '2026-12-15' and (d['cards'] != a['cards'] or d['rgb'] != a['rgb']), 'D1 日本時間で 前の日なら 別のお題', (d['cards'], a['cards']))
        ok(a['mode'] == 'daily', 'D1 きょうの1問で 遊んでいる')

        print('[D2〜D3] 1日1回')
        ctx, pg = page(b, {'tutorialSeen': True, 'coins': 2})
        ok('1日1回' in pg.inner_text('#dailyModeBtn'), 'D2 ホームに「1日1回」', pg.inner_text('#dailyModeBtn'))
        today = pg.evaluate("KyuDaily.jstDate()")
        pg.click('#dailyModeBtn'); pg.wait_for_timeout(200)
        d0 = daily(pg)
        ok(d0 and d0['date'] == today and d0['started'] and not d0['done'], 'D2 始めた時点で 使った印', d0)
        pg.click('#backBtn'); pg.wait_for_timeout(200)
        ok('もう あそんだ' in pg.inner_text('#dailyModeBtn'), 'D2 もどると「きょうは もう あそんだ」', pg.inner_text('#dailyModeBtn'))
        pg.click('#dailyModeBtn'); pg.wait_for_timeout(200)
        ok(pg.evaluate("document.getElementById('homeScreen').classList.contains('on') && !document.getElementById('gameScreen').classList.contains('on')") and daily(pg) == d0, 'D2 押しても 始まらない')
        pg.reload(); pg.wait_for_timeout(300)
        pg.click('#dailyModeBtn'); pg.wait_for_timeout(200)
        ok(pg.evaluate("document.getElementById('homeScreen').classList.contains('on')"), 'D2 開き直しても 始まらない')
        # 前の日の印 → 遊べる
        pg.evaluate("localStorage.setItem('irokasane_daily', JSON.stringify({date:'2000-01-01',started:true,done:true,score:5}))")
        pg.reload(); pg.wait_for_timeout(300)
        pg.click('#dailyModeBtn'); pg.wait_for_timeout(200)
        ok(pg.evaluate("__iro.mode") == 'daily' and pg.evaluate("document.getElementById('gameScreen').classList.contains('on')"), 'D4 前の日の印なら また遊べる')
        t = pg.locator('#tray button')
        t.nth(0).click(); t.nth(1).click()
        pg.click('#checkBtn')
        pg.wait_for_selector('#resultScreen.on', timeout=8000); pg.wait_for_timeout(300)
        s = pg.evaluate("__iro.state.history.slice(-1)[0].score")
        d1 = daily(pg)
        ok(d1['done'] and d1['score'] == s and d1['date'] == today, 'D3 今日の記録（done・点）', (d1, s))
        ok(not pg.is_visible('#retryBtn'), 'D3 やり直しは 出ない')
        ok('1日1回' in pg.inner_text('#resExtra') and 'たっせい' in pg.inner_text('#resExtra'), 'D3 結果に 1日1回・たっせい（コイン）', pg.inner_text('#resExtra'))
        st = pg.evaluate("__iro.state")
        ok(st['coins'] == 2 + 3 and st['dailyStreak'] == 1 and st['dailyDoneDate'] == '-'.join(str(int(x)) for x in today.split('-')), 'D3 コイン +3・れんぞく（今まで通り）', (st['coins'], st['dailyStreak'], st['dailyDoneDate']))
        pg.click('#nextBtn'); pg.wait_for_timeout(200)
        ok(('きょうの記録 %d点' % s) in pg.inner_text('#dailyModeBtn'), 'D3 ホームは 今日の記録だけ', pg.inner_text('#dailyModeBtn'))
        pg.click('#dailyModeBtn'); pg.wait_for_timeout(200)
        ok(pg.evaluate("document.getElementById('homeScreen').classList.contains('on')") and daily(pg) == d1 and pg.evaluate("__iro.state.coins") == 5, 'D3 押しても 始まらない・記録と コインは かわらない')
        # ステージの やり直しは 今まで通り
        pg.click('#stageBtn'); pg.wait_for_timeout(200)
        pg.locator('#tray button').nth(0).click(); pg.click('#checkBtn')
        pg.wait_for_selector('#resultScreen.on', timeout=8000); pg.wait_for_timeout(300)
        ok(pg.is_visible('#retryBtn'), 'D3 ステージの結果には やり直し（今まで通り）')
        keys = pg.evaluate("Object.keys(localStorage)")
        ok(all(k.startswith('irokasane_') or k.startswith('kyuppo') for k in keys), 'D3 保存キーは irokasane_ で始まる', keys)
        ctx.close()

        print('[D4] 前の記録')
        jst = datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=9)
        y = jst - datetime.timedelta(days=1)
        old = {'coins': 7, 'dailyDoneDate': '%d-%d-%d' % (y.year, y.month, y.day), 'dailyStreak': 4, 'level': 'genius', 'style': 'elegant',
               'history': [{'ts': 1, 'level': 'genius', 'mode': 'daily', 'score': 70}], 'collection': {}, 'stage': 9, 'tutorialSeen': True}
        ctx, pg = page(b, old)
        ok(pg.inner_text('#coinCount') == '7' and '4日' in pg.inner_text('#streakChip') and 'ステージ 9' in pg.inner_text('#stageBtn'), 'D4 前の記録が 読める（コイン・れんぞく・ステージ）',
           (pg.inner_text('#coinCount'), pg.inner_text('#streakChip')))
        pg.click('#dailyModeBtn'); pg.wait_for_timeout(200)
        pg.locator('#tray button').nth(0).click(); pg.click('#checkBtn')
        pg.wait_for_selector('#resultScreen.on', timeout=8000); pg.wait_for_timeout(300)
        st = pg.evaluate("__iro.state")
        ok(st['dailyStreak'] == 5 and st['coins'] == 10 and st['level'] == 'genius', 'D4 きのうから れんぞく 5日・コイン +3・むずかしさの設定は そのまま', (st['dailyStreak'], st['coins'], st['level']))
        ctx.close()
        b.close()
    ok(not errs, 'ページのエラー 0', errs[:3])
    print('ぜんぶ OK（NG 0）' if not fails else 'NG %d 件' % len(fails))
    sys.exit(1 if fails else 0)

main()
