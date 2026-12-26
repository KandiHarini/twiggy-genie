
import asyncio
from getpass import getpass

from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client


async def main():
    token = getpass("Paste your evaluation token: ")

    headers = {
        "Authorization": f"Bearer {token}"
    }

    try:
        async with streamablehttp_client(
            "http://127.0.0.1:8000/mcp",
            headers=headers
        ) as (read_stream, write_stream, _):
            async with ClientSession(read_stream, write_stream) as session:
                await session.initialize()

                result = await session.list_tools()

                print("\nMCP CONNECTION SUCCESSFUL")
                print("\nREGISTERED TOOLS:")

                for tool in result.tools:
                    print("-", tool.name)

                print("\nTotal tools:", len(result.tools))

    except Exception as error:
        print("\nMCP TEST FAILED")
        print(type(error).__name__, error)


if __name__ == "__main__":
    asyncio.run(main())
