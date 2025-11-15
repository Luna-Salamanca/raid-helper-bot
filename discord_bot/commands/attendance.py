import asyncio
from datetime import datetime, timedelta
from typing import Literal

import discord
from discord.ext import commands
from discord import app_commands

from config.settings import API_KEY
from config.constants import PAGINATION_PAGE_SIZE
from api.raid_helper import get_events_in_timeframe, get_raidplan_data
from cache.attendance_tag import get_event_attendance_tag
from utils.formatting import fmt_row
from discord_bot.views import PagedSummary


class AttendanceCog(commands.Cog):
    """Cog for attendance tracking and leaderboards."""
    
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(
        name="attendance_confirmed",
        description="Show a leaderboard of players confirmed across events with a given tag in a relative time window"
    )
    @app_commands.describe(
        server_id="Server ID",
        days_back="Days back",
        days_forward="Days forward",
        attendance_tag="Tag filter",
        sort_by="Sort: confirmations or alphabetical",
    )
    async def attendance_confirmed(
        self,
        interaction: discord.Interaction,
        server_id: str = "1172230157776466050",
        days_back: int = 30,
        days_forward: int = 30,
        attendance_tag: str = None,
        sort_by: Literal["confirmations", "alphabetical"] = "confirmations",
    ):
        """Show a leaderboard of confirmed attendees for a specific tag."""
        await interaction.response.defer()

        if not API_KEY:
            await interaction.followup.send("❌ Missing RAID_HELPER_API_KEY env var.")
            return

        # Compute timeframe
        now = datetime.now()
        start_date = now - timedelta(days=days_back)
        end_date = now + timedelta(days=days_forward)
        start_ts = int(start_date.timestamp())
        end_ts = int(end_date.timestamp())

        await interaction.followup.send(
            f"⏳ Searching events in **{start_date.strftime('%Y-%m-%d')} → {end_date.strftime('%Y-%m-%d')}** (server `{server_id}`)..."
        )

        # Fetch events
        result = await get_events_in_timeframe(str(server_id), API_KEY, start_ts, end_ts)
        if not result:
            await interaction.followup.send("❌ Could not fetch events. Check your API key and server ID.")
            return

        events = result.get("postedEvents", []) or []
        if not events:
            await interaction.followup.send("❌ No events found in that range.")
            return

        # Filter by attendance tag
        await interaction.followup.send(
            f"⏳ Filtering {len(events)} events by attendance tag **{attendance_tag}**..."
        )
        filtered = []
        for ev in events:
            eid = ev.get("id")
            tag = await get_event_attendance_tag(
                eid, use_cache_read=True, cache_only_if_in={attendance_tag}
            )
            if tag == attendance_tag:
                filtered.append(ev)

        if not filtered:
            await interaction.followup.send(f"❌ No events matched tag **{attendance_tag}**.")
            return

        total_tagged_events = len(filtered)
        await interaction.followup.send(f"✅ {total_tagged_events} events matched **{attendance_tag}**. Fetching raidplans...")

        # Build confirmation counts per user
        user_stats = {}
        per_event_notes = []
        sem = asyncio.Semaphore(5)

        def _display_name_from_player(p: dict) -> str:
            return (
                p.get("username")
                or p.get("name")
                or p.get("nick")
                or p.get("tag")
                or f"User {p.get('userid', 'unknown')}"
            )

        async def fetch_confirmed(ev):
            eid = ev.get("id")
            title = ev.get("title", "Unknown Event")
            async with sem:
                rp = await get_raidplan_data(eid)
            if not rp:
                per_event_notes.append(f"❌ [{eid}](https://raid-helper.dev/raidplan/{eid}): raidplan unavailable")
                return

            drops = rp.get("raidDrop", []) or []
            c = 0
            for p in drops:
                if p.get("isConfirmed") == "confirmed":
                    uid = str(p.get("userid"))
                    if not uid:
                        continue
                    name = _display_name_from_player(p)
                    rec = user_stats.get(uid)
                    if rec is None:
                        user_stats[uid] = {"count": 1, "name": name}
                    else:
                        rec["count"] = int(rec["count"]) + 1
                        if not rec.get("name"):
                            rec["name"] = name
                    c += 1
            per_event_notes.append(f"✅ [{eid}](https://raid-helper.dev/raidplan/{eid}) ({title[:30]}...): {c} confirmed")

        await asyncio.gather(*(fetch_confirmed(ev) for ev in filtered))

        if not user_stats:
            await interaction.followup.send("❌ No confirmed users found in matched events.")
            return

        # Create rows: (count, name) while keeping pct for compatibility
        rows = []
        for rec in user_stats.values():
            count = int(rec["count"])
            pct = int(round(100 * count / max(1, total_tagged_events)))
            name = str(rec.get("name") or "")
            rows.append((pct, count, name))

        # Sort based on sort_by parameter
        if sort_by == "alphabetical":
            rows.sort(key=lambda x: (x[2].lower(), -x[1]))  # by name, then count desc
        else:  # confirmations
            rows.sort(key=lambda x: (-x[1], x[2].lower()))  # by count desc, then name

        # Build display lines
        lines = [fmt_row(name, pct, cnt) for pct, cnt, name in rows]

        # Split into 3 columns (vertical fill)
        cols = 3
        rows_per_col = (len(lines) + cols - 1) // cols
        columns = [lines[i * rows_per_col : (i + 1) * rows_per_col] for i in range(cols)]

        total_players = len(user_stats)

        # Attendance embed (primary)
        sort_label = "Alphabetical" if sort_by == "alphabetical" else "By Confirmations"
        attendance_embed = discord.Embed(
            title=f"Attendance ({total_players} players, {total_tagged_events} events)",
            description=f"**Sorted by:** {sort_label}",
            color=discord.Color.purple(),
        )
        attendance_embed.add_field(name="Start:", value=start_date.strftime("%d-%m-%Y"), inline=False)

        # Join and trim each column to 1024 chars (Discord limit per field)
        for col in columns:
            column_text = "\n".join(col).strip()
            if column_text:
                attendance_embed.add_field(name=" ", value=column_text[:1024], inline=True)

        await interaction.followup.send(embed=attendance_embed)

        # Paginated Event Summary (buttons)
        if per_event_notes:
            page_size = PAGINATION_PAGE_SIZE
            chunks = [per_event_notes[i:i+page_size] for i in range(0, len(per_event_notes), page_size)]
            embeds = []
            for i, chunk in enumerate(chunks, start=1):
                e = discord.Embed(
                    title=f"Event Summary (Page {i}/{len(chunks)})",
                    description="\n".join(chunk),
                    color=discord.Color.dark_purple(),
                )
                embeds.append(e)

            view = PagedSummary(embeds)
            msg = await interaction.followup.send(embed=embeds[0], view=view)
            view.message = msg


async def setup(bot):
    """Load this cog into the bot."""
    await bot.add_cog(AttendanceCog(bot))