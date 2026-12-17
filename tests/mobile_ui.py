"""Exercise the exported Expo app in Chromium, including tab transitions."""

import json
import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from playwright.sync_api import expect, sync_playwright

url = (sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8786").rstrip("/")
out = Path(".cache/field")
out.mkdir(parents=True, exist_ok=True)
zone = ZoneInfo("Asia/Ho_Chi_Minh")
tabs = ["Phiếu cắt", "Sơ đồ", "Tiến độ", "Quét QR"]
with sync_playwright() as pw:
    browser = pw.chromium.launch(channel="chrome")
    page = browser.new_page(
        viewport={"width": 390, "height": 844},
        timezone_id=zone.key,
        color_scheme="light",
        is_mobile=True,
        has_touch=True,
    )
    page.set_default_timeout(20000)
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))

    def fix_clock(hour):
        page.clock.set_fixed_time(datetime(2026, 12, 17, hour, 0, tzinfo=zone))

    def visit(i):
        tab = page.get_by_role("tab", name=tabs[i], exact=True)
        tab.click()
        expect(tab).to_have_attribute("aria-selected", "true")
        assert page.locator('[role="tab"][aria-selected="true"]').count() == 1

    fix_clock(8)
    page.goto(url + "/mobile/", wait_until="domcontentloaded")
    expect(page.get_by_text("Chào buổi sáng, ShipCODE", exact=True)).to_be_visible()
    expect(page.get_by_role("heading", name="SeamNest")).to_be_visible()
    expect(page.get_by_label("ShipCODE", exact=True)).to_be_visible()
    practice = json.loads(Path("mobile/assets/practice.json").read_bytes())
    expect(page.get_by_text(str(practice["n"]), exact=True)).to_be_visible()
    expect(
        page.get_by_text(str(len(practice["placements"])), exact=True)
    ).to_be_visible()

    # Make the top bar collapse even when a tall phone would fit the whole page.
    def check_scroll():
        title = page.get_by_role("heading", name="SeamNest")
        start = title.bounding_box()
        scroller = page.get_by_label("Mở sơ đồ cắt", exact=True).evaluate_handle(
            """node => {
                while (node && !['auto', 'scroll'].includes(getComputedStyle(node).overflowY))
                    node = node.parentElement
                return node
            }"""
        )
        assert scroller.evaluate("s => s.scrollHeight > s.clientHeight + 50")
        scroller.evaluate("s => s.scrollTop = s.scrollHeight")
        page.wait_for_function(
            "el => el.getBoundingClientRect().height < 30",
            arg=title.element_handle(),
        )
        current = title.bounding_box()
        assert 0 <= current["y"] <= 32 and current["height"] < start["height"]
        switch = page.get_by_label("Chế độ sáng", exact=True)
        if not switch.count():
            switch = page.get_by_label("Chế độ tối", exact=True)
        assert current["x"] + current["width"] <= switch.bounding_box()["x"]
        scroller.evaluate("s => s.scrollTop = 0")
        page.wait_for_function(
            "([el, h]) => Math.abs(el.getBoundingClientRect().height - h) < 0.1",
            arg=[title.element_handle(), start["height"]],
        )
        assert abs(title.bounding_box()["y"] - start["y"]) < 1
        scroller.dispose()

    page.set_viewport_size({"width": 390, "height": 590})
    page.wait_for_timeout(150)
    check_scroll()
    for _ in range(2):
        dark = page.evaluate("document.documentElement.style.colorScheme") == "dark"
        page.get_by_label("Chế độ " + ("sáng" if dark else "tối")).click()
        check_scroll()
    page.set_viewport_size({"width": 390, "height": 844})

    for mode, hour, name in [
        ("dark", 12, "trưa"),
        ("light", 16, "chiều"),
        ("dark", 20, "tối"),
    ]:
        if page.evaluate("document.documentElement.style.colorScheme") != mode:
            page.get_by_label("Chế độ " + ("tối" if mode == "dark" else "sáng")).click()
        fix_clock(hour)
        # Set OS preference opposite to the saved override.
        page.emulate_media(color_scheme="light" if mode == "dark" else "dark")
        page.evaluate(
            """mode => {
          const list = document.querySelector('[role="tablist"]')
          window.dock = {differences: [], frames: 0, run: true}
          const bar = getComputedStyle(list.parentElement).backgroundColor
          const pill = getComputedStyle(list.firstElementChild).backgroundColor
          function sample() {
            if (!window.dock.run) return
            const d = document.querySelector('[role="tablist"]')
            if (!d || getComputedStyle(d.parentElement).backgroundColor !== bar ||
                getComputedStyle(d.firstElementChild).backgroundColor !== pill ||
                document.documentElement.style.colorScheme !== mode)
              window.dock.differences.push(window.dock.frames)
            window.dock.frames++
            requestAnimationFrame(sample)
          }
          sample()
        }""",
            mode,
        )
        for i in [1, 2, 3, 0, 2, 1, 3, 0]:
            visit(i)
        page.wait_for_timeout(350)
        result = page.evaluate("() => {window.dock.run=false;return window.dock}")
        assert result["frames"] and not result["differences"], result
        print(mode, result, flush=True)
        message = f"Chào buổi {name}, ShipCODE"
        expect(page.get_by_text(message, exact=True)).to_be_visible()
        page.reload(wait_until="networkidle")
        expect(page.get_by_text(message, exact=True)).to_be_visible()
        assert page.evaluate("document.documentElement.style.colorScheme") == mode
        page.screenshot(path=out / f"welcome-{hour}.png")

    for width in [320, 375, 390, 430, 768]:
        page.set_viewport_size({"width": width, "height": 844})
        page.wait_for_timeout(200)
        assert page.evaluate("document.documentElement.scrollWidth") == width
        box = page.get_by_role("heading", name="SeamNest").bounding_box()
        assert 7 < box["y"] < 36, box
        assert page.get_by_role("heading", name="SeamNest").evaluate(
            "n => n.scrollWidth <= n.clientWidth + 1"
        )

    # Exercise the practice controls in isolated storage, including the last
    # page of the list and undo after restoring the app.
    def press(name):
        page.get_by_label(name, exact=True).click()

    def visible(name):
        expect(page.get_by_label(name, exact=True)).to_be_visible()

    page.set_viewport_size({"width": 390, "height": 844})
    press("Đã cắt bộ 01")
    press("Chi tiết tiến độ")
    visible("Bộ 1 · đã cắt")
    press("Đã cắt")
    expect(page.get_by_label("Xem bộ 2", exact=True)).to_have_count(0)
    press("Chưa cắt")
    visible("Bộ 2 · chưa cắt")
    press("Tất cả")
    press("Trang sau")
    visible("Xem bộ 13")
    press("Trang sau")
    visible(f"Xem bộ {practice['n']}")
    press("Trang trước")
    press("Trang trước")
    press("Đánh dấu bộ 2")
    visible("Bộ 2 · đã cắt")
    press("Xem bộ 2")
    press("Hoàn tác")
    press("Bộ trước")
    visible("Hoàn tác")
    press("Bộ sau")
    press("Đã cắt")
    press("Hoàn tác")
    for control in ["Phóng to", "Thu nhỏ", "Vừa màn hình", "Hiện tất cả"]:
        press(control)
    visit(2)
    press("Báo lỗi")
    field = page.get_by_label("Mô tả lỗi", exact=True)
    field.fill("Kiểm tra đường cắt bộ 01")
    press("Lưu thử")
    visit(0)
    page.reload(wait_until="networkidle")
    expect(page.get_by_text("Kiểm tra đường cắt bộ 01", exact=True)).to_be_visible()
    press("Chi tiết tiến độ")
    press("Báo lỗi")
    field.fill("")
    press("Xóa báo lỗi")
    press("Bộ 1 · đã cắt")
    visit(0)
    visible("Đã cắt bộ 01")
    for control in ["Mở sơ đồ cắt", "Xem toàn bộ sơ đồ", "Xem chi tiết mảnh"]:
        press(control)
        visible("Bộ sau")
        visit(0)
    visit(3)
    link = page.get_by_placeholder("Dán liên kết", exact=True)
    page.evaluate("""() => {
        Object.defineProperty(navigator, 'clipboard', {value: {
            readText: async () => "https://example.invalid/"
        }})
        navigator.mediaDevices.getUserMedia = async () => {
            throw new DOMException("Camera blocked", "NotAllowedError")
        }
    }""")
    press("Mở camera")
    expect(page.get_by_text("Không mở được camera", exact=False)).to_be_visible()
    press("Đóng camera")
    press("Dán")
    expect(link).to_have_value("https://example.invalid/")
    press("Mở phiếu")
    expect(page.get_by_text("Mã không hợp lệ", exact=False).first).to_be_visible()
    press("Xóa")
    expect(link).to_have_value("")
    expect(page.get_by_text("Mã không hợp lệ", exact=False)).to_have_count(0)
    press("Đóng phiếu")
    press("Hủy")
    press("Đóng phiếu")
    press("Đóng phiếu")
    visible("Đã cắt bộ 01")
    print("OK · camera blocked, paste, clear, cancel, restore sample")
    print("OK · header, shortcuts, filters, pagination, undo, zoom, notes, invalid QR")
    assert not errors, errors
    browser.close()
