import discord
from discord import app_commands
from discord.ext import commands
from dotenv import load_dotenv
import os, json

load_dotenv()
TOKEN = os.getenv("ADMIN_TOKEN")

DATA_FILE = "swears.json"
DEFAULT_VERSION = "V 1.0"

intents = discord.Intents.default()
admin_bot = commands.Bot(command_prefix="!", intents=intents)

def load_data():
    if not os.path.exists(DATA_FILE):
        return {"settings": {"version": DEFAULT_VERSION}, "guilds": {}}
    with open(DATA_FILE, "r") as f:
        return json.load(f)

def save_data(data):
    with open(DATA_FILE, "w") as f:
        json.dump(data, f, indent=4)

@admin_bot.event
async def on_ready():
    await admin_bot.tree.sync()
    print(f"{admin_bot.user} admin bot is online!")

@admin_bot.tree.command(name="reset", description="Reset swear counts in this server.")
@app_commands.checks.has_permissions(administrator=True)
async def reset(interaction: discord.Interaction):
    data = load_data()
    guild_id = str(interaction.guild.id)

    if "guilds" not in data:
        data["guilds"] = {}

    old_channel = data["guilds"].get(guild_id, {}).get("notif_channel", None)
    data["guilds"][guild_id] = {"users": {}, "notif_channel": old_channel}
    save_data(data)

    await interaction.response.send_message("✅ Server swear counts reset.", ephemeral=True)

@admin_bot.tree.command(name="resetall", description="Reset swear counts in every server.")
@app_commands.checks.has_permissions(administrator=True)
async def resetall(interaction: discord.Interaction):
    data = load_data()

    if "guilds" not in data:
        data["guilds"] = {}

    for guild_id in data["guilds"]:
        old_channel = data["guilds"][guild_id].get("notif_channel", None)
        data["guilds"][guild_id] = {"users": {}, "notif_channel": old_channel}

    save_data(data)

    await interaction.response.send_message("✅ All server swear counts reset.", ephemeral=True)

@admin_bot.tree.command(name="update", description="Update version and let main bot announce it.")
@app_commands.checks.has_permissions(administrator=True)
async def update(interaction: discord.Interaction, version: str):
    data = load_data()

    if "settings" not in data:
        data["settings"] = {}

    data["settings"]["version"] = version
    data["settings"]["pending_announcement"] = {
        "message": f"✅ The swearbot is successfully updated to **{version}**",
        "sent_to": []
    }

    save_data(data)

    await interaction.response.send_message(
        f"✅ Version updated to **{version}**.\n"
        f"📢 Announcement is ready. Restart `main.py` so BLRP | Swearings sends it.",
        ephemeral=True
    )

@admin_bot.tree.command(name="countadd", description="Add swears to a user.")
@app_commands.checks.has_permissions(administrator=True)
async def countadd(interaction: discord.Interaction, user: discord.Member, amount: int):
    if amount <= 0:
        return await interaction.response.send_message("❌ Amount must be higher than 0.", ephemeral=True)

    data = load_data()
    guild_id = str(interaction.guild.id)
    user_id = str(user.id)

    if "guilds" not in data:
        data["guilds"] = {}

    if guild_id not in data["guilds"]:
        data["guilds"][guild_id] = {"users": {}, "notif_channel": None}

    users = data["guilds"][guild_id]["users"]
    users[user_id] = users.get(user_id, 0) + amount
    save_data(data)

    await interaction.response.send_message(
        f"✅ Added **{amount}** swears to **{user.name}**. New total: **{users[user_id]}**",
        ephemeral=True
    )

@admin_bot.tree.command(name="countremove", description="Remove swears from a user.")
@app_commands.checks.has_permissions(administrator=True)
async def countremove(interaction: discord.Interaction, user: discord.Member, amount: int):
    if amount <= 0:
        return await interaction.response.send_message("❌ Amount must be higher than 0.", ephemeral=True)

    data = load_data()
    guild_id = str(interaction.guild.id)
    user_id = str(user.id)

    if "guilds" not in data:
        data["guilds"] = {}

    if guild_id not in data["guilds"]:
        data["guilds"][guild_id] = {"users": {}, "notif_channel": None}

    users = data["guilds"][guild_id]["users"]
    users[user_id] = max(users.get(user_id, 0) - amount, 0)
    save_data(data)

    await interaction.response.send_message(
        f"✅ Removed **{amount}** swears from **{user.name}**. New total: **{users[user_id]}**",
        ephemeral=True
    )

@admin_bot.tree.command(name="countset", description="Set a user's swear count.")
@app_commands.checks.has_permissions(administrator=True)
async def countset(interaction: discord.Interaction, user: discord.Member, amount: int):
    if amount < 0:
        return await interaction.response.send_message("❌ Amount cannot be lower than 0.", ephemeral=True)

    data = load_data()
    guild_id = str(interaction.guild.id)
    user_id = str(user.id)

    if "guilds" not in data:
        data["guilds"] = {}

    if guild_id not in data["guilds"]:
        data["guilds"][guild_id] = {"users": {}, "notif_channel": None}

    data["guilds"][guild_id]["users"][user_id] = amount
    save_data(data)

    await interaction.response.send_message(
        f"✅ Set **{user.name}** to **{amount}** swears.",
        ephemeral=True
    )

@admin_bot.tree.command(name="adminstats", description="Show admin stats.")
@app_commands.checks.has_permissions(administrator=True)
async def adminstats(interaction: discord.Interaction):
    data = load_data()
    total_swears = sum(sum(guild.get("users", {}).values()) for guild in data.get("guilds", {}).values())

    await interaction.response.send_message(
        f"🛠️ **Admin Stats**\n\n"
        f"🤖 Admin bot servers: **{len(admin_bot.guilds)}**\n"
        f"📁 Tracked servers: **{len(data.get('guilds', {}))}**\n"
        f"🤬 Global swears: **{total_swears}**\n"
        f"⚙️ Version: **{data.get('settings', {}).get('version', DEFAULT_VERSION)}**",
        ephemeral=True
    )

admin_bot.run(TOKEN)