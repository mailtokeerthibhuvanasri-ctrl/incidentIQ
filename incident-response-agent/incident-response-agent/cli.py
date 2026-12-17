import asyncio
import json
import sys

from memory import BANK, GENERIC, client, handle, remember


async def main():
    args = sys.argv[1:]
    if args[:1] == ["--no-memory"]:
        print(GENERIC)
        return
    hs = client()
    try:
        if args == ["seed"]:
            await hs.acreate_bank(bank_id=BANK, name="Incident Response")
            with open("incidents.json") as f:
                for i in json.load(f):
                    text = ". ".join(f"{k}: {v}" for k, v in i.items())
                    await remember(hs, text, doc_id=i["id"])
                    print("retained", i["id"])
        else:
            print(await handle(hs, " ".join(args)))
    finally:
        await hs.aclose()


asyncio.run(main())
