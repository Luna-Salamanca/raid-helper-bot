import asyncio
import os
from pathlib import Path

import discord

from config.settings import DISCORD_BOT_TOKEN, API_KEY
from discord_bot.bot import create_bot


async def load_cogs(bot):
    """Load all cogs from the commands folder."""
    cog_dir = Path(__file__).parent / 'discord_bot' / 'commands'
    for file in cog_dir.glob('*.py'):
        if file.name != '__init__.py':
            cog_name = file.stem
            try:
                await bot.load_extension(f'discord_bot.commands.{cog_name}')
                print(f"✅ Loaded cog: {cog_name}")
            except Exception as e:
                print(f"❌ Failed to load cog {cog_name}: {e}")


async def main():
    """Main entry point."""
    if not API_KEY:
        print("WARNING: RAID_HELPER_API_KEY is missing; some commands may fail.")
    if not DISCORD_BOT_TOKEN:
        print("❌ Missing DISCORD_BOT_TOKEN env var. Set it before running.")
        return

    bot = create_bot()
    
    @bot.event
    async def on_ready():
        """Load cogs when bot is ready."""
        await load_cogs(bot)
        # Force sync commands to Discord
        try:
            synced = await bot.tree.sync()
            print(f"✅ Synced {len(synced)} command(s) with Discord")
        except Exception as e:
            print(f"❌ Failed to sync commands: {e}")
        print(f"✅ Bot is ready with {len(bot.cogs)} cogs!")

    await bot.start(DISCORD_BOT_TOKEN)


if __name__ == '__main__':
    asyncio.run(main())