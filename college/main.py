import tkinter as tk
from tkinter import messagebox, scrolledtext
import json
import random
import sqlite3
import re
import requests

FAST2SMS_API_KEY = "ZakGjMyszUGNOucV4rmzOJtR7AdkVTXiBwFQTR2HZtPtSAroZ6MQiqKBCgmx"
SENDER_ID = "FOTPSM"  # Default sender id for Fast2OTP


# --- Load Intents from JSON ---
try:
    with open('intents1.json', encoding='utf-8') as file:
        intents = json.load(file)
except FileNotFoundError:
    messagebox.showerror("Missing File", "The 'intents1.json' file is missing.")
    exit()

# --- Database Setup ---
conn = sqlite3.connect("chatbot_users.db")
c = conn.cursor()
c.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT,
        phone TEXT UNIQUE
    )
""")
conn.commit()

# --- OTP Generator ---
def generate_otp():
    return str(random.randint(1000, 9999))

otp_store = {}

# --- Chatbot Response Logic ---
def get_response(user_input):
    for intent in intents["intents"]:
        for pattern in intent["patterns"]:
            if re.search(r'\b' + re.escape(pattern.lower()) + r'\b', user_input.lower()):
                return random.choice(intent["responses"])
    return "Sorry, I didn't understand that. Please ask something else."

# --- Chatbot UI ---
def show_chatbot(user_name):
    def send_message():
        msg = entry_msg.get()
        if msg.strip():
            chat_area.config(state=tk.NORMAL)
            chat_area.insert(tk.END, f"You: {msg}\n", "user")
            response = get_response(msg)
            chat_area.insert(tk.END, f"Bot: {response}\n", "bot")
            chat_area.config(state=tk.DISABLED)
            chat_area.yview(tk.END)
            entry_msg.delete(0, tk.END)
        else:
            messagebox.showinfo("Empty Message", "Please enter a message.")

    bot_win = tk.Tk()
    bot_win.title(f"Welcome, {user_name}")
    bot_win.geometry("600x550")
    bot_win.configure(bg="#1E1E1E")

    chat_area = scrolledtext.ScrolledText(bot_win, wrap=tk.WORD, state=tk.DISABLED,
                                          font=("Segoe UI", 12), bg="#717070", fg="white")
    chat_area.pack(padx=10, pady=10, fill=tk.BOTH, expand=True)
    chat_area.tag_config("user", foreground="cyan")
    chat_area.tag_config("bot", foreground="lightgreen")

    bottom_frame = tk.Frame(bot_win, bg="#1E1E1E")
    bottom_frame.pack(side=tk.BOTTOM, fill=tk.X)

    entry_msg = tk.Entry(bottom_frame, font=("Segoe UI", 12),
                         bg="#2C2C2E", fg="white", insertbackground="white", relief=tk.FLAT)
    entry_msg.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(10, 5), pady=12)

    send_btn = tk.Button(bottom_frame, text="Send", command=send_message,
                         bg="#0A84FF", fg="white", activebackground="#007AFF",
                         relief=tk.FLAT, font=("Segoe UI", 12), padx=20)
    send_btn.pack(side=tk.RIGHT, padx=(5, 10), pady=10)

    bot_win.mainloop()

# --- Login Window ---
def show_login():
    def send_otp():
        name = entry_name.get().strip()
        phone = entry_phone.get().strip()

        if not name or not phone:
            messagebox.showerror("Error", "Please enter both name and phone number.")
            return
        if not phone.isdigit() or len(phone) != 10:
            messagebox.showerror("Error", "Enter a valid 10-digit phone number.")
            return

        otp = generate_otp()
        otp_store[phone] = otp

        # Send OTP using Fast2SMS
        payload = {
            'authorization': FAST2SMS_API_KEY,
            'sender_id': SENDER_ID,
            'message': "190993",
            'route': 'dlt',
            'numbers': phone,
            'flash': '0',
            'variables_values': otp,
        }

        try:
            response = requests.get("https://www.fast2sms.com/dev/bulkV2", params=payload)
            result = response.json()

            if result.get("return") == True:
                messagebox.showinfo("OTP Sent", f"OTP has been sent to {phone}.")
                entry_otp.config(state=tk.NORMAL)
                btn_verify.config(state=tk.NORMAL)
                btn_send_otp.config(state=tk.DISABLED)
            else:
                messagebox.showerror("OTP Error", "Failed to send OTP. Try again.")

        except Exception as e:
            messagebox.showerror("Error", f"Failed to send OTP: {e}")

    def verify_otp():
        name = entry_name.get().strip()
        phone = entry_phone.get().strip()
        entered_otp = entry_otp.get().strip()

        if otp_store.get(phone) == entered_otp:
            try:
                c.execute("INSERT OR IGNORE INTO users (name, phone) VALUES (?, ?)", (name, phone))
                conn.commit()
                messagebox.showinfo("Login Successful", "You have successfully logged in!")
                login_win.destroy()
                show_chatbot(name)
            except Exception as e:
                messagebox.showerror("Database Error", f"An error occurred: {e}")
        else:
            messagebox.showerror("Invalid OTP", "Incorrect OTP entered. Please try again.")

    login_win = tk.Tk()
    login_win.title("User Login")
    login_win.geometry("400x350")
    login_win.configure(bg="#f0f0f0")
    login_win.resizable(False, False)

    tk.Label(login_win, text="Name", bg="#f0f0f0", font=("Arial", 12)).pack(pady=5)
    entry_name = tk.Entry(login_win, font=("Arial", 12))
    entry_name.pack(pady=5)

    tk.Label(login_win, text="Phone Number", bg="#f0f0f0", font=("Arial", 12)).pack(pady=5)
    entry_phone = tk.Entry(login_win, font=("Arial", 12))
    entry_phone.pack(pady=5)

    btn_send_otp = tk.Button(
        login_win, text="Send OTP", font=("Arial", 11),
        bg="#007BFF", fg="white", command=send_otp
    )
    btn_send_otp.pack(pady=10)

    tk.Label(login_win, text="Enter OTP", bg="#f0f0f0", font=("Arial", 12)).pack(pady=5)
    entry_otp = tk.Entry(login_win, font=("Arial", 12), state=tk.DISABLED)
    entry_otp.pack(pady=5)

    btn_verify = tk.Button(
        login_win, text="Verify OTP", font=("Arial", 11),
        bg="green", fg="white", command=verify_otp, state=tk.DISABLED
    )
    btn_verify.pack(pady=10)

    login_win.mainloop()

# --- Start the App ---
if __name__ == "__main__":
    show_login()
