import os
import discord
from discord import app_commands
from discord.ext import commands
from dotenv import load_dotenv

load_dotenv()
TOKEN = os.getenv("DISCORD_TOKEN")

intents = discord.Intents.default()
bot = commands.Bot(command_prefix="!", intents=intents)

# Original SHack Network layout. The command can be run again safely:
# existing categories/channels with these names are reused, not duplicated.
LAYOUT = [
    ("📌・START HERE", [
        ("⭐・welcome", "text"),
        ("📢・announcements", "text"),
        ("📜・server-rules", "text"),
        ("🆘・support", "text"),
    ]),
    ("🌐・COMMUNITY", [
        ("💬・general", "text"),
        ("👀・find-players", "text"),
        ("🎬・clips-and-media", "text"),
        ("🏆・tournaments", "text"),
    ]),
    ("🎮・FORTNITE HUB", [
        ("📰・fortnite-news", "text"),
        ("🔑・customs", "text"),
        ("📅・upcoming-events", "text"),
        ("🎯・practice", "text"),
        ("🔊・Gaming Lounge", "voice"),
        ("🔊・Chill Lounge", "voice"),
    ]),
    ("🛡️・STAFF ROOM", [
        ("🔒・staff-chat", "text"),
        ("📋・staff-logs", "text"),
        ("🔊・Staff Voice", "voice"),
    ]),
]

@bot.event
async def on_ready():
    try:
        synced = await bot.tree.sync()
        print(f"Logged in as {bot.user}. Synced {len(synced)} slash commands.")
    except Exception as exc:
        print(f"Command sync failed: {exc}")

@bot.tree.command(name="ping", description="Check whether SHack Bot is online.")
async def ping(interaction: discord.Interaction):
    await interaction.response.send_message(
        f"🏓 Pong! SHack Bot is online. Latency: {round(bot.latency * 1000)} ms",
        ephemeral=True
    )

@bot.tree.command(name="help", description="Show SHack Bot commands.")
async def help_command(interaction: discord.Interaction):
    embed = discord.Embed(
        title="⚡ SHack Bot",
        description="Your server assistant.",
        color=discord.Color.blurple()
    )
    embed.add_field(name="/setup", value="Create the SHack Network channel layout.", inline=False)
    embed.add_field(name="/ping", value="Check bot status.", inline=False)
    embed.add_field(name="/help", value="Show this help message.", inline=False)
    await interaction.response.send_message(embed=embed, ephemeral=True)

@bot.tree.command(name="setup", description="Create the SHack Network categories and channels.")
@app_commands.checks.has_permissions(manage_channels=True)
@app_commands.guild_only()
async def setup(interaction: discord.Interaction):
    await interaction.response.defer(ephemeral=True, thinking=True)
    guild = interaction.guild
    made_categories = 0
    made_channels = 0

    try:
        for category_name, channels in LAYOUT:
            category = discord.utils.get(guild.categories, name=category_name)
            if category is None:
                category = await guild.create_category(
                    category_name,
                    reason=f"SHack Bot setup requested by {interaction.user}"
                )
                made_categories += 1

            for channel_name, channel_type in channels:
                if channel_type == "text":
                    exists = discord.utils.get(category.text_channels, name=channel_name)
                    if exists is None:
                        await guild.create_text_channel(
                            channel_name,
                            category=category,
                            reason="SHack Network server setup"
                        )
                        made_channels += 1
                elif channel_type == "voice":
                    exists = discord.utils.get(category.voice_channels, name=channel_name)
                    if exists is None:
                        await guild.create_voice_channel(
                            channel_name,
                            category=category,
                            reason="SHack Network server setup"
                        )
                        made_channels += 1

        await interaction.followup.send(
            "✅ **SHack Network setup complete!**\n"
            f"Categories created: **{made_categories}**\n"
            f"Channels created: **{made_channels}**\n"
            "Existing matching channels were left in place.",
            ephemeral=True
        )
    except discord.Forbidden:
        await interaction.followup.send(
            "❌ I don't have permission to manage channels. "
            "Give SHack Bot the **Manage Channels** permission and try again.",
            ephemeral=True
        )
    except Exception as exc:
        await interaction.followup.send(
            f"❌ Setup stopped because of an error: `{type(exc).__name__}`",
            ephemeral=True
        )
        raise

@setup.error
async def setup_error(interaction: discord.Interaction, error: app_commands.AppCommandError):
    if isinstance(error, app_commands.MissingPermissions):
        message = "You need the **Manage Channels** permission to run `/setup`."
    else:
        message = "Something went wrong while running `/setup`."
    if interaction.response.is_done():
        await interaction.followup.send(message, ephemeral=True)
    else:
        await interaction.response.send_message(message, ephemeral=True)

if not TOKEN:
    raise RuntimeError("DISCORD_TOKEN is missing. Add it to your .env file.")
bot.run(TOKEN)
