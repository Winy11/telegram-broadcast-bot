import asyncio
import json
import os
from datetime import datetime, timedelta
from telethon import TelegramClient, events
from telethon.tl.types import PeerChannel
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Configuration
API_ID = 0  # Fill this from https://my.telegram.org
API_HASH = ""  # Fill this from https://my.telegram.org
SESSION_NAME = "bot_session"
CONFIG_FILE = "config.json"
SCHEDULED_MESSAGES = "scheduled_messages.json"

# Initialize client
client = TelegramClient(SESSION_NAME, API_ID, API_HASH)

# Store configuration
config = {
    "channel_id": None,
    "channel_username": None,
    "custom_message": "🎉 Welcome to our channel! 🎉",
    "login_id": None,
    "login_session": None
}

# Store scheduled messages with timestamps
scheduled_data = {}

def load_config():
    """Load configuration from file"""
    global config
    if os.path.exists(CONFIG_FILE):
        with open(CONFIG_FILE, 'r') as f:
            config = json.load(f)
    return config

def save_config():
    """Save configuration to file"""
    with open(CONFIG_FILE, 'w') as f:
        json.dump(config, f, indent=2)

def load_scheduled():
    """Load scheduled messages"""
    global scheduled_data
    if os.path.exists(SCHEDULED_MESSAGES):
        with open(SCHEDULED_MESSAGES, 'r') as f:
            scheduled_data = json.load(f)
    return scheduled_data

def save_scheduled():
    """Save scheduled messages"""
    with open(SCHEDULED_MESSAGES, 'w') as f:
        json.dump(scheduled_data, f, indent=2)

async def check_admin_in_channel():
    """Check if bot is admin in the channel"""
    try:
        if not config.get("channel_id"):
            return False
        
        channel = await client.get_entity(config["channel_id"])
        permissions = await client.get_permissions(channel, client.get_me())
        
        if permissions.is_admin:
            logger.info(f"✅ Admin detected in channel {config['channel_username']}")
            return True
        else:
            logger.warning(f"❌ Bot is not admin in channel {config['channel_username']}")
            return False
    except Exception as e:
        logger.error(f"Error checking admin status: {e}")
        return False

@client.on(events.NewMessage(pattern='/start'))
async def start(event):
    """Start command"""
    await event.reply(
        "🤖 **Telegram Auto-Broadcast Bot**\n\n"
        "Commands:\n"
        "/setchannel @channelname - Set channel for monitoring\n"
        "/setmsg - Set custom message\n"
        "/status - Check bot status\n"
        "/setlogin - Set your Telegram ID for instant messages\n"
    )

@client.on(events.NewMessage(pattern='/setchannel'))
async def set_channel(event):
    """Set channel to monitor"""
    try:
        args = event.text.split()
        if len(args) < 2:
            await event.reply("Usage: /setchannel @channelname or /setchannel channelname")
            return
        
        channel_input = args[1]
        if channel_input.startswith("@"):
            channel_input = channel_input[1:]
        
        # Try to get channel entity
        try:
            channel = await client.get_entity(channel_input)
            config["channel_id"] = channel.id
            config["channel_username"] = channel_input
            save_config()
            
            # Check if admin
            is_admin = await check_admin_in_channel()
            
            if is_admin:
                await event.reply(f"✅ Channel set to @{channel_input}\n✅ Admin detected!")
            else:
                await event.reply(f"⚠️ Channel set to @{channel_input}\n❌ Bot is NOT admin in this channel!")
        except Exception as e:
            await event.reply(f"❌ Channel not found: {e}")
    except Exception as e:
        logger.error(f"Error in set_channel: {e}")
        await event.reply(f"❌ Error: {e}")

@client.on(events.NewMessage(pattern='/setmsg'))
async def set_message(event):
    """Set custom message"""
    try:
        args = event.text.split(maxsplit=1)
        if len(args) < 2:
            await event.reply("Usage: /setmsg Your custom message here")
            return
        
        custom_msg = args[1]
        config["custom_message"] = custom_msg
        save_config()
        await event.reply(f"✅ Custom message set to:\n{custom_msg}")
    except Exception as e:
        logger.error(f"Error in set_message: {e}")
        await event.reply(f"❌ Error: {e}")

