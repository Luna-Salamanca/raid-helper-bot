import discord
from discord.ui import View, button, Button


class PagedSummary(View):
    """Pagination view for event summary with first/prev/next/last buttons."""
    
    def __init__(self, embeds: list[discord.Embed]):
        super().__init__(timeout=180)
        self.embeds = embeds
        self.index = 0
        self.message = None

    async def on_timeout(self):
        """Delete the message when the view times out."""
        if self.message:
            try:
                await self.message.delete()
            except discord.NotFound:
                pass  # Message already deleted
            except Exception as e:
                print(f"Failed to delete message: {e}")

    async def _update(self, interaction: discord.Interaction):
        await interaction.response.edit_message(embed=self.embeds[self.index], view=self)

    @button(label="⏮️", style=discord.ButtonStyle.secondary)
    async def first(self, interaction: discord.Interaction, _: Button):
        self.index = 0
        await self._update(interaction)

    @button(label="◀️", style=discord.ButtonStyle.secondary)
    async def prev(self, interaction: discord.Interaction, _: Button):
        self.index = (self.index - 1) % len(self.embeds)
        await self._update(interaction)

    @button(label="▶️", style=discord.ButtonStyle.secondary)
    async def next(self, interaction: discord.Interaction, _: Button):
        self.index = (self.index + 1) % len(self.embeds)
        await self._update(interaction)

    @button(label="⏭️", style=discord.ButtonStyle.secondary)
    async def last(self, interaction: discord.Interaction, _: Button):
        self.index = len(self.embeds) - 1
        await self._update(interaction)