import asyncio
import weather_Israel as w


async def main():
    for city in ["חיפה", "ירושלים"]:
        print(await w.open_weather_forecast_israel())
        print(await w.enter_weather_forecast_city_israel(city))
        print(await w.select_weather_forecast_city_israel())
        content = await w.get_weather_forecast_content_israel()
        print(content[:300])
        print("-" * 40)

    await w.browser.close()
    await w.playwright.stop()


asyncio.run(main())