@client.on(events.NewMessage(pattern='/setlogin'))
async def set_login(event):
    """Set login ID for instant messages"""
    try:
        me = await client.get_me()
        config["login_id"] = me.id
        config["login_session"] = SESSION_NAME
        save_config()
        await event.reply(f"✅ Login ID set to: {me.username or me.id}")
    except Exception as e:
        logger.error(f"Error in set_login: {e}")
        await event.reply(f"❌ Error: {e}")

@client.on(events.NewMessage(pattern='/status'))
async def status(event):
    """Check bot status"""
    try:
        me = await client.get_me()
        channel_status = "✅ Set" if config.get("channel_id") else "❌ Not set"
        login_status = "✅ Set" if config.get("login_id") else "❌ Not set"
        
        status_msg = (
            f"🤖 **Bot Status**\n\n"
            f"👤 Account: {me.username or me.first_name}\n"
            f"📢 Channel: {config.get('channel_username', 'Not set')} {channel_status}\n"
            f"👤 Login ID: {login_status}\n"
            f"💬 Custom Message: {config.get('custom_message', 'Not set')}\n"
        )
        
        if config.get("channel_id"):
            is_admin = await check_admin_in_channel()
            status_msg += f"🔐 Admin Status: {'✅ Admin' if is_admin else '❌ Not Admin'}\n"
        
        await event.reply(status_msg)
    except Exception as e:
        logger.error(f"Error in status: {e}")
        await event.reply(f"❌ Error: {e}")

@client.on(events.ChatAction())
async def handle_join_request(event):
    """Handle join requests"""
    try:
        if not config.get("channel_id"):
            return
        
        if event.chat_id != config["channel_id"]:
            return
        
        # Check if it's a join request (user_joined event)
        if hasattr(event, 'user_joined') and event.user_joined:
            user = await event.get_user()
            user_id = user.id
            
            logger.info(f"Join request detected from user {user_id}")
            
            # Send instant message from login ID
            if config.get("login_id") and config.get("custom_message"):
                try:
                    await client.send_message(user_id, config["custom_message"])
                    logger.info(f"Instant message sent to {user_id}")
                except Exception as e:
                    logger.error(f"Failed to send instant message: {e}")
            
            # Schedule message for 1 hour later
            schedule_key = f"{user_id}_{datetime.now().timestamp()}"
            scheduled_data[schedule_key] = {
                "user_id": user_id,
                "scheduled_time": (datetime.now() + timedelta(hours=1)).isoformat(),
                "message": f"https://t.me/+8BhVkLWnmPE4Zjc1\nJOIN THIS CHANNEL BEFORE USE BOT !!",
                "sent": False
            }
            save_scheduled()
    except Exception as e:
        logger.error(f"Error handling join request: {e}")

async def process_scheduled_messages():
    """Process scheduled messages every minute"""
    while True:
        try:
            await asyncio.sleep(60)  # Check every minute
            
            now = datetime.now()
            load_scheduled()
            
            for key, data in list(scheduled_data.items()):
                if data["sent"]:
                    continue
                
                scheduled_time = datetime.fromisoformat(data["scheduled_time"])
                
                if now >= scheduled_time:
                    try:
                        await client.send_message(data["user_id"], data["message"])
                        logger.info(f"Scheduled message sent to {data['user_id']}")
                        data["sent"] = True
                        save_scheduled()
                    except Exception as e:
                        logger.error(f"Failed to send scheduled message: {e}")
        except Exception as e:
            logger.error(f"Error in process_scheduled_messages: {e}")

async def main():
    """Main function"""
    load_config()
    load_scheduled()
    
    print("🤖 Starting Telegram Bot...")
    print("📱 Please make sure API_ID and API_HASH are set in main.py")
    
    async with client:
        # Start scheduled message processor
        asyncio.create_task(process_scheduled_messages())
        
        print("✅ Bot started! Use /start to see commands")
        await client.run_until_disconnected()

if __name__ == "__main__":
    asyncio.run(main())
