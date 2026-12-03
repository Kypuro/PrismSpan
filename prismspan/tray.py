import logging
import threading

import pystray
from PIL import Image, ImageDraw


def icon_image():
    image = Image.new("RGBA", (64, 64))
    pen = ImageDraw.Draw(image)
    pen.polygon([(31, 4), (59, 48), (38, 39)], fill="#c7b4ff")
    pen.polygon([(31, 4), (38, 39), (5, 50)], fill="#9bf4dc")
    pen.polygon([(5, 50), (38, 39), (59, 48), (31, 59)], fill="#87a5f8")
    return image


def create_tray(open_gallery, rotate, undo, quit_app):
    def action(fn):
        def click(icon, item):
            def run():
                try:
                    message = fn()
                    if message:
                        icon.notify(message, "PrismSpan")
                except Exception as exc:
                    logging.exception("Tray action failed")
                    icon.notify(str(exc), "PrismSpan")
            threading.Thread(target=run, daemon=False).start()
        return click
    return pystray.Icon("PrismSpan", icon_image(), "PrismSpan",
        pystray.Menu(pystray.MenuItem("打开画廊", action(open_gallery), default=True),
                     pystray.MenuItem("换一张精选", action(rotate)),
                     pystray.MenuItem("撤销上次壁纸", action(undo)),
                     pystray.Menu.SEPARATOR, pystray.MenuItem("退出", quit_app)))
