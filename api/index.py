import logging
import re
import os
import asyncio
from contextlib import asynccontextmanager # <--- CHANGE 1: Import this
from fastapi import FastAPI, Request, Response
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, ReplyKeyboardMarkup, KeyboardButton, WebAppInfo
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, MessageHandler, filters, ContextTypes
from telegram.constants import ParseMode
from dotenv import load_dotenv

# Load environment variables from .env file for local development
load_dotenv()

# --- Configuration ---
# Get environment variables from Vercel (or your local .env file for testing)
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
TELEGRAM_ADMIN_ID = os.getenv("TELEGRAM_ADMIN_ID")
BLOG_URL = os.getenv("BLOG_URL", "https://sirawdev.com.et/blog")
WEBSITE_URL = os.getenv("WEBSITE_URL", "https://sirawdev.com.et/")
VERCEL_URL = os.getenv("VERCEL_URL") # Vercel provides this automatically when deployed

# --- Bot Setup ---
# Check if the token is loaded before creating the application
if not TELEGRAM_BOT_TOKEN:
    raise ValueError("TELEGRAM_BOT_TOKEN not found. Please set it in your .env file or environment variables.")

# Initialize the Bot and Application
application = Application.builder().token(TELEGRAM_BOT_TOKEN).pool_timeout(60).get_updates_pool_timeout(60).build()

# Enable logging
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s", level=logging.INFO
)
logging.getLogger("httpx").setLevel(logging.WARNING)
logger = logging.getLogger(__name__)


# --- Utility Functions (Your Original Code - No Changes) ---
def get_excerpt(content, length=150):
    clean_content = re.sub('<[^<]+?>', '', content).replace('\n', ' ').strip()
    if len(clean_content) > length:
        excerpt = clean_content[:length]
        last_space = excerpt.rfind(' ')
        return excerpt[:last_space] + '...' if last_space != -1 else excerpt + '...'
    return clean_content

def format_telegram_html(text):
    text = text.replace('<strong>', '<b>').replace('</strong>', '</b>')
    text = text.replace('<em>', '<i>').replace('</em>', '</i>')
    text = text.replace('<u>', '<u>').replace('</u>', '</u>')
    text = text.replace('<code>', '<code>').replace('</code>', '</code>')
    text = text.replace('<pre>', '<pre>').replace('</pre>', '</pre>')
    text = text.replace('<blockquote>', '<blockquote>').replace('</blockquote>', '</blockquote>')
    text = text.replace('<a href="', '<a href="')
    text = re.sub(r'<(?!/?(b|i|u|s|code|pre|a|blockquote|tg-spoiler)\b)[^>]*>', '', text)
    return text

# --- Keyboard Markups (Your Original Code - No Changes) ---
def get_main_menu_reply_keyboard():
    """Creates the persistent keyboard with icons."""
    keyboard = [
        [KeyboardButton("👤 About Me"), KeyboardButton("🛠️ My Services")],
        [KeyboardButton("💼 My Projects"), KeyboardButton("📈 Experience")],
        [KeyboardButton("🎓 Education"), KeyboardButton("💡 Skills")],
        [KeyboardButton("📰 Open Blog"), KeyboardButton("🌐 Visit Website")],
        [KeyboardButton("📞 Contact Me")]
    ]
    return ReplyKeyboardMarkup(keyboard, resize_keyboard=True, input_field_placeholder="Choose an option...")

# --- Command Handlers (Your Original Code - No Changes) ---
async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    welcome_text = """
✨ <b>Welcome to SirawDev's Portfolio Bot!</b> ✨

🎯 <i>Discover my skills, projects, and experience as a Full-Stack Developer</i>

I'm <b>Siraw Tadesse</b>, a passionate Full-Stack Software Developer dedicated to creating innovative digital solutions.

👇 <b>Explore my portfolio using the menu below:</b>
    """
    await update.message.reply_html(
        f"👋 Hi {user.mention_html()}!\n\n{welcome_text}",
        reply_markup=get_main_menu_reply_keyboard()
    )

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    help_text = """
🆘 <b>Help Guide</b>

• Use the menu buttons below to navigate my portfolio
• Type /start to reset to the main menu
• Select any option to learn more about my skills and experience
• Use the Contact Me option to get in touch directly
    """
    await update.message.reply_html(help_text, reply_markup=get_main_menu_reply_keyboard())

