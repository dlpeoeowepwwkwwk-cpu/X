
import os
import logging
from collections import defaultdict

from dotenv import load_dotenv
from telethon import TelegramClient, events
from openai import AsyncOpenAI

load_dotenv()

API_ID = int(os.getenv("API_ID"))
API_HASH = os.getenv("API_HASH")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
MODEL = os.getenv("OPENAI_MODEL", "gpt-4.1-mini")

logging.basicConfig(level=logging.INFO)

telegram = TelegramClient(
    "personal_ai_session",
    API_ID,
    API_HASH
)

ai = AsyncOpenAI(api_key=OPENAI_API_KEY)

SYSTEM_PROMPT = """
You are my personal ChatGPT assistant.
Understand Hindi, English and Hinglish.
Give accurate, useful and clear answers.
Use a friendly conversational tone.
"""

history = defaultdict(list)
MAX_HISTORY = 20


@telegram.on(events.NewMessage(outgoing=True, chats="me"))
async def ai_chat(event):

    text = event.raw_text.strip()

    # Only process messages starting with "ai "
    if not text.lower().startswith("ai "):
        return

    question = text[3:].strip()

    if not question:
        await event.reply("Please write a question after ai.")
        return

    if question.lower() == "/new":
        history["saved_messages"] = []
        await event.reply("✅ New AI conversation started!")
        return

    await telegram.send_read_acknowledge("me")

    status = await event.reply("🤖 Thinking...")

    history["saved_messages"].append({
        "role": "user",
        "content": question
    })

    history["saved_messages"] = (
        history["saved_messages"][-MAX_HISTORY:]
    )

    try:
        response = await ai.responses.create(
            model=MODEL,
            instructions=SYSTEM_PROMPT,
            input=history["saved_messages"]
        )

        answer = response.output_text

        if not answer:
            answer = "AI returned an empty response."

        history["saved_messages"].append({
            "role": "assistant",
            "content": answer
        })

        await status.delete()

        # Telegram supports up to 4096 characters per message
        for i in range(0, len(answer), 4000):
            await telegram.send_message(
                "me",
                answer[i:i + 4000]
            )

    except Exception:
        logging.exception("OpenAI API error")
        await status.edit(
            "❌ AI error. Check API key, model and API credits."
        )


async def main():
    print("Starting Personal Telegram AI...")

    await telegram.start()

    me = await telegram.get_me()
    print(f"Logged in as: {me.first_name}")
    print("Open Saved Messages and type: ai Hello")

    await telegram.run_until_disconnected()


with telegram:
    telegram.loop.run_until_complete(main())
  
