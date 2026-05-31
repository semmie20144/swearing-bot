import discord
from discord import app_commands
from discord.ext import commands
from dotenv import load_dotenv
import os
import json
import re

load_dotenv()
TOKEN = os.getenv("TOKEN")

DATA_FILE = "swears.json"
DEFAULT_VERSION = "V 1.0"

BAD_WORDS = [
    "fuck", "fucking", "fucked", "shit", "shitty", "bitch", "bastard",
    "asshole", "dick", "cock", "cunt", "motherfucker", "mf", "retard",
    "stfu", "kys", "slut", "whore", "pussy", "nigga", "nigger",
    "kanker", "kkr", "tering", "tyfus", "kut", "lul", "hoer", "slet",
    "mongool", "idioot", "debiel", "hjb", "houjebek", "bekhouden",
    "hurensohn", "scheisse", "fotze", "fk", "fck", "fu", "bs", "wtf",
    "gtfo", "stupid", "idiot", "dumbass", "fuk", "fuc", "biatch",
    "btch", "sh1t", "n1gga", "n1gger"
]

intents = discord.Intents.default()
intents.message_content = True

bot = commands.Bot(command_prefix="!", intents=intents)


def load_data():
    if not os.path.exists(DATA_FILE):
        return {
            "settings": {
                "version": DEFAULT_VERSION
            },
            "guilds": {}
        }

    with open(DATA_FILE, "r") as f:
        return json.load(f)


def save_data(data):
    with open(DATA_FILE, "w") as f:
        json.dump(data, f, indent=4)


def get_version():
    data = load_data()
    return data.get("settings", {}).get("version", DEFAULT_VERSION)


def normalize_text(text):
    text = text.lower()

    replacements = {
        "0": "o",
        "1": "i",
        "3": "e",
        "4": "a",
        "5": "s",
        "@": "a",
        "$": "s",
        "!": "i"
    }

    for old, new in replacements.items():
        text = text.replace(old, new)

    return re.sub(r"[^a-z0-9]", "", text)


def detect_swear(message):
    clean_text = normalize_text(message)

    for word in BAD_WORDS:
        clean_word = normalize_text(word)

        if clean_word in clean_text:
            return True

    return False


async def send_pending_announcement():
    data = load_data()

    if "settings" not in data:
        data["settings"] = {
            "version": DEFAULT_VERSION
        }

    announcement = data["settings"].get("pending_announcement")

    if not announcement:
        return

    announcement_message = announcement.get("message")
    sent_to = announcement.get("sent_to", [])

    if not announcement_message:
        return

    for guild in bot.guilds:
        guild_id = str(guild.id)

        if guild_id in sent_to:
            continue

        channel = guild.system_channel

        if channel is None or not channel.permissions_for(guild.me).send_messages:
            channel = None

            for text_channel in guild.text_channels:
                if text_channel.permissions_for(guild.me).send_messages:
                    channel = text_channel
                    break

        if channel:
            try:
                await channel.send(announcement_message)
                sent_to.append(guild_id)
            except:
                pass

    data["settings"]["pending_announcement"]["sent_to"] = sent_to
    save_data(data)


@bot.event
async def on_ready():
    await bot.tree.sync()

    print(f"{bot.user} is online!")
    print(f"Version: {get_version()}")

    await send_pending_announcement()


@bot.event
async def on_message(message):
    if message.author.bot:
        return

    if message.guild is None:
        return

    if detect_swear(message.content):
        data = load_data()
        guild_id = str(message.guild.id)
        user_id = str(message.author.id)

        if "settings" not in data:
            data["settings"] = {
                "version": DEFAULT_VERSION
            }

        if "guilds" not in data:
            data["guilds"] = {}

        if guild_id not in data["guilds"]:
            data["guilds"][guild_id] = {
                "users": {},
                "notif_channel": None
            }

        users = data["guilds"][guild_id]["users"]
        users[user_id] = users.get(user_id, 0) + 1
        count = users[user_id]

        save_data(data)

        channel = message.channel
        notif_channel_id = data["guilds"][guild_id].get("notif_channel")

        if notif_channel_id:
            found_channel = message.guild.get_channel(notif_channel_id)

            if found_channel:
                channel = found_channel

        embed = discord.Embed(
            title="🤬 Swear Detected",
            description=(
                f"**{message.author.name}** has now **{count}** swears.\n\n"
                f"**Swear counting.**"
            ),
            color=discord.Color.red()
        )

        embed.set_footer(text=f"BLRP | Swearings • {get_version()}")

        await channel.send(embed=embed)

    await bot.process_commands(message)


@bot.tree.command(name="checkswears", description="Check how many swears a user has.")
async def checkswears(interaction: discord.Interaction, user: discord.Member):
    data = load_data()
    guild_id = str(interaction.guild.id)
    user_id = str(user.id)

    count = data.get("guilds", {}).get(guild_id, {}).get("users", {}).get(user_id, 0)

    await interaction.response.send_message(
        f"🤬 **{user.name}** has **{count}** swears."
    )


@bot.tree.command(name="leaderboard", description="Check the server swear leaderboard.")
async def leaderboard(interaction: discord.Interaction):
    data = load_data()
    guild_id = str(interaction.guild.id)

    users = data.get("guilds", {}).get(guild_id, {}).get("users", {})

    if not users:
        await interaction.response.send_message("No swears counted yet.")
        return

    sorted_users = sorted(users.items(), key=lambda x: x[1], reverse=True)[:10]

    embed = discord.Embed(
        title="🏆 BLRP | Swearings Leaderboard",
        color=discord.Color.orange()
    )

    text = ""

    for index, (user_id, count) in enumerate(sorted_users, start=1):
        user = interaction.guild.get_member(int(user_id))
        name = user.name if user else "Unknown User"
        text += f"**{index}.** {name} — `{count}` swears\n"

    embed.description = text
    embed.set_footer(text=f"BLRP | Swearings • {get_version()}")

    await interaction.response.send_message(embed=embed)


