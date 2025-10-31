import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3
from datetime import datetime
import hashlib
import matplotlib.pyplot as plt
from matplotlib import use
use('TkAgg')


# --- Utility ---
def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode()).hexdigest()


# --- Database setup ---
def init_db():
    conn = sqlite3.connect('expenses.db')
    cursor = conn.cursor()

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            is_admin INTEGER NOT NULL DEFAULT 0
        )
    ''')

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS expenses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            date TEXT NOT NULL,
            category TEXT NOT NULL,
            amount REAL NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
    ''')

    # Default admin account
    cursor.execute("SELECT id FROM users WHERE username='admin'")
    if cursor.fetchone() is None:
        cursor.execute(
            "INSERT INTO users (username, password, is_admin) VALUES (?, ?, 1)",
            ("admin", hash_password("admin123"))
        )
        conn.commit()
    conn.close()


# --- Expense Tracker Application ---
class ExpenseTrackerApp:
    def __init__(self, root, user_id, username=None):
        self.root = root
        self.user_id = user_id
        self.username = username or "User"
        self.root.title(f"Expense Tracker - {self.username}")
        self.root.geometry("900x600")
        self.root.configure(bg="#f0f4f7")

        self.build_ui()

    def build_ui(self):
        main_frame = ttk.Frame(self.root, padding="12")
        main_frame.pack(fill=tk.BOTH, expand=True)

        # --- Input Frame ---
        input_frame = ttk.Frame(main_frame)
        input_frame.pack(fill=tk.X, pady=6)
        input_frame.columnconfigure(1, weight=1)
        input_frame.columnconfigure(3, weight=1)

        ttk.Label(input_frame, text="Date:").grid(row=0, column=0, padx=5, pady=5, sticky='w')
        self.date_entry = ttk.Entry(input_frame)
        self.date_entry.grid(row=0, column=1, padx=5, pady=5, sticky='ew')
        self.date_entry.insert(0, datetime.now().strftime('%Y-%m-%d'))

        ttk.Label(input_frame, text="Amount (₹):").grid(row=0, column=2, padx=5, pady=5, sticky='w')
        self.amount_entry = ttk.Entry(input_frame)
        self.amount_entry.grid(row=0, column=3, padx=5, pady=5, sticky='ew')

        ttk.Label(input_frame, text="Category:").grid(row=1, column=0, padx=5, pady=5, sticky='w')
        self.category_combobox = ttk.Combobox(input_frame, values=[
            "Food", "Transport", "Shopping", "Entertainment", "Health", "Utilities", "Other"
        ])
        self.category_combobox.grid(row=1, column=1, padx=5, pady=5, sticky='ew')
        self.category_combobox.set("Food")

        # --- Buttons ---
        btn_frame = ttk.Frame(main_frame)
        btn_frame.pack(pady=6)

        ttk.Button(btn_frame, text="Add Expense", command=self.add_expense).grid(row=0, column=0, padx=8)
        ttk.Button(btn_frame, text="Update Selected", command=self.update_expense).grid(row=0, column=1, padx=8)
        ttk.Button(btn_frame, text="Delete Selected", command=self.delete_expense).grid(row=0, column=2, padx=8)
        ttk.Button(btn_frame, text="Clear Fields", command=self.clear_fields).grid(row=0, column=3, padx=8)
        ttk.Button(btn_frame, text="Show Pie Chart", command=self.show_pie_chart).grid(row=0, column=4, padx=8)

        # --- Treeview ---
        tree_frame = ttk.Frame(main_frame)
        tree_frame.pack(fill=tk.BOTH, expand=True, pady=8)

        self.tree = ttk.Treeview(tree_frame, columns=('ID', 'Date', 'Category', 'Amount'), show='headings')
        self.tree.heading('ID', text='ID')
        self.tree.heading('Date', text='Date')
        self.tree.heading('Category', text='Category')
        self.tree.heading('Amount', text='Amount (₹)')

        self.tree.column('ID', width=50, anchor='center')
        self.tree.column('Date', width=120, anchor='center')
        self.tree.column('Category', width=140, anchor='center')
        self.tree.column('Amount', width=120, anchor='e')

        self.tree.pack(fill=tk.BOTH, expand=True)
        self.tree.bind('<<TreeviewSelect>>', self.on_item_select)

        self.load_expenses()

    def db_connect(self):
        return sqlite3.connect('expenses.db')

    def load_expenses(self):
        for i in self.tree.get_children():
            self.tree.delete(i)
        conn = self.db_connect()
        cursor = conn.cursor()
        cursor.execute("SELECT id, date, category, amount FROM expenses WHERE user_id=? ORDER BY date DESC",
                       (self.user_id,))
        for row in cursor.fetchall():
            self.tree.insert('', 'end', values=row)
        conn.close()

    def add_expense(self):
        date = self.date_entry.get()
        amount = self.amount_entry.get()
        category = self.category_combobox.get()
        if not (date and amount and category):
            messagebox.showerror("Error", "All fields are required.")
            return
        try:
            amount_val = float(amount)
            if amount_val <= 0:
                raise ValueError
        except ValueError:
            messagebox.showerror("Error", "Amount must be a positive number.")
            return
        conn = self.db_connect()
        cursor = conn.cursor()
        cursor.execute("INSERT INTO expenses (user_id, date, category, amount) VALUES (?, ?, ?, ?)",
                       (self.user_id, date, category, amount_val))
        conn.commit()
        conn.close()
        self.load_expenses()
        self.clear_fields()
        messagebox.showinfo("Success", "Expense added successfully!")

    def update_expense(self):
        selected = self.tree.focus()
        if not selected:
            messagebox.showerror("Error", "Select an item to update.")
            return
        expense_id = self.tree.item(selected)['values'][0]
        date = self.date_entry.get()
        amount = self.amount_entry.get()
        category = self.category_combobox.get()
        try:
            amount_val = float(amount)
            if amount_val <= 0:
                raise ValueError
        except ValueError:
            messagebox.showerror("Error", "Invalid amount.")
            return
        conn = self.db_connect()
        cursor = conn.cursor()
        cursor.execute("UPDATE expenses SET date=?, category=?, amount=? WHERE id=? AND user_id=?",
                       (date, category, amount_val, expense_id, self.user_id))
        conn.commit()
        conn.close()
        self.load_expenses()
        messagebox.showinfo("Success", "Expense updated!")

    def delete_expense(self):
        selected = self.tree.focus()
        if not selected:
            messagebox.showerror("Error", "Select an expense to delete.")
            return
        expense_id = self.tree.item(selected)['values'][0]
        if messagebox.askyesno("Confirm", "Delete this expense?"):
            conn = self.db_connect()
            cursor = conn.cursor()
            cursor.execute("DELETE FROM expenses WHERE id=? AND user_id=?", (expense_id, self.user_id))
            conn.commit()
            conn.close()
            self.load_expenses()

    def clear_fields(self):
        self.date_entry.delete(0, tk.END)
        self.date_entry.insert(0, datetime.now().strftime('%Y-%m-%d'))
        self.amount_entry.delete(0, tk.END)
        self.category_combobox.set("Food")

    def on_item_select(self, event):
        selected = self.tree.focus()
        if not selected:
            return
        vals = self.tree.item(selected)['values']
        self.date_entry.delete(0, tk.END)
        self.date_entry.insert(0, vals[1])
        self.category_combobox.set(vals[2])
        self.amount_entry.delete(0, tk.END)
        self.amount_entry.insert(0, vals[3])

    def show_pie_chart(self):
        conn = self.db_connect()
        cursor = conn.cursor()
        cursor.execute("SELECT category, SUM(amount) FROM expenses WHERE user_id=? GROUP BY category", (self.user_id,))
        data = cursor.fetchall()
        conn.close()

        if not data:
            messagebox.showinfo("No Data", "No expenses found to display pie chart.")
            return

        categories = [row[0] for row in data]
        amounts = [row[1] for row in data]

        plt.figure(figsize=(6, 6))
        plt.pie(amounts, labels=categories, autopct='%1.1f%%', startangle=90, wedgeprops={"edgecolor": "white"})
        plt.title(f"Expense Distribution - {self.username}")
        plt.tight_layout()
        plt.show()


