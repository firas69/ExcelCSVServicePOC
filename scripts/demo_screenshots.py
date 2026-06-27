"""Capture five live Streamlit states using the two synthetic examples/demo CSVs."""
import argparse
from contextlib import contextmanager
from pathlib import Path
import socket
import subprocess
import sys
from tempfile import TemporaryDirectory
import time
from urllib.request import urlopen

from openpyxl import load_workbook
from selenium import webdriver
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait

ROOT = Path(__file__).resolve().parents[1]


@contextmanager
def app_server():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    url = f"http://127.0.0.1:{port}"
    process = subprocess.Popen([sys.executable, "-m", "streamlit", "run", "app.py",
                                "--server.headless=true", "--server.address=127.0.0.1",
                                f"--server.port={port}", "--theme.base=light",
                                "--browser.gatherUsageStats=false"], cwd=ROOT)
    try:
        for _ in range(120):
            if process.poll() is not None:
                raise RuntimeError("Streamlit exited before serving the demo")
            try:
                with urlopen(url + "/_stcore/health", timeout=1):
                    break
            except OSError:
                time.sleep(.5)
        else:
            raise TimeoutError("Streamlit did not become ready")
        yield url
    finally:
        process.terminate()
        process.wait(timeout=30)


def capture(output):
    output.mkdir(parents=True, exist_ok=True)
    options = webdriver.ChromeOptions()
    options.add_argument("--headless=new")
    options.add_argument("--window-size=1440,1100")
    with TemporaryDirectory() as downloads, app_server() as url:
        options.add_experimental_option("prefs", {"download.default_directory": downloads})
        with webdriver.Chrome(options=options) as browser:
            wait = WebDriverWait(browser, 150)
            def find(query):
                return wait.until(lambda d: next((e for e in d.find_elements(By.XPATH, query)
                                                  if e.is_displayed()), False))

            def label(text):
                return find(f"//*[normalize-space(text())='{text}']")

            def center(element):
                browser.execute_script("arguments[0].scrollIntoView({block:'center',behavior:'instant'})", element)

            def click(text):
                element = label(text)
                center(element)
                element.click()
                time.sleep(.6)

            def shot(name):
                time.sleep(.5)
                if not browser.save_screenshot(str(output / (name + ".png"))):
                    raise RuntimeError(f"Could not save {name}")
                print(name, flush=True)

            browser.get(url)
            for index, name in enumerate(("catalog.csv", "supplier.csv")):
                inputs = wait.until(lambda d: d.find_elements(By.CSS_SELECTOR, "input[type=file]"))
                inputs[index].send_keys(str(ROOT / "examples" / "demo" / name))
                time.sleep(1)
            for setting in ("Both files use the same SKU namespace", "I confirm both column mappings",
                            "I confirm tax-exclusive prices on the declared quote unit"):
                click(setting)
            center(label("Current catalog"))
            shot("01-upload")
            click("Run reconciliation")
            click("Blocked supplier row 1")
            conflict = label("The catalog and supplier list different capacities.")
            panel = conflict.find_element(By.XPATH, "ancestor::details[1]")
            center(panel)
            panel.screenshot(str(output / "02-blocked-match.png"))
            click("Blocked supplier row 1")
            center(label("Samsung 990 PRO SSD 1000 GB"))
            shot("03-cross-code-match")
            reason = find("//input[@aria-label='Decision reason']")
            reason.send_keys("Same model and decimal capacity. Confirmed USD 90 per drive.", Keys.TAB)
            time.sleep(1)
            click("Accept")
            wait.until(lambda d: any(e.text.strip()=="1" for e in d.find_elements(By.CSS_SELECTOR,"[data-testid=stMetricValue]")))
            center(label("Approved matches"))
            shot("04-acceptance")
            click("Results and export")
            click("Generate report")
            click("Download current workbook")
            report = wait.until(lambda _: next(Path(downloads).glob("*.xlsx"), None))
            with report.open("rb") as stream:
                book = load_workbook(stream, read_only=True)
                header, row = list(book["Approved Matches"].values)
                record = dict(zip(header, row))
                assert (record["Catalog SKU"], record["Supplier SKU"], record["New cost"],
                        record["New margin %"]) == ("SSD-1TB", "DS-1000", 90, .25)
                book.close()
            # Use the preview's own column chooser to show the priced row in the screenshot.
            grid = find("(//*[@data-testid='stDataFrame' and not(ancestor::details[not(@open)])])[1]")
            center(grid)
            ActionChains(browser).move_to_element(grid).perform()
            def named_control(container, selector, name):
                return wait.until(lambda _: next((element for element in container.find_elements(By.CSS_SELECTOR, selector)
                                                  if element.accessible_name == name), False))

            named_control(grid, "button", "Show/hide columns").send_keys(Keys.ENTER)
            boxes = "[role='checkbox'], input[type='checkbox']"
            select_all = named_control(browser, boxes, "Select all")
            select_all.send_keys(Keys.SPACE)
            if select_all.is_selected() or select_all.get_attribute("aria-checked") == "true":
                select_all.send_keys(Keys.SPACE)
            for column in ("Catalog SKU", "Supplier SKU", "New cost", "Selling price", "New margin %"):
                named_control(browser, boxes, column).send_keys(Keys.SPACE)
            ActionChains(browser).send_keys(Keys.ESCAPE).perform()
            center(grid)
            shot("05-exported-result")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "docs/media")
    capture(parser.parse_args().output)
