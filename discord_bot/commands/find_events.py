from datetime import datetime, timedelta

import discord
from discord.ext import commands
from discord import app_commands

from config.settings import API_KEY
from api.raid_helper import get_events_in_timeframe
from cache.attendance_tag import get_event_attendance_tag
from cache.manager import get_cache


class FindEventsCog(commands.Cog):
    """Cog for finding events by time range and attendance tag."""
    
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="find_events", description="Find event IDs within a time period")
    @app_commands.describe(
        server_id="The Discord server ID (guild ID) to search events for",
        days_back="How many days back to search",
        days_forward="How many days forward to search",
        attendance_tag="Filter by attendance tag (e.g., fru2025) - leave empty for all",
    )
    async def find_events(
        self,
        interaction: discord.Interaction,
        server_id: str,
        days_back: int,
        days_forward: int,
        attendance_tag: str = None,
    ):
        """Find all events within a timeframe, optionally filtered by attendance tag."""
        await interaction.response.defer()

        # Validate API key is set
        if not API_KEY:
            await interaction.followup.send("❌ Missing RAID_HELPER_API_KEY env var.")
            return

        server_id = str(server_id)
        
        # Calculate timestamp range
        now = datetime.now()
        start_date = now - timedelta(days=days_back)
        end_date = now + timedelta(days=days_forward)
        start_ts = int(start_date.timestamp())
        end_ts = int(end_date.timestamp())

        # Fetch events from RAID Helper API
        result = await get_events_in_timeframe(server_id, API_KEY, start_ts, end_ts)
        if not result:
            await interaction.followup.send("❌ Could not fetch events. Check your API key.")
            return

        events = result.get('postedEvents', [])
        if not events:
            await interaction.followup.send(
                f"❌ No events found between {start_date.strftime('%Y-%m-%d')} and {end_date.strftime('%Y-%m-%d')}"
            )
            return

        # Filter by attendance tag if specified
        if attendance_tag:
            await interaction.followup.send(
                f"⏳ Found {len(events)} events in timeframe. Filtering by attendance tag: **{attendance_tag}**..."
            )
            filtered = []
            cached_reads = 0
            api_reads = 0
            
            # Check each event's attendance tag
            for ev in events:
                eid = ev.get('id')
                cache = get_cache()
                was_cached = eid in cache
                tag = await get_event_attendance_tag(
                    eid, use_cache_read=True, cache_only_if_in={attendance_tag}
                )
                if tag == attendance_tag:
                    filtered.append(ev)
                
                # Track cache hits for reporting
                if was_cached:
                    cached_reads += 1
                else:
                    api_reads += 1
            
            events = filtered
            
            if not events:
                await interaction.followup.send(
                    f"❌ No events found with attendance tag: **{attendance_tag}**"
                )
                return
            
            # Report filtering results with cache stats
            cache_info = (
                f" (📦 {cached_reads} from cache, 🌐 {api_reads} from API)"
                if cached_reads > 0 or api_reads > 0
                else ""
            )
            await interaction.followup.send(
                f"✅ {len(events)} events match tag **{attendance_tag}**{cache_info}"
            )

        # Sort events by start time
        events.sort(key=lambda x: x.get('startTime', 0))

        # Build embed with event details
        embed = discord.Embed(
            title=f"📅 Events Found ({len(events)})",
            description=f"**Period:** {start_date.strftime('%Y-%m-%d')} to {end_date.strftime('%Y-%m-%d')}",
            color=discord.Color.blue(),
        )
        if attendance_tag:
            embed.description += f"\n**Attendance Tag:** {attendance_tag}"

        # Add event fields (limit to 25 due to Discord embed field limits)
        for ev in events[:25]:
            title = ev.get('title', 'Untitled Event')
            eid = ev.get('id')
            st = ev.get('startTime', 0)
            embed.add_field(
                name=title,
                value=f"**ID:** `{eid}`\n**Date:** <t:{st}:F>",
                inline=False,
            )

        if len(events) > 25:
            embed.set_footer(text=f"Showing first 25 events. Total: {len(events)}")

        await interaction.followup.send(embed=embed)


async def setup(bot):
    """Load this cog into the bot."""
    await bot.add_cog(FindEventsCog(bot))