# --- Login Window ---
class LoginWindow:
    def __init__(self, root):
        self.root = root
        self.root.title("Login - Expense Tracker")
        self.root.geometry("400x300")
        self.root.configure(bg="#f0f4f7")

        tk.Label(root, text="Username:", bg="#f0f4f7", font=("Arial", 12, "bold")).pack(pady=10)
        self.username_entry = ttk.Entry(root, width=30)
        self.username_entry.pack(pady=5)

        tk.Label(root, text="Password:", bg="#f0f4f7", font=("Arial", 12, "bold")).pack(pady=10)
        self.password_entry = ttk.Entry(root, width=30, show="*")
        self.password_entry.pack(pady=5)

        tk.Button(root, text="Login", command=self.login, bg="#007bff", fg="white", font=("Arial", 12)).pack(pady=10)
        tk.Button(root, text="Register", command=self.register, bg="#28a745", fg="white", font=("Arial", 12)).pack(pady=5)

    def login(self):
        username = self.username_entry.get().strip()
        password = self.password_entry.get().strip()

        if not username or not password:
            messagebox.showerror("Error", "Both fields are required.")
            return

        conn = sqlite3.connect("expenses.db")
        cursor = conn.cursor()
        cursor.execute("SELECT id, password, is_admin FROM users WHERE username=?", (username,))
        user = cursor.fetchone()
        conn.close()

        if not user:
            messagebox.showerror("Error", "User not found.")
            return

        user_id, stored_hash, is_admin = user
        if stored_hash != hash_password(password):
            messagebox.showerror("Error", "Incorrect password.")
            return

        messagebox.showinfo("Welcome", f"Hello {username}!")
        self.root.destroy()
        if is_admin:
            admin_root = tk.Tk()
            AdminWindow(admin_root, user_id, username)
            admin_root.mainloop()
        else:
            user_root = tk.Tk()
            ExpenseTrackerApp(user_root, user_id, username)
            user_root.mainloop()

    def register(self):
        username = self.username_entry.get().strip()
        password = self.password_entry.get().strip()
        if not username or not password:
            messagebox.showerror("Error", "Both fields are required.")
            return

        conn = sqlite3.connect("expenses.db")
        cursor = conn.cursor()
        try:
            cursor.execute("INSERT INTO users (username, password) VALUES (?, ?)",
                           (username, hash_password(password)))
            conn.commit()
            messagebox.showinfo("Success", "Registration successful! You can now login.")
        except sqlite3.IntegrityError:
            messagebox.showerror("Error", "Username already exists.")
        conn.close()


