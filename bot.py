from reportlab.platypus import SimpleDocTemplate, Table, TableStyle
from reportlab.lib import colors
import sqlite3
from datetime import datetime, timedelta
import telebot
import os

TOKEN = os.getenv("BOT_TOKEN")

if not TOKEN:
    raise ValueError("BOT_TOKEN environment variable not set.")

# Database Setup
conn = sqlite3.connect('intern_diary.db', check_same_thread=False)
cursor = conn.cursor()

cursor.execute('''
CREATE TABLE IF NOT EXISTS logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    work TEXT,
    date TEXT
)
''')

conn.commit()

bot = telebot.TeleBot(TOKEN)

#start
@bot.message_handler(commands=['start'])
def start(message):
    bot.reply_to(
        message,
        f"""
📚 Welcome to InternDiaryBot!

Hello {message.from_user.first_name}! 👋

I will help you maintain your internship diary.

Available Commands:

/log - Save today's work
/today - View today's entries
/week - View weekly entries
/list - View all entries
/delete - Delete an entry
/summary - Generate weekly summary
/pdf - Download logbook PDF
/stats - View your statistics
🚀 More features coming soon!
"""
    )
#log
@bot.message_handler(commands=['log'])
def log_work(message):

    work = message.text.replace('/log', '').strip()

    if not work:
        bot.reply_to(
            message,
            "❌ Please enter your work.\n\nExample:\n/log Learned Linux commands"
        )
        return

    date = datetime.now().strftime("%d-%m-%Y")

    cursor.execute(
        "INSERT INTO logs (user_id, work, date) VALUES (?, ?, ?)",
        (message.from_user.id, work, date)
    )

    conn.commit()

    bot.reply_to(message, "✅ Internship entry saved successfully!")

#TODAY
@bot.message_handler(commands=['today'])
def today_entries(message):

    date = datetime.now().strftime("%d-%m-%Y")

    cursor.execute(
        "SELECT work FROM logs WHERE user_id=? AND date=?",
        (message.from_user.id, date)
    )

    entries = cursor.fetchall()

    if entries:

        text = f"📅 Today's Entries ({date})\n\n"

        for i, entry in enumerate(entries, start=1):
            text += f"{i}. {entry[0]}\n"

    else:
        text = "❌ No entries found for today."

    bot.send_message(message.chat.id, text)

#week
@bot.message_handler(commands=['week'])
def weekly_entries(message):

    user_id = message.from_user.id

    today = datetime.now()

    report = "📅 Weekly Internship Report\n\n"

    found = False

    for i in range(7):

        date = (today - timedelta(days=i)).strftime("%d-%m-%Y")

        cursor.execute(
            "SELECT work FROM logs WHERE user_id=? AND date=?",
            (user_id, date)
        )

        entries = cursor.fetchall()

        if entries:

            found = True

            report += f"📌 {date}\n"

            for entry in entries:
                report += f"• {entry[0]}\n"

            report += "\n"

    if not found:
        report = "❌ No entries found for the last 7 days."

    bot.send_message(message.chat.id, report)

#summary
@bot.message_handler(commands=['summary'])
def weekly_summary(message):

    user_id = message.from_user.id
    today = datetime.now()

    activities = []

    for i in range(7):

        date = (today - timedelta(days=i)).strftime("%d-%m-%Y")

        cursor.execute(
            "SELECT work FROM logs WHERE user_id=? AND date=?",
            (user_id, date)
        )

        entries = cursor.fetchall()

        for entry in entries:
            activities.append(entry[0])

    if not activities:

        bot.reply_to(
            message,
            "❌ No entries found for the last 7 days."
        )

        return

    summary = (
        "📝 Weekly Summary\n\n"
        "During this week, the intern worked on the following activities:\n\n"
    )

    for activity in activities:
        summary += f"• {activity}\n"

    summary += (
        "\nOverall, the intern actively participated "
        "in practical learning activities and enhanced "
        "their technical skills throughout the week."
    )

    bot.send_message(message.chat.id, summary)

