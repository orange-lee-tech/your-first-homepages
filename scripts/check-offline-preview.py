"""Open the packaged file from disk and exercise the portfolio with networking disabled."""
from pathlib import Path
from playwright.sync_api import expect, sync_playwright

def assert_chain(site):
    board = site.locator("#timeline-list")
    expect(board.locator(".timeline-row")).to_have_count(3)
    expect(board.locator(".timeline-row.is-rtl")).to_have_count(1)
    expect(board.locator(".timeline-event .event-detail:visible")).to_have_count(0)
    assert board.locator(".timeline-row").first.evaluate(
        "(row) => getComputedStyle(row, '::before').display !== 'none' && "
        "getComputedStyle(row, '::before').height === '2px' && "
        "getComputedStyle(row, '::after').borderRightWidth === '2px'"
    ), "the first year must visibly connect to the second year"
    assert board.locator(".timeline-row").nth(1).evaluate(
        "(row) => getComputedStyle(row, '::after').borderLeftWidth === '2px'"
    ), "the second year must visibly turn and connect to the third year"
    expect(board.locator(".timeline-event .event-node:visible")).to_have_count(18)


with sync_playwright() as playwright:
    browser = playwright.chromium.launch()
    page = browser.new_page(offline=True, viewport={"width": 1440, "height": 900})
    page.set_default_timeout(6000)
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto(Path("preview/homepage-preview.html").resolve().as_uri())
    site = page.frame_locator("iframe")
    expect(site.locator(".portal-card")).to_have_count(4)
    expect(site.locator(".portal-card .cloud-term")).to_have_count(20)
    expect(site.locator("#archive-state")).to_have_count(0)
    assert_chain(site)
    site.locator('[data-section-link="timeline"]').click()
    site.locator("#timeline .archive-shell").screenshot(path="preview/homepage-timeline.png", animations="disabled")
    page.set_viewport_size({"width": 390, "height": 844})
    assert_chain(site)
    page.set_viewport_size({"width": 1440, "height": 900})
    site.locator(".timeline-row").first.locator(".event-node").first.click()
    expect(site.locator("#radar-heading")).to_have_text("2024")
    expect(site.locator(".timeline-event.is-open .event-node")).to_have_attribute("aria-expanded", "true")
    site.locator(".timeline-event.is-open a").click()
    expect(site.locator("#projects-grid article")).to_have_count(8)
    expect(site.locator("#projects-grid .archive-catalog-card")).to_have_count(8)
    site.get_by_role("button", name="研究", exact=True).click()
    expect(site.locator('#projects-grid article:visible')).to_have_count(2)
    site.get_by_role("button", name="工程", exact=True).click()
    expect(site.locator('#projects-grid article:visible').first).to_be_visible()
    expect(site.locator('#projects-grid article:visible:not([data-preview-category="engineering"])')).to_have_count(0)

    site.locator('header a[data-offline-route="/updates.html"]').click()
    expect(site.locator(".media-row")).to_have_count(5)
    originals = site.locator(".offline-sequence:not([aria-hidden]) button")
    expect(originals.locator('img[src^="data:"]')).to_have_count(38)
    originals.first.focus()
    originals.first.press("Enter")
    expect(site.locator("#offline-photo[open]")).to_be_visible()
    assert not errors, errors
    browser.close()