class AdminWindow:
    def __init__(self, root, admin_id, admin_username):
        self.root = root
        self.admin_id = admin_id
        self.admin_username = admin_username
        self.root.title(f"Admin Panel - {self.admin_username}")
        self.root.geometry("1000x600")
        self.root.configure(bg="#f0f4f7")

        tk.Label(root, text=f"Logged in as Admin: {self.admin_username}",
                 font=("Arial", 14, "bold"), bg="#f0f4f7").pack(pady=10)

        # --- User Selection ---
        self.user_selection_frame = ttk.Frame(root)
        self.user_selection_frame.pack(pady=10)

        ttk.Label(self.user_selection_frame, text="Select User:").grid(row=0, column=0, padx=5)
        self.user_combobox = ttk.Combobox(self.user_selection_frame, width=25)
        self.user_combobox.grid(row=0, column=1, padx=5)

        ttk.Button(self.user_selection_frame, text="Load User Data",
                   command=self.load_user_data).grid(row=0, column=2, padx=10)

        ttk.Button(self.user_selection_frame, text="Show User Pie Chart",
                   command=self.show_user_pie_chart).grid(row=0, column=3, padx=10)

        ttk.Button(self.user_selection_frame, text="Show All Users Pie Chart",
                   command=self.show_all_pie).grid(row=0, column=4, padx=10)

        # --- Treeview for user data ---
        self.tree = ttk.Treeview(root, columns=("ID", "Date", "Category", "Amount"), show="headings")
        self.tree.heading("ID", text="ID")
        self.tree.heading("Date", text="Date")
        self.tree.heading("Category", text="Category")
        self.tree.heading("Amount", text="Amount (₹)")
        self.tree.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)

        self.load_user_list()

    # --- Load user list into dropdown ---
    def load_user_list(self):
        conn = sqlite3.connect('expenses.db')
        cursor = conn.cursor()
        cursor.execute("SELECT username FROM users WHERE is_admin=0")
        users = [u[0] for u in cursor.fetchall()]
        conn.close()
        self.user_combobox['values'] = users

    # --- Load selected user's expenses ---
    def load_user_data(self):
        selected_user = self.user_combobox.get().strip()
        if not selected_user:
            messagebox.showerror("Error", "Please select a user.")
            return

        conn = sqlite3.connect('expenses.db')
        cursor = conn.cursor()
        cursor.execute("SELECT id FROM users WHERE username=?", (selected_user,))
        user = cursor.fetchone()
        if not user:
            messagebox.showerror("Error", "User not found.")
            conn.close()
            return
        user_id = user[0]

        cursor.execute("SELECT id, date, category, amount FROM expenses WHERE user_id=? ORDER BY date DESC", (user_id,))
        rows = cursor.fetchall()
        conn.close()

        # Clear previous data
        for i in self.tree.get_children():
            self.tree.delete(i)

        if not rows:
            messagebox.showinfo("Info", f"No expenses found for {selected_user}.")
            return

        for row in rows:
            self.tree.insert('', 'end', values=row)

    # --- Show Pie Chart for selected user ---
    def show_user_pie_chart(self):
        selected_user = self.user_combobox.get().strip()
        if not selected_user:
            messagebox.showerror("Error", "Please select a user first.")
            return

        conn = sqlite3.connect('expenses.db')
        cursor = conn.cursor()
        cursor.execute("SELECT id FROM users WHERE username=?", (selected_user,))
        user = cursor.fetchone()
        if not user:
            messagebox.showerror("Error", "User not found.")
            conn.close()
            return
        user_id = user[0]

        cursor.execute("SELECT category, SUM(amount) FROM expenses WHERE user_id=? GROUP BY category", (user_id,))
        data = cursor.fetchall()
        conn.close()

        if not data:
            messagebox.showinfo("Info", f"No expenses for {selected_user}.")
            return

        categories = [row[0] for row in data]
        amounts = [row[1] for row in data]

        plt.figure(figsize=(6, 6))
        plt.pie(amounts, labels=categories, autopct='%1.1f%%', startangle=90)
        plt.title(f"Expense Distribution - {selected_user}")
        plt.tight_layout()
        plt.show(block=True)

    # --- Show overall pie chart (all users) ---
    def show_all_pie(self):
        conn = sqlite3.connect('expenses.db')
        cursor = conn.cursor()
        cursor.execute("SELECT category, SUM(amount) FROM expenses GROUP BY category")
        data = cursor.fetchall()
        conn.close()

        if not data:
            messagebox.showinfo("No Data", "No expenses found.")
            return

        categories = [row[0] for row in data]
        amounts = [row[1] for row in data]

        plt.figure(figsize=(6, 6))
        plt.pie(amounts, labels=categories, autopct='%1.1f%%', startangle=90)
        plt.title("Overall Expense Distribution (All Users)")
        plt.tight_layout()
        plt.show(block=True)


# --- Main Execution ---
if __name__ == "__main__":
    init_db()
    root = tk.Tk()
    LoginWindow(root)
    root.mainloop()
