import asyncio
from host import ChatHost


async def main():
    host = ChatHost()
    try:
        for tool in await host.get_available_tools():
            print(tool["name"])
    finally:
        await host.cleanup()


asyncio.run(main())