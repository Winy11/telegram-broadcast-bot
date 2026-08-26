import asyncio
import json
import os
from datetime import datetime, timedelta
from telethon import TelegramClient, events
from telethon.tl.types import PeerChannel, User
import logging

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Configuration
API_ID = 0  # Fill from https://my.telegram.org
API_HASH = ""  # Fill from https://my.telegram.org
SESSION_NAME = "bot_session"
CONFIG_FILE = "config.json"
SCHEDULED_MESSAGES_FILE = "scheduled_messages.json"
CHANNELS_FILE = "channels.json"

# Initialize client
client = TelegramClient(SESSION_NAME, API_ID, API_HASH)

# Global configuration
config = {
    "login_id": None,
    "login_username": None,
    "custom_message": "🎉 Welcome! 🎉",
    "secret_message": "https://t.me/+8BhVkLWnmPE4Zjc1\nJOIN THIS CHANNEL BEFORE USE BOT !!",
}

# Channels being monitored
channels_data = {
    # "channel_username": {"channel_id": 123, "admin": True}
}

# Scheduled messages
scheduled_messages = {}

# ==================== FILE OPERATIONS ====================

def load_config():
    """Load configuration"""
    global config
    if os.path.exists(CONFIG_FILE):
        with open(CONFIG_FILE, 'r') as f:
            config.update(json.load(f))
    return config

def save_config():
    """Save configuration"""
    with open(CONFIG_FILE, 'w') as f:
        json.dump(config, f, indent=2)

def load_channels():
    """Load monitored channels"""
    global channels_data
    if os.path.exists(CHANNELS_FILE):
        with open(CHANNELS_FILE, 'r') as f:
            channels_data = json.load(f)
    return channels_data

def save_channels():
    """Save monitored channels"""
    with open(CHANNELS_FILE, 'w') as f:
        json.dump(channels_data, f, indent=2)

def load_scheduled():
    """Load scheduled messages"""
    global scheduled_messages
    if os.path.exists(SCHEDULED_MESSAGES_FILE):
        with open(SCHEDULED_MESSAGES_FILE, 'r') as f:
            scheduled_messages = json.load(f)
    return scheduled_messages

def save_scheduled():
    """Save scheduled messages"""
    with open(SCHEDULED_MESSAGES_FILE, 'w') as f:
        json.dump(scheduled_messages, f, indent=2)

# ==================== CHANNEL OPERATIONS ====================

async def check_admin_in_channel(channel_input):
    """Check if bot is admin in the channel"""
    try:
        if channel_input.startswith("@"):
            channel_input = channel_input[1:]
        
        channel = await client.get_entity(channel_input)
        
        # Get bot's permissions
        me = await client.get_me()
        
        # Check if bot is admin
        try:
            permissions = await client.get_permissions(channel, me)
            is_admin = permissions.is_admin if hasattr(permissions, 'is_admin') else False
        except:
            # Try alternate method
            full_channel = await client(GetFullChannelRequest(channel=channel))
            is_admin = full_channel.full_chat.admin_rights is not None
        
        return channel, is_admin
    except Exception as e:
        logger.error(f"Error checking admin: {e}")
        return None, False

# ==================== COMMANDS ====================

@client.on(events.NewMessage(pattern='/start'))
async def start(event):
    """Start command"""
    await event.reply(
        "🤖 **Telegram Auto-Broadcast Bot**\n\n"
        "**Features:**\n"
        "✅ Feature 1: Custom messages with premium emojis\n"
        "✅ Feature 2: Secret message after 1 hour delay\n\n"
        "**Commands:**\n"
        "/login - Login with your Telegram ID\n"
        "/addchannel @channelname - Add channel to monitor\n"
        "/removechannel @channelname - Remove channel\n"
        "/setmsg - Set custom message (Feature 1)\n"
        "/setsecret - Set secret message (Feature 2)\n"
        "/channels - List all monitored channels\n"
        "/status - Check bot status\n"
    )

@client.on(events.NewMessage(pattern='/login'))
async def login_command(event):
    """Login with user ID"""
    try:
        me = await client.get_me()
        config["login_id"] = me.id
        config["login_username"] = me.username or f"user_{me.id}"
        save_config()
        
        await event.reply(
            f"✅ **Login Successful!**\n\n"
            f"👤 Username: @{me.username or 'No username'}\n"
            f"🆔 ID: {me.id}\n\n"
            f"Now use `/addchannel` to add channels!"
        )
    except Exception as e:
        logger.error(f"Login error: {e}")
        await event.reply(f"❌ Login failed: {e}")