@bot.tree.command(name="gboard", description="Check the global swear leaderboard.")
async def gboard(interaction: discord.Interaction):
    data = load_data()
    global_users = {}

    for guild_data in data.get("guilds", {}).values():
        for user_id, count in guild_data.get("users", {}).items():
            global_users[user_id] = global_users.get(user_id, 0) + count

    if not global_users:
        await interaction.response.send_message("No global swears counted yet.")
        return

    sorted_users = sorted(global_users.items(), key=lambda x: x[1], reverse=True)[:10]

    embed = discord.Embed(
        title="🌍 Global Swear Leaderboard",
        color=discord.Color.blue()
    )

    text = ""

    for index, (user_id, count) in enumerate(sorted_users, start=1):
        try:
            user = await bot.fetch_user(int(user_id))
            name = user.name
        except:
            name = "Unknown User"

        text += f"**{index}.** {name} — `{count}` swears\n"

    embed.description = text
    embed.set_footer(text=f"BLRP | Swearings • {get_version()}")

    await interaction.response.send_message(embed=embed)


@bot.tree.command(name="stats", description="Check advanced swear stats.")
async def stats(interaction: discord.Interaction):
    data = load_data()
    guild_id = str(interaction.guild.id)

    guild_users = data.get("guilds", {}).get(guild_id, {}).get("users", {})

    total_swears = sum(guild_users.values())
    total_users = len(guild_users)

    embed = discord.Embed(
        title="📊 BLRP | Swearings Stats",
        color=discord.Color.green()
    )

    embed.add_field(name="🤬 Total server swears", value=str(total_swears), inline=False)
    embed.add_field(name="👥 Users caught", value=str(total_users), inline=False)
    embed.add_field(name="⚙️ Version", value=get_version(), inline=False)

    embed.set_footer(text="checkswears advanced deluxe edition HD remaster")

    await interaction.response.send_message(embed=embed)


@bot.tree.command(name="totalswears", description="See the total amount of swears counted globally.")
async def totalswears(interaction: discord.Interaction):
    data = load_data()

    total = 0

    for guild_data in data.get("guilds", {}).values():
        total += sum(guild_data.get("users", {}).values())

    await interaction.response.send_message(
        f"🌍 Total global swears counted: **{total}**"
    )


@bot.tree.command(name="version", description="Get the current bot version.")
async def version(interaction: discord.Interaction):
    await interaction.response.send_message(
        f"🤖 **BLRP | Swearings** is currently running **{get_version()}**"
    )


@bot.tree.command(name="about", description="Show information about the bot.")
async def about(interaction: discord.Interaction):
    data = load_data()

    total_swears = 0

    for guild_data in data.get("guilds", {}).values():
        total_swears += sum(guild_data.get("users", {}).values())

    embed = discord.Embed(
        title="🤖 About BLRP | Swearings",
        description="A swear counting bot with leaderboards, stats and swear jar ranked mode.",
        color=discord.Color.purple()
    )

    embed.add_field(name="🌍 Servers", value=str(len(bot.guilds)), inline=True)
    embed.add_field(name="🤬 Global swears", value=str(total_swears), inline=True)
    embed.add_field(name="⚙️ Version", value=get_version(), inline=True)
    embed.add_field(name="👑 Main feature", value="Swear counting", inline=False)

    embed.set_footer(text="BLRP | Swearings")

    await interaction.response.send_message(embed=embed)


@bot.tree.command(name="setnotifchannel", description="Set the swear notification channel.")
@app_commands.checks.has_permissions(administrator=True)
async def setnotifchannel(interaction: discord.Interaction, channel: discord.TextChannel):
    data = load_data()
    guild_id = str(interaction.guild.id)

    if "settings" not in data:
        data["settings"] = {
            "version": DEFAULT_VERSION
        }

    if "guilds" not in data:
        data["guilds"] = {}

    if guild_id not in data["guilds"]:
        data["guilds"][guild_id] = {
            "users": {},
            "notif_channel": None
        }

    data["guilds"][guild_id]["notif_channel"] = channel.id
    save_data(data)

    await interaction.response.send_message(
        f"✅ Swear notification channel has been set to {channel.mention}",
        ephemeral=True
    )


@bot.tree.command(name="help", description="Show all BLRP | Swearings commands.")
async def help_command(interaction: discord.Interaction):
    embed = discord.Embed(
        title="🤖 BLRP | Swearings Help",
        description="This bot counts swears when someone says a blocked word.",
        color=discord.Color.purple()
    )

    embed.add_field(
        name="Commands",
        value=(
            "`/checkswears user` - Check someone’s swears\n"
            "`/leaderboard` - Server leaderboard\n"
            "`/gboard` - Global leaderboard\n"
            "`/stats` - Advanced stats\n"
            "`/totalswears` - Total global swears\n"
            "`/version` - Current version\n"
            "`/about` - Bot information\n"
            "`/setnotifchannel channel` - Set swear notification channel"
        ),
        inline=False
    )

    embed.set_footer(text=f"BLRP | Swearings • {get_version()}")

    await interaction.response.send_message(embed=embed)


@setnotifchannel.error
async def setnotifchannel_error(interaction: discord.Interaction, error):
    if isinstance(error, app_commands.MissingPermissions):
        await interaction.response.send_message(
            "❌ You need administrator permissions to use this command.",
            ephemeral=True
        )


bot.run(TOKEN)