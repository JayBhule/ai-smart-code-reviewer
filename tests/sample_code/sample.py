# tests/sample_code/sample.py
"""
Sample Python file with INTENTIONAL bugs and issues.
Use this to test the AI Code Reviewer.

Issues in this file:
1. Undefined variable 'reslt' (typo) - Line ~30
2. Division by zero possibility - Line ~35
3. SQL injection vulnerability - Line ~45
4. No error handling in file read - Line ~52
5. Hardcoded credentials - Line ~20
6. Poor variable naming (a, b, c)
7. Missing type hints
8. Function does too many things (violates SRP)
"""

import os
import sqlite3

# ❌ SECURITY ISSUE: Hardcoded credentials (CWE-798)
DB_PASSWORD = "admin123"
API_KEY = "sk-hardcoded-key-12345"

# ❌ BUG: No input validation
def calculate_average(numbers):
    total = 0
    for n in numbers:
        total += n
    # ❌ BUG: Will crash if numbers is empty (ZeroDivisionError)
    avg = total / len(numbers)
    # ❌ BUG: Typo - 'reslt' is undefined, should be 'result'
    reslt = avg * 100
    return avg

# ❌ SECURITY: SQL Injection vulnerability (CWE-89)
def get_user(username):
    conn = sqlite3.connect("users.db")
    cursor = conn.cursor()
    # ❌ Never concatenate user input into SQL queries!
    query = "SELECT * FROM users WHERE username = '" + username + "'"
    cursor.execute(query)
    return cursor.fetchone()

# ❌ BUG: No error handling for file operations
def read_config(filename):
    # This will crash if file doesn't exist - no try/except
    f = open(filename, "r")
    data = f.read()
    # ❌ BUG: File handle never closed (resource leak)
    return data

# ❌ PERFORMANCE: Inefficient - creates new list every iteration
def find_duplicates(items):
    duplicates = []
    for i in range(len(items)):
        for j in range(len(items)):  # O(n²) - should use a set
            if i != j and items[i] == items[j]:
                if items[i] not in duplicates:
                    duplicates.append(items[i])
    return duplicates

# ❌ READABILITY: Terrible variable names, no comments
def proc(a, b, c):
    x = a * b
    y = x + c
    z = y / a
    return z

# ❌ BUG: Mutating default mutable argument
def add_item(item, lst=[]):
    lst.append(item)
    return lst

if __name__ == "__main__":
    # Test with empty list - will crash!
    # print(calculate_average([]))

    numbers = [10, 20, 30, 40, 50]
    print(f"Average: {calculate_average(numbers)}")
    print(f"Duplicates: {find_duplicates([1, 2, 2, 3, 3, 3])}")