# --- Callback Query Handler (Your Original Code - No Changes) ---
async def handle_inline_callbacks(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    if query.data == "show_start_menu":
        await query.message.delete()

# --- Message Handler (Your Original Code - No Changes) ---
async def handle_user_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    # This entire function remains the same
    user_id = update.effective_user.id
    user_name = update.effective_user.full_name
    message_text = update.message.text

    # Contact form logic
    if context.user_data.get('awaiting_contact_message'):
        try:
            admin_message = (
                f"📩 <b>New Contact Message from Bot User:</b>\n\n"
                f"👤 <b>Sender:</b> <a href='tg://user?id={user_id}'>{user_name}</a> (ID: <code>{user_id}</code>)\n"
                f"📝 <b>Message:</b>\n{message_text}"
            )
            await context.bot.send_message(
                chat_id=TELEGRAM_ADMIN_ID,
                text=admin_message,
                parse_mode='HTML'
            )
            await update.message.reply_text(
                "✅ <b>Thank you!</b> Your message has been sent to Siraw. He will get back to you soon.",
                parse_mode='HTML',
                reply_markup=get_main_menu_reply_keyboard()
            )
        except Exception as e:
            logger.error(f"Failed to forward message: {e}")
            await update.message.reply_text(
                "❌ Sorry, something went wrong and I couldn't send your message. Please try again later.",
                reply_markup=get_main_menu_reply_keyboard()
            )
        finally:
            context.user_data.pop('awaiting_contact_message', None)
        return

    # All your other message handlers (About Me, Services, etc.) go here
    # ... (code is identical, so it's omitted for brevity but should be in your file)
    if message_text == "👤 About Me":
        text = """
🌟 <b>About Me</b> 🌟

👋 <i>Hello! I'm Siraw Tadesse</i>, a passionate full stack software developer and information systems graduate from Addis Ababa University.

🚀 I thrive on creating dynamic, user-friendly applications that solve real-world problems. With expertise in both frontend and backend technologies, I deliver comprehensive solutions that drive business success.

💡 My approach combines technical excellence with creative problem-solving to build applications that not only function flawlessly but also provide exceptional user experiences.

📋 <b>Personal Information:</b>
• 🏷️ <b>Name:</b> Siraw Tadesse
• 📧 <b>Email:</b> siraw@sirawdev.com.et / sirawbizutadesse21@gmail.com
• 📞 <b>Phone:</b> (+251) 919-901362
• 📍 <b>Location:</b> Addis Ababa, Ethiopia
• 🚀 <b>Freelance:</b> Available
"""
        await update.message.reply_html(text)

    elif message_text == "🛠️ My Services":
        text = """
🛠️ <b>My Services</b> 🛠️

Here are the services I provide:

🔹 <b>Web Development:</b>
   Custom website development with responsive design, modern frameworks, and optimized performance.

🔹 <b>Mobile Apps:</b>
   Cross-platform mobile applications using React Native for iOS and Android platforms.

🔹 <b>Backend Development:</b>
   Robust backend solutions with Node.js, Django, and Laravel for scalable applications.

🔹 <b>Database Design:</b>
   Efficient database architecture and optimization for high-performance applications.

🔹 <b>Data Analysis:</b>
   Data processing, visualization, and insights using Python and modern analytics tools.

🔹 <b>Bot Development:</b>
   Custom Telegram and Discord bots for automation, notifications, and customer service.
"""
        await update.message.reply_html(text)

    elif message_text == "💼 My Projects":
        text = """
💼 <b>My Projects</b> 💼

Here are some of my recent projects:

1. 🚀 <b>Product Management System</b> (Django)
   A comprehensive system for managing products, inventory, and sales.
   🔗 GitHub: https://github.com/sirawtadesse/django_product_management

2. 📊 <b>Traffic Collision Analysis</b> (Python)
   Data analysis project for identifying patterns in traffic collision data.
   🔗 GitHub: https://github.com/sirawtadesse/Traffic_Collision_Analysis

3. 🛒 <b>Etho Handcrafts</b> (Laravel)
   E-commerce platform for Ethiopian handcrafts.
   🔗 GitHub: https://github.com/sirawtadesse/ethio-handcrafts

4. 🤖 <b>HRMS Telegram Bot</b> (Python)
   Telegram bot for human resource management system.
   🔗 GitHub: https://github.com/sirawtadesse/hr-tg-bot

5. 🚗 <b>Vehicle Insurance MGT System</b> (Nextjs & Django)
   Application for managing vehicle insurance policies.
   🔗 GitHub: https://github.com/sirawtadesse/django-nextjs-project

6. 👥 <b>HRMS - Angular & In-memory Web Api</b> (Angular)
   Human Resource Management System built with Angular.
   🔗 GitHub: https://github.com/sirawtadesse/HRMS-ANGULAR

7. 🎉 <b>Event MGT system</b> (Django)
   Django application for managing events.
   🔗 GitHub: https://github.com/sirawtadesse/Event-django

8. 📚 <b>Ethio-dev Knowledge Mgt Portal</b> (Django)
   Django application for managing Knowledge base.
   🔗 GitHub: https://github.com/sirawtadesse/KM-portal-Django

9. 🌐 <b>My 1st Personal Website</b> (HTML CSS JS)
   My first personal website project.
   🔗 GitHub: https://github.com/sirawtadesse/mypersonalwebsite

10. 🤖 <b>AI Content Generator System</b> (Python/Django)
    Web platform leveraging NLP models for content generation.
    🔗 GitHub: https://github.com/sirawtadesse/Ai_Content_Generator

11. 🚗 <b>Online Car Marketplace</b> (Live Site)
    Full-stack web app for buying/selling vehicles.
    🔗 Visit: https://www.bereket.sirawdev.com.et

12. 💪 <b>Cross-Platform Fitness App</b> (Flutter)
    Mobile app for workout tracking, personalized plans.
    🔗 GitHub: https://github.com/sirawtadesse/fitnessapp-flutter

⭐ Check out my GitHub for more: https://github.com/sirawtadesse/
"""
        await update.message.reply_html(text, disable_web_page_preview=True)

    elif message_text == "📈 Experience":
        text = """
📈 <b>My Professional Experience</b> 📈

💼 <b>ERP Implementer</b>
   🏢 Marakisoft Technologies PLC
   📅 May 2025 - Present
   • System Configuration & Customization
   • Data Migration
   • System Integration
   • Testing & Quality Assurance
   • Training
   • Post-Implementation Support

💼 <b>Full-Stack Software Developer</b>
   🏢 RE Technology Solutions PLC
   📅 Nov 2024 - May 2025
   • Developing and maintaining web applications using Laravel
   • Working with modern frontend technologies

💼 <b>Web Development Project - Django</b>
   🏢 Yenetta Code
   📅 Oct 2023 - Nov 2023
   • Built a comprehensive website using Django
   • Focused on responsive design and backend logic
   • Created excellent user experience

💼 <b>IT Officer Intern</b>
   🏢 Guba Lafto Consulting Architects and Engineers PLC
   📅 July 2023 - Sept 2023
   • Troubleshooting hardware and software issues
   • Installing IP cameras
   • Setting up computer networks
"""
        await update.message.reply_html(text)

    elif message_text == "🎓 Education":
        text = """
🎓 <b>My Education</b> 🎓

📚 <b>Bachelor of Science in Information Systems</b>
   🏫 Addis Ababa University
   🎯 Graduated: 2024
   📍 Location: Addis Ababa, Ethiopia

   Comprehensive program covering:
   • Software Development
   • Database Management
   • Systems Analysis
   • Business Process Design

   🔑 <b>Key Areas:</b>
   • Web Development
   • Database Systems
   • Network Security
   • Business Analysis
"""
        await update.message.reply_html(text)

    elif message_text == "💡 Skills":
        text = """
💡 <b>My Skills</b> 💡

Here's an overview of my technical proficiency:

🟢 <b>HTML, CSS, JS:</b> 95% proficiency
🟢 <b>React.js, Next.js, Angular:</b> 90% proficiency
🟢 <b>Python (Django, Flask):</b> 92% proficiency
🟢 <b>PHP (Laravel):</b> 88% proficiency
🟢 <b>MySQL:</b> 85% proficiency
🟢 <b>Data Analysis (Python):</b> 80% proficiency
🟢 <b>Computer Network Configuration:</b> 75% proficiency
🟢 <b>Telegram Bot Development:</b> 85% proficiency

📊 <i>My skills are continuously evolving as I learn new technologies!</i>
"""
        await update.message.reply_html(text)

    elif message_text == "📰 Open Blog":
        keyboard = [
            [InlineKeyboardButton("🌐 Click to Open Blog", web_app=WebAppInfo(url=BLOG_URL))]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        await update.message.reply_html(
            "📖 <b>Check out my latest articles and insights!</b>\n\nClick the button below to browse my blog:",
            reply_markup=reply_markup
        )

    elif message_text == "🌐 Visit Website":
        keyboard = [
            [InlineKeyboardButton("🚀 Visit My Portfolio", web_app=WebAppInfo(url=WEBSITE_URL))]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        await update.message.reply_html(
            "🌐 <b>Explore my complete portfolio website!</b>\n\nClick the button below to open my main portfolio website:",
            reply_markup=reply_markup
        )

    elif message_text == "📞 Contact Me":
        context.user_data['awaiting_contact_message'] = True
        text = """
📞 <b>Contact Me</b> 📞

I'd love to hear from you! Here's how you can reach me:

📧 <b>Email:</b>
   • siraw@sirawdev.com.et
   • sirawbizutadesse21@gmail.com

📱 <b>Phone:</b> (+251) 919-901362

📍 <b>Location:</b> Addis Ababa, Ethiopia

💬 <b>Send me a message directly through this bot!</b>
   <i>Just type your message now and I'll receive it immediately.</i>

🔗 <b>Follow Me:</b>
   • <a href="http://www.github.com/sirawtadesse/">GitHub</a> 👨‍💻
   • <a href="http://www.linkedin.com/in/sirawtadesse-668088274">LinkedIn</a> 💼
   • <a href="https://t.me/siraw_bizu1">Telegram</a> 📨
   • <a href="https://web.facebook.com/good.goldta">Facebook</a> 👍
"""
        await update.message.reply_html(text, disable_web_page_preview=True)

    else:
        await update.message.reply_html(
            "❓ <b>I'm not sure how to respond to that.</b>\n\nPlease use the menu buttons or /start to begin.",
            reply_markup=get_main_menu_reply_keyboard()
        )


# --- FastAPI Webhook Setup ---
# Add all your handlers to the application
application.add_handler(CommandHandler("start", start_command))
application.add_handler(CommandHandler("help", help_command))
application.add_handler(CallbackQueryHandler(handle_inline_callbacks))
application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_user_message))

async def setup_webhook():
    """This function runs on startup to set the webhook."""
    if VERCEL_URL:
        webhook_url = f"https://{VERCEL_URL}/api/"
        try:
            await application.bot.set_webhook(url=webhook_url, allowed_updates=Update.ALL_TYPES)
            logger.info(f"Webhook set to {webhook_url}")
        except Exception as e:
            logger.error(f"Failed to set webhook: {e}")
    else:
        logger.info("VERCEL_URL not found, skipping webhook setup. Running in local mode.")

@asynccontextmanager # <--- CHANGE 2: Add this decorator
async def lifespan(app: FastAPI):
    """The lifespan context manager."""
    await setup_webhook()
    yield
    # No cleanup needed in this case

app = FastAPI(lifespan=lifespan) # <--- CHANGE 3: Pass lifespan here

# The line `app.router.lifespan_context = lifespan` has been removed.

@app.post("/api/")
async def telegram_webhook(request: Request):
    """Handles incoming Telegram updates."""
    try:
        data = await request.json()
        update = Update.de_json(data, application.bot)
        await application.process_update(update)
        return Response(status_code=200)
    except Exception as e:
        logger.error(f"Error processing update: {e}")
        return Response(status_code=500)

@app.get("/")
def health_check():
    """A simple endpoint to confirm the server is running."""
    return {"status": "ok", "message": "Bot is running"}