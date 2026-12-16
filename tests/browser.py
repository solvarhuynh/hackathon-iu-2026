"""Chrome integration checks with isolated history. Run via npm run test:ui."""

import csv
import json
import os
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path
from xml.etree import ElementTree

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
SCREEN = ROOT / ".cache" / "screens"
SCREEN.mkdir(exist_ok=True)


def exercise(url, tmp):
    with sync_playwright() as engine:
        b = engine.chromium.launch(channel="chrome")
        p = b.new_page(viewport={"width": 1440, "height": 980}, accept_downloads=True)
        errors = []
        outside = []
        p.on("pageerror", lambda ex: errors.append(str(ex)))
        p.on(
            "request",
            lambda r: (
                outside.append(r.url)
                if r.url.startswith("http") and not r.url.startswith(url)
                else None
            ),
        )
        p.set_default_timeout(18000)
        p.goto(url)
        btn = lambda name: p.get_by_role("button", name=name, exact=True)
        nav = lambda name: p.locator("nav").get_by_role("button", name=name, exact=True)

        def settle():
            p.locator("a.export").wait_for(timeout=30000)
            p.locator(".progress").wait_for(state="detached", timeout=35000)
            p.locator(".cut").first.wait_for()
            p.wait_for_timeout(600)

        def shot(name):
            expect(p.locator("main .content")).to_have_css("opacity", "1")
            p.screenshot(path=str(SCREEN / (name + ".png")), full_page=True)

        def check_width():
            assert p.locator("body").evaluate(
                "(el)=>el.scrollWidth<=window.innerWidth+1"
            ), p.viewport_size

        settle()

        def check_metrics():
            strip = p.get_by_role("region", name="Chỉ số giác sơ đồ")
            expect(strip.locator("dt")).to_have_text(
                ["Tận dụng vải", "Bộ hoàn chỉnh", "Diện tích thừa", "Thời gian chạy"]
            )
            expect(strip.locator("dd span")).to_have_text(["%", "bộ", "m²", "giây"])
            expect(strip.locator("svg, .badge, .glass")).to_have_count(0)
            grid = strip.locator("dl")
            columns = 2 if p.viewport_size["width"] <= 690 else 4
            assert grid.evaluate(
                """(el, count) => [...el.children].every((node, i, cells) =>
                    i % count === 0 || Math.abs(node.getBoundingClientRect().left -
                    cells[i - 1].getBoundingClientRect().right) < 1
                ) && new Set([...el.children].map(node => node.offsetLeft)).size === count""",
                columns,
            )
            assert grid.evaluate(
                """el => [...el.querySelectorAll('dt, dd')].every(
                    node => node.scrollWidth <= node.clientWidth + 1
                )"""
            )

        def check_shell():
            expect(p.locator(".brand")).to_have_count(1)
            expect(p.locator("header h1")).to_be_visible()
            expect(
                p.locator(
                    "header img, .team, .eyebrow, .status, footer, nav h3, .stat em"
                )
            ).to_have_count(0)
            text = p.locator("body").inner_text()
            for removed in [
                "Máy cục bộ",
                "IT Hackathon 2026",
                "SeamNest · ShipCODE",
                "trên máy này",
            ]:
                assert removed not in text

        check_shell()
        check_metrics()
        shot("desktop")
        p.locator(".switch-theme").click()
        p.reload()
        settle()
        expect(p.locator("html")).to_have_attribute("data-theme", "dark")
        expect(p.locator("html")).to_have_css("background-color", "rgb(9, 9, 9)")
        assert (
            p.locator("html").evaluate(
                "el => getComputedStyle(el).getPropertyValue('--orange').trim()"
            )
            == "#ff862e"
        )
        check_metrics()
        shot("dark-home")
        p.set_viewport_size({"width": 390, "height": 844})
        p.wait_for_timeout(500)
        check_width()
        check_metrics()
        shot("dark-mobile")
        p.set_viewport_size({"width": 1440, "height": 980})
        p.locator(".switch-theme").click()
        expect(p.locator("html")).to_have_attribute("data-theme", "light")
        if p.locator(".all-results").count():
            expect(p.locator(".bar-row")).to_have_count(5)
            p.locator(".all-results").click()
            expect(nav("So sánh")).to_have_attribute("aria-current", "page")
            expect(p.locator(".bar-row").nth(5)).to_be_visible()
            p.locator(".brand").click()
            settle()
        assert p.locator(".cut").count() > 0
        original = p.locator(".cut").count()
        btn("Thu gọn").click()
        p.wait_for_timeout(600)
        btn("Mở rộng").click()
        p.get_by_title("Phóng to", exact=True).click()
        expect(p.locator(".scale")).to_have_text("125%")
        p.get_by_title("Đặt lại khung nhìn").click()
        p.get_by_title("Toàn màn hình", exact=True).click()
        expect(p.locator(".viewer.full")).to_be_visible()
        p.keyboard.press("Escape")
        expect(p.locator(".viewer.full")).to_have_count(0)
        p.locator(".timeline input").fill("2")
        expect(p.locator(".cut")).to_have_count(2)
        p.get_by_title("Phát lại quá trình xếp").click()
        p.wait_for_timeout(250)
        p.get_by_title("Tạm dừng").click()
        assert 2 < p.locator(".cut").count() < original
        p.get_by_title("Hiện toàn bộ").click()
        expect(p.locator(".cut")).to_have_count(original)
        p.get_by_label("Lọc theo bộ").select_option("1")
        p.get_by_label("Lọc theo bộ").select_option("0")
        p.get_by_text("Khe nhỏ nhất", exact=False).first.click()
        expect(p.locator(".board-foot .accent")).to_be_visible()
        p.locator(".board-foot .accent").click()
        p.get_by_placeholder("Nhập đơn giá").fill("85000")
        assert "1.530.000 đ" in p.locator(".benefit").inner_text()
        p.get_by_label("Đơn hàng (bộ)").fill("100")
        assert "0 đ" in p.locator(".benefit").inner_text()
        p.locator(".strategy").select_option("0")
        p.locator(".cut").first.wait_for()
        p.locator(".strategy").select_option("-1")
        settle()
        with p.expect_download() as t:
            p.locator("a.export").click()
        file = tmp / "result.json"
        t.value.save_as(file)
        output = json.loads(file.read_text())
        assert len(output["placements"]) == original
        with p.expect_download() as t:
            p.locator(".vector").click()
        t.value.save_as(tmp / "roll.svg")
        svg = ElementTree.parse(tmp / "roll.svg").getroot()
        assert len(svg[1]) == original and svg.get("width") == "6000mm"
        with p.expect_download() as t:
            btn("CSV").click()
        t.value.save_as(tmp / "table.csv")
        with (tmp / "table.csv").open(encoding="utf-8-sig", newline="") as handle:
            table = list(csv.reader(handle))
        assert len(table) >= 3 and all(len(r) == 6 for r in table)
        assert len(table) == p.locator(".strategy option").count()
        nav("Kiểm tra").click()
        p.locator("main .panel .primary").click()
        expect(p.locator(".hint.success")).to_contain_text("Hợp lệ")
        output["placements"][0]["vertices"].pop()
        (tmp / "bad.json").write_text(json.dumps(output))
        p.locator(".panel input[type=file]").set_input_files(tmp / "bad.json")
        expect(p.locator(".issues button").first).to_contain_text("đỉnh")
        shot("checker")
        nav("Mô hình AI").click()
        expect(p.locator("main")).to_contain_text("XGBoost")
        expect(p.locator(".kv").filter(has_text="Để đạt 90%")).to_contain_text("33 bộ")
        expect(p.get_by_text("Codex", exact=False)).not_to_be_visible()
        starts = p.locator(".benchmark .bar").evaluate_all(
            "bars => bars.map(b => b.getBoundingClientRect().left)"
        )
        assert len(starts) >= 3 and max(starts) - min(starts) < 1
        shot("model")
        p.locator(".methodology summary").click()
        expect(p.get_by_text("Codex", exact=False)).to_be_visible()
        nav("So sánh").click()
        p.locator(".bar-row").first.click()
        expect(nav("Bàn giác sơ đồ")).to_have_attribute("aria-current", "page")
        check_metrics()
        p.get_by_label("Chế độ tối ưu").select_option("quick")
        p.locator('[data-cut="0"] polygon').click()
        btn("Khóa mảnh").click()
        expect(p.locator(".selected").last).to_contain_text("mảnh đã khóa")
        with p.expect_response(
            lambda r: r.url.endswith("/jobs") and r.request.method == "POST"
        ) as task:
            btn("Xếp lại").click()
        assert task.value.status == 202
        settle()
        expect(p.locator(".selected").last).to_contain_text("1 mảnh đã khóa")
        btn("Mở khóa tất cả").click()
        nav("Thư viện rập").click()
        p.get_by_label("Tìm mẫu").fill("000019")
        expect(p.locator(".list button")).to_have_count(1)
        p.get_by_text("Dùng mẫu", exact=False).first.click()
        settle()
        expect(p.locator(".file-select")).to_contain_text("000019")
        p.locator(".switch-theme").click()
        shot("dark")
        p.locator(".switch-theme").click()
        data = {
            "L": 640,
            "W": 350,
            "pieces": [
                {
                    "id": "A",
                    "quantity": 2,
                    "vertices": [[0, 0], [80, 0], [80, 45], [0, 45]],
                },
                {"id": "B", "quantity": 1, "radius": 30},
            ],
        }
        (tmp / "mixed.json").write_text(json.dumps(data))
        with p.expect_response(
            lambda r: r.url.endswith("/jobs") and r.request.method == "POST"
        ) as creation:
            p.get_by_label("Nhập bộ rập").set_input_files(tmp / "mixed.json")
        assert creation.value.status == 202
        settle()
        expect(p.locator(".file-select")).to_contain_text("mixed.json")
        assert p.locator(".cut circle").count() > 0
        p.reload()
        settle()
        expect(p.locator(".file-select")).to_contain_text("mixed.json")
        nav("Lịch sử").click()
        p.locator("tbody tr").first.locator("button.link").click()
        settle()
        assert p.locator(".cut circle").count() > 0
        nav("Lịch sử").click()
        p.locator("tbody tr").first.get_by_title("Xóa lượt chạy").click()
        p.get_by_role("dialog").get_by_text("Xóa lượt chạy", exact=True).click()
        expect(p.locator("tbody")).not_to_contain_text("mixed.json")
        p.locator("tbody tr").last.locator("button.link").click()
        settle()
        for width, height in [
            (1280, 820),
            (1024, 768),
            (768, 1024),
            (430, 932),
            (390, 844),
            (320, 720),
        ]:
            p.set_viewport_size({"width": width, "height": height})
            p.wait_for_timeout(600)
            check_width()
            check_shell()
            check_metrics()
            if width in [390, 1024]:
                shot("width" + str(width))
        for target in [
            "Thư viện rập",
            "So sánh",
            "Mô hình AI",
            "Bàn giác sơ đồ",
            "Kiểm tra",
            "Lịch sử",
            "Tổng quan",
        ]:
            btn("Menu").click()
            nav(target).click()
            p.wait_for_timeout(500)
            check_width()
            check_shell()
        p.set_viewport_size({"width": 1440, "height": 980})
        p.get_by_label("Chế độ tối ưu").select_option("viewer")
        btn("Tối ưu").click()
        settle()
        expect(p.locator(".strategy")).to_contain_text("Góc vuông")
        assert 0 < p.locator(".cut").count() <= 400
        expect(btn("Chép đầu vào")).to_be_visible()
        p.set_viewport_size({"width": 320, "height": 720})
        p.wait_for_timeout(450)
        check_width()
        assert not errors, errors
        assert not outside, outside
        b.close()
        print(
            "OK · 7 pages, 6 responsive widths, dark mode, playback, lock, library, import, export, validation, history, no remote requests"
        )


def main():
    with tempfile.TemporaryDirectory() as name:
        with socket.socket() as connection:
            connection.bind(("127.0.0.1", 0))
            port = connection.getsockname()[1]
        url = f"http://127.0.0.1:{port}"
        tmp = Path(name)
        proc = subprocess.Popen(
            [
                sys.executable,
                "-m",
                "uvicorn",
                "engine.api:app",
                "--host",
                "127.0.0.1",
                "--port",
                str(port),
                "--no-access-log",
            ],
            cwd=ROOT,
            env={**os.environ, "SEAMNEST_HISTORY": str(tmp / "history")},
        )
        try:
            for _ in range(100):
                try:
                    with urllib.request.urlopen(url + "/api/info", timeout=2) as resp:
                        if resp.status == 200:
                            break
                except OSError:
                    time.sleep(0.1)
            exercise(url, tmp)
        finally:
            proc.terminate()
            try:
                proc.wait(8)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()


if __name__ == "__main__":
    main()
