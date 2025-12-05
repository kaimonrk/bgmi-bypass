import os
import sys

def setup_environment():
    """Setup required environment for the bot."""
    print("🔧 Setting up BGMI Bypass Bot...")
    
    # Check Python version
    if sys.version_info < (3, 7):
        print("❌ Python 3.7+ required")
        return False
    
    # Install dependencies
    print("📦 Installing dependencies...")
    os.system("pip install python-telegram-bot frida-tools")
    
    # Check ADB
    print("🔌 Checking ADB...")
    if os.system("adb version") != 0:
        print("⚠️ ADB not found. Install Android SDK Platform Tools")
    
    # Check Frida
    print("🎯 Checking Frida...")
    if os.system("frida --version") != 0:
        print("⚠️ Frida not installed. Run: pip install frida-tools")
    
    # Create config file if not exists
    if not os.path.exists("config.py"):
        with open("config.py", "w") as f:
            f.write("""
# Telegram Bot Token from @BotFather
BOT_TOKEN = "YOUR_BOT_TOKEN_HERE"

# Device settings
DEVICE_SERIAL = None  # Auto-detect
FRIDA_SERVER_PATH = "/data/local/tmp/frida-server"

# Bypass settings
SPOOF_DEVICE = "realme RMX2185"
AUTO_RESTART = True
            """)
        print("✅ Created config.py")
    
    print("\n✅ Setup complete!")
    print("\n📝 Next steps:")
    print("1. Get Bot Token from @BotFather")
    print("2. Edit config.py with your token")
    print("3. Run frida-server on your device")
    print("4. Start bot with: python bgmi_bot.py")
    
    return True

if __name__ == "__main__":
    setup_environment()