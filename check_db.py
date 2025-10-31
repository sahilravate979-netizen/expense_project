import sqlite3
from tabulate import tabulate

# Connect to the existing expenses.db file
conn = sqlite3.connect("expenses.db")
cursor = conn.cursor()

print("\n=== USERS TABLE ===")
cursor.execute("SELECT * FROM users")
users = cursor.fetchall()
print(tabulate(users, headers=["id", "username", "password", "is_admin"], tablefmt="grid"))

print("\n=== EXPENSES TABLE ===")
cursor.execute("SELECT * FROM expenses")
expenses = cursor.fetchall()
print(tabulate(expenses, headers=["id", "user_id", "date", "category", "amount"], tablefmt="grid"))

conn.close()
