import discord
import asyncio
import json
import os
from datetime import datetime, date
from pathlib import Path

TOKEN = os.environ["DISCORD_TOKEN"]
CHANNEL_ID = int(os.environ["CHANNEL_ID"])
CHECK_TIME = os.environ.get("CHECK_TIME", "08:00")  # HH:MM

BIRTHDAYS_FILE = Path("birthdays.json")
SENT_FILE = Path("data/last_sent.json")


def load_birthdays() -> list[dict]:
    if not BIRTHDAYS_FILE.exists():
        return []
    with open(BIRTHDAYS_FILE) as f:
        return json.load(f)


def already_sent_today(name: str) -> bool:
    if not SENT_FILE.exists():
        return False
    with open(SENT_FILE) as f:
        data = json.load(f)
    return data.get(name) == date.today().isoformat()


def mark_sent(name: str):
    SENT_FILE.parent.mkdir(exist_ok=True)
    data = {}
    if SENT_FILE.exists():
        with open(SENT_FILE) as f:
            data = json.load(f)
    data[name] = date.today().isoformat()
    with open(SENT_FILE, "w") as f:
        json.dump(data, f)


def todays_birthdays() -> list[dict]:
    today = date.today().strftime("%m-%d")
    return [b for b in load_birthdays() if b["date"] == today]


class BirthdayBot(discord.Client):
    def __init__(self):
        intents = discord.Intents.default()
        super().__init__(intents=intents)
        self.tree = discord.app_commands.CommandTree(self)

    async def setup_hook(self):
        self.loop.create_task(self.birthday_loop())

    async def on_ready(self):
        print(f"Bot online: {self.user}")
        # Beim Start prüfen ob heute ein Geburtstag ist (restart-proof)
        await self.check_and_send()

    async def birthday_loop(self):
        await self.wait_until_ready()
        while not self.is_closed():
            now = datetime.now()
            target_h, target_m = map(int, CHECK_TIME.split(":"))
            target = now.replace(hour=target_h, minute=target_m, second=0, microsecond=0)
            if now >= target:
                # Nächsten Tag warten
                seconds = (target.replace(day=target.day + 1) - now).total_seconds()
            else:
                seconds = (target - now).total_seconds()
            await asyncio.sleep(seconds)
            await self.check_and_send()

    async def check_and_send(self):
        channel = self.get_channel(CHANNEL_ID)
        if not channel:
            print(f"Channel {CHANNEL_ID} nicht gefunden")
            return
        for birthday in todays_birthdays():
            if already_sent_today(birthday["name"]):
                continue
            embed = discord.Embed(
                title="🎂 Geburtstag!",
                description=f"Heute hat **{birthday['name']}** Geburtstag! 🎉",
                color=discord.Color.gold(),
            )
            embed.set_footer(text=f"Feiert ordentlich! 🥳")
            await channel.send(embed=embed)
            mark_sent(birthday["name"])
            print(f"Geburtstag gesendet: {birthday['name']}")


client = BirthdayBot()
client.run(TOKEN)