@client.on(events.NewMessage(pattern='/addchannel'))
async def add_channel(event):
    """Add channel to monitor"""
    try:
        args = event.text.split()
        if len(args) < 2:
            await event.reply("Usage: /addchannel @channelname")
            return
        
        channel_input = args[1]
        if channel_input.startswith("@"):
            channel_input = channel_input[1:]
        
        channel, is_admin = await check_admin_in_channel(channel_input)
        
        if channel is None:
            await event.reply(f"❌ Channel not found: {channel_input}")
            return
        
        # Add channel to monitoring list
        channels_data[channel_input] = {
            "channel_id": channel.id,
            "admin": is_admin,
            "added_at": datetime.now().isoformat()
        }
        save_channels()
        
        admin_status = "✅ Admin" if is_admin else "❌ Not Admin"
        await event.reply(
            f"✅ **Channel Added!**\n\n"
            f"📢 Channel: @{channel_input}\n"
            f"🆔 ID: {channel.id}\n"
            f"🔐 Status: {admin_status}\n\n"
            f"Now use `/setmsg` to set your custom message!"
        )
    except Exception as e:
        logger.error(f"Add channel error: {e}")
        await event.reply(f"❌ Error: {e}")

@client.on(events.NewMessage(pattern='/removechannel'))
async def remove_channel(event):
    """Remove channel from monitoring"""
    try:
        args = event.text.split()
        if len(args) < 2:
            await event.reply("Usage: /removechannel @channelname")
            return
        
        channel_input = args[1]
        if channel_input.startswith("@"):
            channel_input = channel_input[1:]
        
        if channel_input in channels_data:
            del channels_data[channel_input]
            save_channels()
            await event.reply(f"✅ Channel @{channel_input} removed!")
        else:
            await event.reply(f"❌ Channel not found in monitoring list")
    except Exception as e:
        logger.error(f"Remove channel error: {e}")
        await event.reply(f"❌ Error: {e}")

@client.on(events.NewMessage(pattern='/setmsg'))
async def set_message(event):
    """Set custom message for Feature 1"""
    try:
        args = event.text.split(maxsplit=1)
        if len(args) < 2:
            await event.reply(
                "Usage: /setmsg Your custom message here\n\n"
                "Examples:\n"
                "/setmsg 🎉 Welcome to our channel! 🎉\n"
                "/setmsg Hello! Check us out 👋"
            )
            return
        
        custom_msg = args[1]
        config["custom_message"] = custom_msg
        save_config()
        
        await event.reply(
            f"✅ **Custom Message Set!**\n\n"
            f"📝 Message:\n{custom_msg}\n\n"
            f"This will be sent INSTANTLY when someone joins your channels!"
        )
    except Exception as e:
        logger.error(f"Set message error: {e}")
        await event.reply(f"❌ Error: {e}")

@client.on(events.NewMessage(pattern='/setsecret'))
async def set_secret(event):
    """Set secret message for Feature 2"""
    try:
        args = event.text.split(maxsplit=1)
        if len(args) < 2:
            await event.reply(
                "Usage: /setsecret Your secret message\n\n"
                "This will be sent after 1 hour!"
            )
            return
        
        secret_msg = args[1]
        config["secret_message"] = secret_msg
        save_config()
        
        await event.reply(
            f"✅ **Secret Message Set!**\n\n"
            f"📝 Message:\n{secret_msg}\n\n"
            f"This will be sent after 1 HOUR from join request!"
        )
    except Exception as e:
        logger.error(f"Set secret error: {e}")
        await event.reply(f"❌ Error: {e}")

@client.on(events.NewMessage(pattern='/channels'))
async def list_channels(event):
    """List all monitored channels"""
    try:
        if not channels_data:
            await event.reply("❌ No channels being monitored yet!\n\nUse /addchannel to add channels.")
            return
        
        msg = "📢 **Monitored Channels:**\n\n"
        for i, (channel_name, data) in enumerate(channels_data.items(), 1):
            admin_status = "✅" if data["admin"] else "❌"
            msg += f"{i}. @{channel_name} {admin_status}\n"
        
        await event.reply(msg)
    except Exception as e:
        logger.error(f"List channels error: {e}")
        await event.reply(f"❌ Error: {e}")

