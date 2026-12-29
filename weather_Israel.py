import re
from mcp.server.fastmcp import FastMCP
from playwright.async_api import TimeoutError as PlaywrightTimeout
from playwright.async_api import async_playwright


mcp = FastMCP("weather-Israel")

FORECAST_URL = "https://www.weather2day.co.il/forecast"


playwright = None
browser = None
page = None
current_city = ""


@mcp.tool()
async def open_weather_forecast_israel() -> str:
    """Open the Israeli weather forecast website in a browser.
    Always call this first, before entering a city in Israel."""
    global playwright, browser, page

    if page is None or page.is_closed():
        if playwright is None:
            playwright = await async_playwright().start()
        browser = await playwright.chromium.launch(headless=False)
        page = await browser.new_page()

    await page.goto(FORECAST_URL, wait_until="domcontentloaded")
    return "The forecast page is open. Next, enter a city name."


@mcp.tool()
async def enter_weather_forecast_city_israel(city: str) -> str:
    """Type a city name into the search field of the Israeli forecast page.
    Call this after open_weather_forecast_israel.

    Args:
        city: City name in Hebrew, for example חיפה
    """
    if page is None:
        return "The page is not open. Call open_weather_forecast_israel first."

    global current_city
    current_city = city.strip()
    search_box = page.get_by_role("searchbox", name="מזג האוויר ב")
    await search_box.click()
    await search_box.fill("")
    await search_box.press_sequentially(city, delay=150)
    return f"Typed '{city}'. Next, select the city from the list."

@mcp.tool()
async def select_weather_forecast_city_israel() -> str:
    """Select the city from the suggestions list and open its forecast page.
    Call this after enter_weather_forecast_city_israel."""
    if page is None:
        return "The page is not open. Call open_weather_forecast_israel first."

    options = page.locator("#city_search_forecastautocomplete-list div")
    try:
        await options.first.wait_for(timeout=5000)
        await page.wait_for_timeout(500)

        exact = options.filter(has_text=re.compile(rf"^\s*{re.escape(current_city)}\s*$"))
        choice = exact.first if await exact.count() > 0 else options.first

        name = (await choice.inner_text()).strip()
        await choice.click(timeout=5000)
    except PlaywrightTimeout:
        return "No city was found in the list. Check the spelling in Hebrew and enter the city again."

    return f"Selected '{name}'. Next, read the page content."


@mcp.tool()
async def get_weather_forecast_content_israel() -> str:
    """Read the forecast text from the open city page.
    Call this after select_weather_forecast_city_israel,
    and use the returned text to answer the user's question.
    The hourly forecast covers today only."""
    if page is None:
        return "The page is not open. Call open_weather_forecast_israel first."

    await page.wait_for_timeout(2000)
    await page.wait_for_load_state("domcontentloaded")
    text = await page.locator("body").inner_text()

    # הסרת שורות ריקות ושורות שחוזרות ברצף
    lines = []
    for line in text.splitlines():
        line = line.strip()
        if line and (not lines or line != lines[-1]):
            lines.append(line)

    # הסרת התפריט העליון
    for i, line in enumerate(lines):
        if line.startswith("עמוד הבית"):
            lines = lines[i:]
            break

    # הסרת הקישורים שבתחתית
    if "עקבו אחרינו" in lines:
        lines = lines[:lines.index("עקבו אחרינו")]

    # הסרת הגרף
    if "Chart" in lines and "End of interactive chart." in lines:
        start = lines.index("Chart")
        end = lines.index("End of interactive chart.")
        lines = lines[:start] + lines[end + 1:]

    clean_text = "\n".join(lines)[:6000]
    return (
        f"Page: {await page.title()}\nURL: {page.url}\n"
        "Hourly columns: temperature, rain, humidity, wind speed, wind gusts\n\n"
        f"{clean_text}"
    )


def main():
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()