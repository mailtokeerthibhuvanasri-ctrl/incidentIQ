import asyncio
import os
import re

from band import Agent
from band.core.simple_adapter import SimpleAdapter

from memory import client, handle


class IncidentAdapter(SimpleAdapter):
    def __init__(self):
        super().__init__()
        self.hs = client()

    async def on_message(self, msg, tools, history, participants_msg,
                         contacts_msg, *, is_session_bootstrap, room_id):
        # drop the leading @mention(s) Band puts in front of the message
        text = re.sub(r"^\s*(@(\[\[[^\]]*\]\]|\S+)\s*)+", "", msg.content)
        try:
            reply = await handle(self.hs, text)
        except Exception as e:
            reply = f"Memory service error: {type(e).__name__}. Please retry."
            print(repr(e))
        await tools.send_message(reply, mentions=[msg.sender_name])


async def main():
    agent = Agent.create(adapter=IncidentAdapter(),
                         agent_id=os.environ["BAND_AGENT_ID"],
                         api_key=os.environ["BAND_API_KEY"])
    await agent.run()


asyncio.run(main())
