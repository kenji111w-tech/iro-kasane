"""キュッポ工房キットを テストで あつかう部品（Playwright・sync / async 両方）。
各ゲームの tests/ に同じものを置き、テストの共通部品から `import kyuppo_kit_pw; kyuppo_kit_pw.install()` する。

- 環境変数 KYUPPO_KIT=local（ふだん）: https://kenji111w-tech.github.io/kit/ への読みこみを、
  手元の kenji111w-tech.github.io/kit/ のファイルで返す（ネットにつながなくても、公開前でも同じ結果）。
- KYUPPO_KIT=off: キットの読みこみを失敗させる（オフライン・読みこみ失敗のときもゲームが動くかの確かめ）。
  そのとき出る「Failed to load resource」のコンソールエラー（キットの URL のものだけ）は数えない。
"""
import os
import pathlib

PREFIX = "https://kenji111w-tech.github.io/kit/"
PATTERN = PREFIX + "**"
MODE = os.environ.get("KYUPPO_KIT", "local").strip().lower() or "local"


def _find_kit_dir():
    env = os.environ.get("KYUPPO_KIT_DIR")
    if env and pathlib.Path(env).is_dir():
        return pathlib.Path(env)
    here = pathlib.Path(__file__).resolve()
    for p in here.parents:
        c = p / "kenji111w-tech.github.io" / "kit"
        if (c / "kyuppo-brand.js").exists():
            return c
    return None


KIT_DIR = _find_kit_dir()
if MODE != "off" and KIT_DIR is None:
    print("  (キットのフォルダが見つからないので KYUPPO_KIT=off として動かします)")
    MODE = "off"


def _local_path(url):
    name = url[len(PREFIX):].split("?")[0].split("#")[0]
    p = (KIT_DIR / name).resolve() if KIT_DIR else None
    if p and KIT_DIR and str(p).startswith(str(KIT_DIR.resolve())) and p.is_file():
        return p
    return None


def _sync_handler(route):
    if MODE == "off":
        route.abort()
        return
    p = _local_path(route.request.url)
    if p:
        route.fulfill(path=str(p))
    else:
        route.fulfill(status=404, body="not found")


async def _async_handler(route):
    if MODE == "off":
        await route.abort()
        return
    p = _local_path(route.request.url)
    if p:
        await route.fulfill(path=str(p))
    else:
        await route.fulfill(status=404, body="not found")


def is_kit_noise(msg):
    """キットを読めなかったときのコンソールエラーか（KYUPPO_KIT=off のときだけ数えない）"""
    if MODE != "off":
        return False
    try:
        url = (msg.location or {}).get("url", "")
    except Exception:
        url = ""
    return url.startswith(PREFIX)


_installed = False


def install():
    global _installed
    if _installed:
        return
    _installed = True
    try:
        from playwright.sync_api import Browser as SB, Page as SP
        o_ctx, o_page, o_on = SB.new_context, SB.new_page, SP.on

        def new_context(self, *a, **k):
            ctx = o_ctx(self, *a, **k)
            ctx.route(PATTERN, _sync_handler)
            return ctx

        def new_page(self, *a, **k):
            pg = o_page(self, *a, **k)
            pg.route(PATTERN, _sync_handler)
            return pg

        def on(self, event, f):
            if event == "console":
                g = lambda m: None if is_kit_noise(m) else f(m)
                return o_on(self, event, g)
            return o_on(self, event, f)

        SB.new_context, SB.new_page, SP.on = new_context, new_page, on
    except ImportError:
        pass
    try:
        from playwright.async_api import Browser as AB, Page as AP
        a_ctx, a_page, a_on = AB.new_context, AB.new_page, AP.on

        async def anew_context(self, *a, **k):
            ctx = await a_ctx(self, *a, **k)
            await ctx.route(PATTERN, _async_handler)
            return ctx

        async def anew_page(self, *a, **k):
            pg = await a_page(self, *a, **k)
            await pg.route(PATTERN, _async_handler)
            return pg

        def aon(self, event, f):
            if event == "console":
                g = lambda m: None if is_kit_noise(m) else f(m)
                return a_on(self, event, g)
            return a_on(self, event, f)

        AB.new_context, AB.new_page, AP.on = anew_context, anew_page, aon
    except ImportError:
        pass
