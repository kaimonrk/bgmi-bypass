import asyncio
import subprocess
import re
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes

# Bot Token from @BotFather
BOT_TOKEN = "YOUR_BOT_TOKEN_HERE"

# Store user data
user_data = {}

# Frida bypass script
BYPASS_SCRIPT = """
Java.perform(function() {
    console.log("[+] BGMI Bypass Script Loaded");
    
    // Spoof device info
    var Build = Java.use("android.os.Build");
    Build.BRAND.value = "realme";
    Build.MANUFACTURER.value = "realme";
    Build.MODEL.value = "RMX2185";
    Build.DEVICE.value = "RMX2185";
    Build.PRODUCT.value = "RMX2185";
    Build.FINGERPRINT.value = "realme/RMX2185/RMX2185:11/RP1A.200720.011/1625666530:user/release-keys";
    
    // Hide root
    var File = Java.use("java.io.File");
    File.exists.overload().implementation = function() {
        var path = this.getAbsolutePath();
        if (path.includes("su") || path.includes("magisk") || path.includes("Super")) {
            return false;
        }
        return this.exists();
    };
    
    // Bypass emulator detection
    var SystemProperties = Java.use("android.os.SystemProperties");
    SystemProperties.get.overload('java.lang.String').implementation = function(key) {
        if (key === "ro.kernel.qemu" || key === "ro.boot.qemu") {
            return "0";
        }
        return this.get(key);
    };
    
    console.log("[+] Emulator detection bypassed successfully!");
});
"""

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Send welcome message."""
    welcome_text = """
    🤖 *BGMI Bypass Bot*
    
    *Available Commands:*
    /start - Show this menu
    /list - List running apps with PIDs
    /bypass [PID] - Bypass BGMI detection
    /autobypass - Auto-find and bypass BGMI
    /stop - Stop Frida bypass
    /restart - Restart Frida server
    
    *How to use:*
    1. Run `/list` to see BGMI PID
    2. Run `/bypass [PID]` (e.g., `/bypass 18359`)
    3. Or use `/autobypass` for auto-detection
    """
    await update.message.reply_text(welcome_text, parse_mode='Markdown')

async def list_apps(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """List running Android apps with PIDs."""
    await update.message.reply_text("🔍 Scanning for running apps...")
    
    try:
        # Run frida-ps command
        result = subprocess.run(['frida-ps', '-Uai'], 
                              capture_output=True, text=True, timeout=10)
        
        if result.returncode == 0:
            # Format output nicely
            lines = result.stdout.split('\n')
            bgmi_found = False
            
            response = "📱 *Running Apps:*\n```\n"
            for line in lines:
                if "pubg" in line.lower() or "battlegrounds" in line.lower():
                    response += f"🎯 {line}\n"
                    bgmi_found = True
                elif line.strip():
                    response += f"{line}\n"
            
            response += "```\n"
            
            if bgmi_found:
                response += "✅ *BGMI found! Use /autobypass or /bypass [PID]*"
            else:
                response += "❌ *BGMI not running. Start it first!*"
            
            await update.message.reply_text(response, parse_mode='Markdown')
        else:
            await update.message.reply_text(f"❌ Error: {result.stderr}")
            
    except Exception as e:
        await update.message.reply_text(f"❌ Failed: {str(e)}")

async def bypass_pid(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Bypass BGMI using provided PID."""
    if not context.args:
        await update.message.reply_text("❌ Please provide PID. Usage: `/bypass 18359`", 
                                       parse_mode='Markdown')
        return
    
    pid = context.args[0]
    user_id = update.effective_user.id
    user_data[user_id] = {'pid': pid}
    
    await update.message.reply_text(f"⚡ Starting bypass for PID: {pid}...")
    
    try:
        # Save bypass script to file
        with open('bypass.js', 'w') as f:
            f.write(BYPASS_SCRIPT)
        
        # Run Frida command
        cmd = ['frida', '-U', '-p', pid, '-l', 'bypass.js']
        
        await update.message.reply_text("🚀 Executing: `" + " ".join(cmd) + "`", 
                                       parse_mode='Markdown')
        
        # Run in background
        process = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )
        
        # Store process for later termination
        if 'processes' not in context.bot_data:
            context.bot_data['processes'] = {}
        context.bot_data['processes'][user_id] = process
        
        # Send initial output
        await asyncio.sleep(2)
        
        # Check if running
        if process.poll() is None:
            await update.message.reply_text("✅ Bypass started successfully!\n\n" +
                                           "📡 *Frida is now active.*\n" +
                                           "⚠️ *Keep this chat open!*\n" +
                                           "Use /stop to terminate.", 
                                           parse_mode='Markdown')
            
            # Monitor output
            asyncio.create_task(monitor_output(update, context, process, user_id))
        else:
            stdout, stderr = process.communicate()
            await update.message.reply_text(f"❌ Process died:\n{stderr}")
            
    except Exception as e:
        await update.message.reply_text(f"❌ Error: {str(e)}")

