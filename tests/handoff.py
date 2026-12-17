"""Check a browser-issued ticket with a separate client and a synthetic camera stream.

Use only against a disposable local API or the team's own deployment.
"""

import base64
import json
import sys
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

out = Path(".cache/field")
out.mkdir(parents=True, exist_ok=True)
url = sys.argv[1].rstrip("/") if len(sys.argv) > 1 else "http://127.0.0.1:8879"
sample = sys.argv[2] if len(sys.argv) > 2 else ""
if sample and (not sample.isdigit() or len(sample) > 6):
    raise ValueError("Use a public sample number")
with sync_playwright() as pw:
    b = pw.chromium.launch(channel="chrome")
    d = b.new_page(viewport={"width": 1400, "height": 980})
    m = b.new_page(
        viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True
    )
    errors = []
    for p in [m, d]:
        p.on("pageerror", lambda e: errors.append(str(e)))
        p.on(
            "response",
            lambda r: (
                print("HTTP", r.status, r.url.split("#")[0][:125], flush=True)
                if r.status >= 400
                else None
            ),
        )
        p.set_default_timeout(65000)

    def tap(n):
        m.get_by_text(n, exact=True).last.click()

    def desktop(n):
        d.get_by_role("button", name=n, exact=True).click()

    def run():
        d.goto(
            url + ("/?sample=" + sample if sample else ""),
            wait_until="domcontentloaded",
        )
        if sample:
            expect(d.locator(".file-select")).to_contain_text(
                sample.zfill(6), timeout=25000
            )
        d.get_by_role("button", name="Giao việc", exact=True).wait_for()
        with d.expect_download() as download:
            d.locator("a.export").click()
        exported = json.loads(download.value.path().read_bytes())["placements"]
        desktop("Giao việc")
        desktop("Tạo mã QR")
        d.get_by_text("Mở phiếu", exact=True).wait_for()
        link = d.get_by_role("link", name="Mở phiếu").get_attribute("href")
        assert link.startswith(url + "/mobile/#ticket=")
        print("ticket", flush=True)
        d.locator("dialog").screenshot(path=str(out / "dialog.png"))
        png = base64.b64encode(d.locator("dialog .qr svg").screenshot()).decode()
        m.goto(url + "/mobile/", wait_until="networkidle")
        m.evaluate(
            """async url=>{
   const img=new Image();img.src=url;await img.decode()
   const canvas=document.createElement("canvas");canvas.width=canvas.height=440
   const ctx=canvas.getContext("2d")
   ctx.imageSmoothingEnabled=false
   const tick=()=>ctx.drawImage(img,0,0,440,440)
   tick();setInterval(tick,120)
   navigator.mediaDevices.getUserMedia=async()=>canvas.captureStream(10)
  }""",
            "data:image/png;base64," + png,
        )
        tap("Quét QR")
        tap("Mở camera")
        expect(m.get_by_text("Đang sản xuất", exact=True)).to_be_visible(timeout=45000)
        expect(m.get_by_text("Thực hành", exact=True)).to_have_count(0)
        expect(m.get_by_text("Đã cắt bộ 01")).to_be_visible()
        print(
            "mobile",
            m.locator("body").inner_text()[:134].replace("\n", " "),
            flush=True,
        )
        method = d.get_by_test_id("ticket-method").inner_text()
        assert method
        expect(m.get_by_text(method, exact=True)).to_have_count(1)
        expect(m.get_by_text("Diện tích thừa", exact=True)).to_have_count(1)
        tap("Đã cắt bộ 01")
        expect(d.get_by_role("dialog")).to_contain_text("1 /", timeout=32000)
        tap("Sơ đồ")
        m.get_by_label("Bộ sau").click()
        expect(m.get_by_text("Hoàn tác", exact=True)).to_be_visible()
        m.get_by_label("Phóng to").click()
        m.wait_for_timeout(800)
        m.screenshot(path=str(out / "zoom.png"))
        # Tap the visible fabric, including a retry if the point falls in a gap.
        flag = m.get_by_label("Báo lỗi mảnh này")
        for x, y in [(105, 130), (171, 245), (97, 392), (252, 190)]:
            m.touchscreen.tap(x, y)
            m.wait_for_timeout(300)
            if flag.is_visible():
                break
        expect(flag).to_be_visible()
        m.screenshot(path=str(out / "picked.png"))
        flag.click()
        expect(m.get_by_label("Bỏ vị trí mảnh")).to_be_visible()
        m.get_by_label("Mô tả lỗi").fill("Mảnh bị lệch khi cắt")
        tap("Gửi báo lỗi")
        expect(d.get_by_role("dialog")).to_contain_text(
            "Mảnh bị lệch khi cắt", timeout=30000
        )
        saved = m.evaluate("JSON.parse(sessionStorage.getItem('sn-current')).sheet")
        assert saved["placements"] == exported
        position = saved["issueAt"]
        item = saved["placements"][position]
        assert position is not None
        desktop("Xem mảnh báo lỗi")
        cut = d.locator(f'.viewer [data-cut="{position}"]')
        expect(cut.locator("polygon,circle")).to_have_attribute("fill", "#d71e31")
        expect(d.locator(".viewer .selected b")).to_have_text(item["piece_id"])
        expect(d.locator(".viewer .selected span")).to_have_text(
            "Bộ " + str(item["set_id"])
        )
        expect(cut).to_be_in_viewport()
        d.screenshot(path=str(out / "reported.png"))
        print("linked to the right copy", position, flush=True)
        desktop("Theo dõi phiếu")
        m.get_by_label("Xem mảnh báo lỗi", exact=True).click()
        expect(m.get_by_text(item["piece_id"], exact=True)).to_be_visible()
        expect(m.get_by_label("Báo lỗi mảnh này")).to_be_visible()
        tap("Tiến độ")
        print("synced", flush=True)
        m.context.set_offline(True)
        m.get_by_label("Bộ 2 · chưa cắt", exact=True).click()
        expect(m.get_by_text("Chưa kết nối", exact=False).first).to_be_visible(
            timeout=10000
        )
        m.context.set_offline(False)
        tap("Thử lại")
        expect(d.get_by_role("dialog")).to_contain_text("2 /", timeout=30000)
        m.reload(wait_until="networkidle")
        expect(m.get_by_text("Mảnh bị lệch khi cắt", exact=True)).to_be_visible()
        assert (
            m.evaluate("JSON.parse(sessionStorage.getItem('sn-current')).sheet.issueAt")
            == position
        )
        print("offline, reload", flush=True)
        tap("Phiếu cắt")
        expect(m.get_by_text("Đã cắt 2 /", exact=False)).to_be_visible()
        m.wait_for_function(
            """() => {
          const img = document.querySelector('[aria-label="ShipCODE"] img');
          return img && img.complete && img.naturalWidth > 0
        }""",
            timeout=15000,
        )
        m.screenshot(path=str(out / "ticket.png"))
        d.on("dialog", lambda dia: dia.accept())
        desktop("Thu hồi phiếu")
        d.locator("dialog").wait_for(state="detached")
        m.get_by_label("Đồng bộ").click()
        expect(m.get_by_text("Phiếu đã hết hạn", exact=False).first).to_be_visible()
        print("revocation", errors, flush=True)
        assert not errors

    try:
        run()
    except:
        print(
            errors,
            m.locator("body").inner_text()[:355],
            d.locator("body").inner_text()[-194:],
            flush=True,
        )
        for p, n in [(d, "web-fail"), (m, "mobile-fail")]:
            p.screenshot(path=str(out / (n + ".png")))
        raise
    finally:
        b.close()