#list
@bot.message_handler(commands=['list'])
def list_entries(message):

    user_id = message.from_user.id

    cursor.execute(
        "SELECT id, date, work FROM logs WHERE user_id=? ORDER BY id",
        (user_id,)
    )

    entries = cursor.fetchall()

    if not entries:

        bot.reply_to(message, "❌ No entries found.")
        return

    text = "📋 Your Internship Entries\n\n"

    for entry_id, date, work in entries:

        text += (
            f"🆔 {entry_id}\n"
            f"📅 {date}\n"
            f"📝 {work}\n\n"
        )

    bot.send_message(message.chat.id, text)

#delete
@bot.message_handler(commands=['delete'])
def delete_entry(message):

    parts = message.text.split()

    if len(parts) != 2:

        bot.reply_to(
            message,
            "❌ Usage:\n/delete ENTRY_ID\n\nExample:\n/delete 5"
        )

        return

    try:

        entry_id = int(parts[1])

    except ValueError:

        bot.reply_to(message, "❌ Please enter a valid entry ID.")
        return

    cursor.execute(
        "SELECT id FROM logs WHERE id=? AND user_id=?",
        (entry_id, message.from_user.id)
    )

    result = cursor.fetchone()

    if not result:

        bot.reply_to(message, "❌ Entry not found.")
        return

    cursor.execute(
        "DELETE FROM logs WHERE id=?",
        (entry_id,)
    )

    conn.commit()

    bot.reply_to(message, "✅ Entry deleted successfully!")
#stats
@bot.message_handler(commands=['stats'])
def show_stats(message):

    user_id = message.from_user.id

    # Total entries
    cursor.execute(
        "SELECT COUNT(*) FROM logs WHERE user_id=?",
        (user_id,)
    )

    total_entries = cursor.fetchone()[0]

    if total_entries == 0:

        bot.reply_to(
            message,
            "❌ No internship entries found."
        )

        return

    # Unique days logged
    cursor.execute(
        "SELECT COUNT(DISTINCT date) FROM logs WHERE user_id=?",
        (user_id,)
    )

    total_days = cursor.fetchone()[0]

    # Average entries per day
    average = total_entries / total_days

    # Most active day
    cursor.execute(
        """
        SELECT date, COUNT(*) as total
        FROM logs
        WHERE user_id=?
        GROUP BY date
        ORDER BY total DESC
        LIMIT 1
        """,
        (user_id,)
    )

    active_day = cursor.fetchone()

    stats = (
        "📊 <b>InternDiaryBot Statistics</b>\n\n"
        f"📝 <b>Total Entries:</b> {total_entries}\n"
        f"📅 <b>Days Logged:</b> {total_days}\n"
        f"📈 <b>Average Entries/Day:</b> {average:.2f}\n"
        f"🔥 <b>Most Active Day:</b> {active_day[0]} "
        f"({active_day[1]} entries)\n\n"
        "🚀 Keep up the great work!"
    )

    bot.send_message(
        message.chat.id,
        stats,
        parse_mode="HTML"
    )

#pdf
@bot.message_handler(commands=['pdf'])
def generate_pdf(message):

    user_id = message.from_user.id

    cursor.execute(
        "SELECT date, work FROM logs WHERE user_id=? ORDER BY id",
        (user_id,)
    )

    entries = cursor.fetchall()

    if not entries:
        bot.reply_to(message, "❌ No internship entries found.")
        return

    filename = f"Internship_Logbook_{user_id}.pdf"

    doc = SimpleDocTemplate(filename)

    data = [["Date", "Work Done"]]

    for date, work in entries:
        data.append([date, work])

    table = Table(data, colWidths=[100, 350])

    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),

        ('GRID', (0, 0), (-1, -1), 1, colors.black),

        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),

        ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
    ]))

    doc.build([table])

    try:
        with open(filename, 'rb') as pdf:
            bot.send_document(
            message.chat.id,
            pdf,
            caption="📄 Your Internship Logbook"
        )
    finally:
     if os.path.exists(filename):
        os.remove(filename)


if __name__ == "__main__":

    if not TOKEN:
        raise ValueError("BOT_TOKEN environment variable not set.")

    print("InternDiaryBot is running...")

    bot.infinity_polling(skip_pending=True)