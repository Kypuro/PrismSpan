"""Read-only native window + real monitor smoke. Run: python -m tools.smoke_windows"""
import argparse
import json
import tempfile
import time
from pathlib import Path
from urllib.request import urlopen

from prismspan.processor import snapshot
from prismspan.server import App, start_server
from prismspan.topology import Desktop, enable_physical_pixels


class ReadOnlyDesktop(Desktop):
    def set_wallpaper(self, *args):
        raise AssertionError("This smoke check must never write to the desktop")

    set_position = set_wallpaper


def smoke(capture=None):
    enable_physical_pixels()
    import webview
    from webview.platforms import winforms
    with ReadOnlyDesktop() as d:
        previous = snapshot(d, d.monitors())
    with tempfile.TemporaryDirectory(prefix="prismspan-smoke-") as root:
        app = App(root, Path(__file__).resolve().parents[2]/"wallpapers_hd"/"raw", ReadOnlyDesktop)
        server, url = start_server(app)
        try:
            with urlopen(url+"/api/topology") as r:
                top = json.load(r)
            print("HTTP:",url,"physical canvas:",{k:top[k] for k in ("left","top","width","height")})
            print("Monitor RECTs:",[[m[k] for k in ("left","top","right","bottom")] for m in top["monitors"]])
            window = webview.create_window("PrismSpan smoke",url,width=1240,height=860,focus=False)
            errors=[]

            def inspect():
                try:
                    assert window.events.loaded.wait(18), "WebView2 did not load"
                    # ExecuteScriptAsync runs on the WebView UI thread, without relaxing page CSP.
                    from System import Func, String
                    from System.Threading.Tasks import Task
                    control=window.native.webview
                    def completed(task):
                        until=time.monotonic()+10
                        while not task.IsCompleted:
                            if time.monotonic()>until:
                                raise TimeoutError("WebView2 script/capture callback timed out")
                            time.sleep(.02)
                        return task
                    def js(code):
                        task=control.Invoke(Func[Task[String]](lambda:control.ExecuteScriptAsync(code)))
                        return json.loads(completed(task).Result)
                    def wait(code):
                        until=time.monotonic()+15
                        while not js(code):
                            if time.monotonic()>until:
                                raise AssertionError(code)
                            time.sleep(.1)
                    wait("document.querySelectorAll('.tile').length >= 6 && [...document.querySelectorAll('.monitor img,.art img')].every(i=>i.complete && i.naturalWidth>0)")
                    assert js("document.querySelectorAll('.monitor').length")==len(top["monitors"])
                    assert js("document.documentElement.scrollWidth<=innerWidth")
                    print("Renderer:",winforms.renderer,"tiles:",js("document.querySelectorAll('.tile').length"),
                          "stage:",js("document.querySelector('#stage').getBoundingClientRect().toJSON()"))
                    if capture:
                        from Microsoft.Web.WebView2.Core import CoreWebView2CapturePreviewImageFormat as Format
                        from System.IO import File
                        with File.Create(str(Path(capture).resolve())) as stream:
                            completed(control.Invoke(Func[Task](lambda:control.CoreWebView2.CapturePreviewAsync(Format.Png,stream)))).Wait()
                    js("document.querySelector('#favorite').click()")
                    wait("document.querySelector('#favorite').getAttribute('aria-pressed')==='true'")
                    js("document.querySelector('[data-view=favorites]').click()")
                    wait("document.querySelectorAll('.tile').length===1")
                    js("document.querySelector('#settings').click()")
                    wait("document.querySelector('dialog').open")
                    js("document.querySelector('#drawer-close').click()")
                    print("Favorite, view switching and settings drawer: OK")
                except BaseException as exc:
                    errors.append(exc)
                finally:
                    window.destroy()
            webview.start(inspect,gui="edgechromium")
            if errors:
                raise errors[0]
        finally:
            server.shutdown()
            server.server_close()
    with ReadOnlyDesktop() as d:
        assert snapshot(d,d.monitors())==previous, "Desktop changed externally during smoke"
    print("Desktop paths and position: unchanged")


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--capture",help="Optional PNG of the rendered gallery")
    smoke(parser.parse_args().capture)