async def autobypass(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Auto-detect and bypass BGMI."""
    await update.message.reply_text("🤖 Auto-detecting BGMI...")
    
    try:
        # Find BGMI process
        result = subprocess.run(['frida-ps', '-Uai'], 
                              capture_output=True, text=True)
        
        # Search for BGMI
        for line in result.stdout.split('\n'):
            if 'pubg' in line.lower() or 'battlegrounds' in line.lower():
                # Extract PID (first number in line)
                match = re.search(r'^\s*(\d+)', line)
                if match:
                    pid = match.group(1)
                    # Call bypass function
                    context.args = [pid]
                    await bypass_pid(update, context)
                    return
        
        await update.message.reply_text("❌ BGMI not found. Start the game first!")
        
    except Exception as e:
        await update.message.reply_text(f"❌ Auto-detect failed: {str(e)}")

async def stop_bypass(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Stop Frida bypass."""
    user_id = update.effective_user.id
    
    if 'processes' in context.bot_data and user_id in context.bot_data['processes']:
        process = context.bot_data['processes'][user_id]
        process.terminate()
        await update.message.reply_text("🛑 Bypass stopped.")
        del context.bot_data['processes'][user_id]
    else:
        await update.message.reply_text("⚠️ No active bypass session found.")

async def restart_frida(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Restart Frida server."""
    await update.message.reply_text("🔧 Restarting Frida server...")
    
    try:
        # Kill existing frida-server
        subprocess.run(['adb', 'shell', 'su -c "pkill -9 frida-server"'], 
                      capture_output=True)
        
        # Start new one
        subprocess.run(['adb', 'shell', 'su -c "cd /data/local/tmp && nohup ./frida-server > /dev/null 2>&1 &"'],
                      capture_output=True)
        
        await asyncio.sleep(2)
        
        # Verify
        result = subprocess.run(['frida-ps', '-U'], capture_output=True, text=True)
        
        if result.returncode == 0:
            await update.message.reply_text("✅ Frida server restarted successfully!")
        else:
            await update.message.reply_text("❌ Failed to restart. Check ADB connection.")
            
    except Exception as e:
        await update.message.reply_text(f"❌ Error: {str(e)}")

async def monitor_output(update, context, process, user_id):
    """Monitor Frida output and send updates."""
    try:
        # Read output line by line
        for line in iter(process.stdout.readline, ''):
            if line.strip():
                # Send important updates to user
                if 'error' in line.lower() or 'failed' in line.lower():
                    await update.message.reply_text(f"⚠️ `{line.strip()}`", 
                                                   parse_mode='Markdown')
                elif 'bypassed' in line.lower() or 'success' in line.lower():
                    await update.message.reply_text(f"✅ `{line.strip()}`", 
                                                   parse_mode='Markdown')
                    
                # Break if process ended
                if process.poll() is not None:
                    break
    except Exception as e:
        print(f"Monitor error: {e}")

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Show help message."""
    help_text = """
    *Quick Start Guide:*
    
    1. *Make sure:*
       - USB debugging enabled
       - Frida server running on device
       - BGMI installed and running
    
    2. *Basic flow:*
       /list → Find BGMI PID
       /bypass [PID] → Start bypass
       /stop → When done
    
    3. *Auto mode:*
       /autobypass → Auto-detect and bypass
    
    4. *Troubleshooting:*
       /restart → Restart Frida server
    
    *Common PIDs for BGMI:* 18000-19000
    """
    await update.message.reply_text(help_text, parse_mode='Markdown')

async def status(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Check bot and device status."""
    try:
        # Check ADB
        adb_result = subprocess.run(['adb', 'devices'], 
                                   capture_output=True, text=True)
        
        # Check Frida
        frida_result = subprocess.run(['frida-ps', '-U'], 
                                     capture_output=True, text=True)
        
        status_text = "*System Status:*\n"
        
        if "device" in adb_result.stdout:
            status_text += "✅ ADB Connected\n"
        else:
            status_text += "❌ ADB Not Connected\n"
        
        if frida_result.returncode == 0:
            status_text += "✅ Frida Server Running\n"
        else:
            status_text += "❌ Frida Server Error\n"
        
        await update.message.reply_text(status_text, parse_mode='Markdown')
        
    except Exception as e:
        await update.message.reply_text(f"❌ Status check failed: {str(e)}")

def main():
    """Start the bot."""
    # Create application
    app = Application.builder().token(BOT_TOKEN).build()
    
    # Add command handlers
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("list", list_apps))
    app.add_handler(CommandHandler("bypass", bypass_pid))
    app.add_handler(CommandHandler("autobypass", autobypass))
    app.add_handler(CommandHandler("stop", stop_bypass))
    app.add_handler(CommandHandler("restart", restart_frida))
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(CommandHandler("status", status))
    
    # Start bot
    print("🤖 BGMI Bypass Bot is running...")
    print("📱 Use /start in Telegram to begin")
    app.run_polling(allowed_updates=Update.ALL_TYPES)

if __name__ == '__main__':
    main()