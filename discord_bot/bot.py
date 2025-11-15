import discord
from discord.ext import commands

from config.constants import COMMAND_SYNC_GUILD_ID


def create_bot():
    """Create and configure the Discord bot."""
    intents = discord.Intents.default()
    bot = commands.Bot(command_prefix='!', intents=intents)

    @bot.event
    async def on_ready():
        """Bot startup event. Syncs slash commands to Discord."""
        try:
            guild = discord.Object(id=COMMAND_SYNC_GUILD_ID)
            bot.tree.copy_global_to(guild=guild)
            await bot.tree.sync(guild=guild)
        except Exception as e:
            print(f"Tree sync failed: {e}")
        print(f"{bot.user} is now online!")

    return bot