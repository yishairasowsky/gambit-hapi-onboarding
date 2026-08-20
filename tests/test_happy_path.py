"""
Playwright test — happy path: chat → state → GUI sync.
Requires the app to be running locally on port 5000.
Run with: python -m pytest tests/test_happy_path.py -v
"""
import pytest
from playwright.sync_api import sync_playwright, expect


APP_URL = "http://127.0.0.1:5000"
VALID_TRADE = "Trade Sam Hauser from Boston to Chicago for Isaac Okoro"


def test_happy_path():
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        page.goto(APP_URL)

        # App loads
        expect(page.locator("header")).to_contain_text("NBA Trade Chat")

        # Send a valid trade
        page.locator("#input").fill(VALID_TRADE)
        page.locator("#send-btn").click()

        # Wait for bot response (tool loop takes a few seconds)
        page.wait_for_selector(".message.bot:nth-child(2)", timeout=30000)

        # Verdict badge shows VALID in the right panel
        badge = page.locator("#verdict-badge")
        expect(badge).to_be_visible(timeout=30000)
        expect(badge).to_contain_text("VALID")
        assert "valid" in badge.get_attribute("class")

        # Both teams appear in trade state panel
        trade_panel = page.locator(".trade-panel")
        expect(trade_panel).to_contain_text("BOS")
        expect(trade_panel).to_contain_text("CHI")

        # Tool trace appears in chat
        trace = page.locator(".trace").first
        expect(trace).to_contain_text("set_teams")
        expect(trace).to_contain_text("request_verdict")

        browser.close()


if __name__ == "__main__":
    test_happy_path()
    print("✓ Happy path test passed")
