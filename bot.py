import os, subprocess, re, socket
from urllib.parse import urlparse
from telegram import Update
from telegram.ext import ApplicationBuilder, MessageHandler, CommandHandler, ContextTypes, filters
import yt_dlp

TOKEN = "9053022548:AAExA6c7pUarviOj-SnGBrTLZO-0X5l34FI"

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "🤖 البوت شغال! الادوات اللي عندك:\n\n"
        "📥 ابعت اي لينك فيديو على طول - يوتيوب / تيك توك / انستا / فيس بوك / اي موقع\n"
        "/nmap 192.168.1.1/24 - يجيبلك كل الاجهزة على شبكتك بالـ IP والماك\n"
        "/scan + اللينك - يفحص اللينك خطر ولا لا\n"
        "/whois + الدومين - يجيب معلومات الموقع\n"
        "/pass + الباسورد - يفحص قوة الباسورد بتاعك\n"
        "/tools - كل ادوات الحماية القانونية"
    )

async def tools(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "🛡️ ادوات الحماية والاختراق الاخلاقي:\n\n"
        "1. nmap - فحص شبكتك انت\n"
        "2. scan - فحص لينكات التصيد\n"
        "3. whois - معرفة صاحب الموقع\n"
        "4. pass - فحص قوة الباسورد\n"
        "5. تحميل الفيديو - بتنزل ب yt-dlp\n\n"
        "كلها قانونية 100% لو بتفحص شبكتك وحاجتك انت بس."
    )

# تحميل فيديو من اي موقع
async def download(update: Update, context: ContextTypes.DEFAULT_TYPE):
    url = update.message.text
    if "http" not in url:
        return
    await update.message.reply_text("بحمّل من اللينك... ⏳")
    ydl_opts = {
        'format': 'best[ext=mp4]/best',
        'outtmpl': 'video.%(ext)s',
        'noplaylist': True,
        'quiet': True,
    }
    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=True)
            title = info.get('title', 'فيديو')[:50]
        # دور على الملف اللي نزل
        for f in os.listdir('.'):
            if f.startswith('video.'):
                await update.message.reply_video(video=open(f, 'rb'), caption=f"✅ {title}")
                os.remove(f)
                return
    except Exception as e:
        await update.message.reply_text(f"مش عارف انزل اللينك ده: {e}\nجرب لينك تاني، او اتأكد ان الفيديو عام مش خاص")

# فحص nmap ويطلع الاجهزة
async def nmap_scan(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text("اكتب كده:\n/nmap 192.168.1.1/24")
        return
    target = context.args[0]
    if not target.startswith(("192.168.", "10.", "172.")):
        await update.message.reply_text("البوت بيفحص شبكتك المحلية بس")
        return
    await update.message.reply_text(f"بفحص الشبكة {target}... ⏳ دي هتاخد 30 ثانية")
    try:
        out = subprocess.check_output(["nmap", "-sn", target], text=True, timeout=90)
        # نضف الناتج ونطلع الاجهزة بس
        devices = re.findall(r'Nmap scan report for .*?\n.*?MAC Address: .*? \((.*?)\)', out, re.DOTALL)
        ips = re.findall(r'Nmap scan report for (.*)', out)
        msg = f"📡 لقيت {len(ips)} جهاز على شبكتك:\n\n"
        for ip in ips:
            msg += f"• {ip}\n"
        msg += "\nلو لقيت IP غريب مش بتاعك، يبقى حد داخل على الواي فاي بتاعك."
        await update.message.reply_text(msg[:3500])
    except Exception as e:
        await update.message.reply_text(f"مشكلة: {e}\nاعمل: pkg install nmap")

# فحص لينك
async def scan_link(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text("/scan https://example.com")
        return
    url = context.args[0]
    parsed = urlparse(url)
    score = 0
    reasons = []
    if parsed.scheme == "http":
        score += 2; reasons.append("مش https")
    if re.match(r'^\d+\.\d+\.\d+\.\d+', parsed.netloc):
        score += 3; reasons.append("IP مش دومين")
    if parsed.netloc in ["bit.ly","tinyurl.com","t.co","cutt.ly"]:
        score += 2; reasons.append("لينك مختصر")
    if any(w in url.lower() for w in ["free","gift","win","verify","login"]):
        score += 1; reasons.append("فيه كلمة تصيد")
    res = "🔴 خطر! متدخلش" if score>=4 else "🟡 مشكوك فيه" if score>=2 else "🟢 شكله آمن"
    await update.message.reply_text(f"{res}\n" + "\n".join(reasons) + "\n\nافحصه كمان على virustotal.com")

# whois
async def whois_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text("/whois google.com")
        return
    domain = context.args[0]
    try:
        out = subprocess.check_output(["whois", domain], text=True, timeout=15)
        await update.message.reply_text(out[:3000])
    except:
        await update.message.reply_text("ركّب whois الاول:\n pkg install whois")

# قوة الباسورد
async def pass_check(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text("/pass الباسورد بتاعك")
        return
    p = context.args[0]
    score = 0
    if len(p) >= 8: score+=1
    if re.search(r'[A-Z]', p): score+=1
    if re.search(r'[a-z]', p): score+=1
    if re.search(r'[0-9]', p): score+=1
    if re.search(r'[^a-zA-Z0-9]', p): score+=1
    levels = ["ضعيف جدا 🔴","ضعيف 🟠","متوسط 🟡","قوي 🟢","قوي جدا ✅"]
    await update.message.reply_text(f"قوة الباسورد: {levels[score]}\nمتشاركش باسوردك الحقيقي مع حد، جرب واحد شبهه.")

app = ApplicationBuilder().token(TOKEN).build()
app.add_handler(CommandHandler("start", start))
app.add_handler(CommandHandler("tools", tools))
app.add_handler(CommandHandler("nmap", nmap_scan))
app.add_handler(CommandHandler("scan", scan_link))
app.add_handler(CommandHandler("whois", whois_cmd))
app.add_handler(CommandHandler("pass", pass_check))
app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, download))
print("البوت شغال...")
app.run_polling()