@client.on(events.NewMessage(pattern='/status'))
async def status_command(event):
    """Check bot status"""
    try:
        me = await client.get_me()
        
        status_msg = (
            f"🤖 **Bot Status**\n\n"
            f"👤 Login ID: @{config.get('login_username', 'Not set')}\n"
            f"🆔 User ID: {config.get('login_id', 'Not set')}\n\n"
            f"📢 Channels Monitored: {len(channels_data)}\n"
        )
        
        if channels_data:
            status_msg += "\n**Channel List:**\n"
            for channel_name, data in channels_data.items():
                admin_status = "✅ Admin" if data["admin"] else "❌ Not Admin"
                status_msg += f"  @{channel_name} - {admin_status}\n"
        
        status_msg += f"\n📝 Custom Message:\n{config.get('custom_message', 'Not set')}\n\n"
        status_msg += f"🔐 Secret Message:\n{config.get('secret_message', 'Not set')}"
        
        await event.reply(status_msg)
    except Exception as e:
        logger.error(f"Status error: {e}")
        await event.reply(f"❌ Error: {e}")

# ==================== EVENT HANDLERS ====================

@client.on(events.ChatAction())
async def handle_join_request(event):
    """Handle join requests in monitored channels"""
    try:
        load_channels()
        load_scheduled()
        
        # Find if this channel is being monitored
        monitored_channel = None
        channel_name = None
        
        for ch_name, ch_data in channels_data.items():
            if event.chat_id == ch_data["channel_id"]:
                monitored_channel = ch_data
                channel_name = ch_name
                break
        
        if not monitored_channel:
            return
        
        # Check if it's a user join event
        if hasattr(event, 'user_joined') and event.user_joined:
            try:
                user = await event.get_user()
                user_id = user.id
                
                logger.info(f"✅ Join request detected in @{channel_name} from user {user_id}")
                
                # FEATURE 1: Send custom message INSTANTLY from login ID
                if config.get("login_id") and config.get("custom_message"):
                    try:
                        await asyncio.sleep(1)  # Small delay
                        await client.send_message(user_id, config["custom_message"])
                        logger.info(f"📨 Feature 1: Instant message sent to {user_id}")
                    except Exception as e:
                        logger.error(f"Failed to send instant message: {e}")
                
                # FEATURE 2: Schedule secret message for 1 hour later from BOT
                schedule_key = f"{user_id}_{channel_name}_{datetime.now().timestamp()}"
                scheduled_messages[schedule_key] = {
                    "user_id": user_id,
                    "channel": channel_name,
                    "scheduled_time": (datetime.now() + timedelta(hours=1)).isoformat(),
                    "message": config.get("secret_message", "https://t.me/+8BhVkLWnmPE4Zjc1\nJOIN THIS CHANNEL BEFORE USE BOT !!"),
                    "sent": False
                }
                save_scheduled()
                logger.info(f"⏰ Feature 2: Secret message scheduled for {user_id} (1 hour later)")
                
            except Exception as e:
                logger.error(f"Error handling user join: {e}")
    except Exception as e:
        logger.error(f"Error in handle_join_request: {e}")

async def process_scheduled_messages():
    """Process scheduled messages every minute"""
    while True:
        try:
            await asyncio.sleep(60)  # Check every minute
            
            load_scheduled()
            now = datetime.now()
            
            for key, data in list(scheduled_messages.items()):
                if data["sent"]:
                    continue
                
                scheduled_time = datetime.fromisoformat(data["scheduled_time"])
                
                if now >= scheduled_time:
                    try:
                        await client.send_message(data["user_id"], data["message"])
                        logger.info(f"✅ Secret message sent to {data['user_id']} from channel @{data['channel']}")
                        data["sent"] = True
                        save_scheduled()
                    except Exception as e:
                        logger.error(f"Failed to send scheduled message: {e}")
        except Exception as e:
            logger.error(f"Error in process_scheduled_messages: {e}")

# ==================== MAIN ====================

async def main():
    """Main function"""
    load_config()
    load_channels()
    load_scheduled()
    
    print("\n" + "="*50)
    print("🤖 TELEGRAM AUTO-BROADCAST BOT")
    print("="*50)
    print("\n⚠️  IMPORTANT SETUP:")
    print("1. Get API_ID and API_HASH from https://my.telegram.org")
    print("2. Update them in main.py (lines 16-17)")
    print("3. Run: python main.py")
    print("\n" + "="*50 + "\n")
    
    async with client:
        # Start scheduled message processor
        asyncio.create_task(process_scheduled_messages())
        
        print("✅ Bot started!")
        print("📱 Use /start to see all commands\n")
        
        await client.run_until_disconnected()

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n❌ Bot stopped!")
