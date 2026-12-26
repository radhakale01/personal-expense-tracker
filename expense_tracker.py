
from datetime import date, datetime
import json
import os
import csv
import matplotlib.pyplot as plt
import hashlib
import secrets
import hmac
import getpass
import sys
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak

FILE_NAME = "expense_data.json"
BUDGET_FILE = "monthly_budget.json"
SAVINGS_FILE = "savings_goal.json"
PASSWORD_FILE = "password.json"

transactions = []


# 1. Password Protection
def authenticate():

    # First-time password setup
    if not os.path.exists(PASSWORD_FILE):

        print("\n===== CREATE YOUR PASSWORD =====")

        while True:
            password = getpass.getpass("Create password: ")

            if len(password) < 6:
                print("Password must contain at least 6 characters.")
                continue

            confirm_password = getpass.getpass(
                "Confirm password: "
            )

            if password != confirm_password:
                print("Passwords do not match. Try again.")
                continue

            salt = secrets.token_bytes(16)

            password_hash = hashlib.pbkdf2_hmac(
                "sha256",
                password.encode(),
                salt,
                600000
            )

            password_data = {
                "salt": salt.hex(),
                "password_hash": password_hash.hex()
            }

            with open(PASSWORD_FILE, "w") as file:
                json.dump(password_data, file, indent=4)

            print("\nPassword created successfully!")
            return True

    # Existing password verification
    try:
        with open(PASSWORD_FILE, "r") as file:
            password_data = json.load(file)

        salt = bytes.fromhex(password_data["salt"])
        stored_hash = bytes.fromhex(
            password_data["password_hash"]
        )

    except (OSError, ValueError, KeyError, TypeError):
        print("Password file is invalid or damaged.")
        return False

    print("\n===== PERSONAL EXPENSE TRACKER LOGIN =====")

    for attempt in range(3):

        password = getpass.getpass("Enter your password: ")

        entered_hash = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode(),
            salt,
            600000
        )

        if hmac.compare_digest(entered_hash, stored_hash):
            print("\nLogin successful! Welcome.")
            return True

        remaining = 2 - attempt

        if remaining > 0:
            print("\nIncorrect password!")
            print("Attempts remaining:", remaining)

    print("\nAccess denied! Too many incorrect attempts.")
    return False


# 2. Load Existing Data
def load_data():
    global transactions

    if os.path.exists(FILE_NAME):
        try:
            with open(FILE_NAME, "r") as file:
                transactions = json.load(file)

            if not isinstance(transactions, list):
                transactions = []

        except (json.JSONDecodeError, OSError):
            transactions = []


# 3. Save Data
def save_data():
    with open(FILE_NAME, "w") as file:
        json.dump(transactions, file, indent=4)


# 4. Amount Validation
def get_amount(message):

    while True:
        try:
            amount = float(input(message))

            if amount <= 0:
                print("Amount must be greater than zero!")
            else:
                return amount

        except ValueError:
            print("Invalid input! Enter a valid number.")


# 5. Category Selection
def get_category():

    print("\nSelect Category:")
    print("1. Food")
    print("2. Shopping")
    print("3. Travel")
    print("4. Education")
    print("5. Bills")
    print("6. Other")

    categories = {
        "1": "Food",
        "2": "Shopping",
        "3": "Travel",
        "4": "Education",
        "5": "Bills",
        "6": "Other"
    }

    while True:
        choice = input("Enter category number: ")

        if choice in categories:
            return categories[choice]

        print("Invalid category! Try again.")


# 6. Category-Wise Expense Analysis
def category_analysis():

    category_totals = {}

    for t in transactions:
        if t["type"] == "Expense":

            category = t["category"]

            category_totals[category] = (
                category_totals.get(category, 0) + t["amount"]
            )

    print("\n===== CATEGORY-WISE EXPENSE REPORT =====")

    if not category_totals:
        print("No expenses found.")
        return

    for category, amount in category_totals.items():
        print(category, ": ₹", amount)

    highest = max(category_totals, key=category_totals.get)

    print("\nHighest Spending Category:", highest)
    print("Amount Spent: ₹", category_totals[highest])


# 7. Monthly Expense Report
def monthly_report():

    monthly_data = {}

    for t in transactions:

        try:
            transaction_date = datetime.strptime(
                t["date"], "%d-%m-%Y"
            )
        except (ValueError, KeyError, TypeError):
            continue

        month_year = transaction_date.strftime("%m-%Y")

        if month_year not in monthly_data:
            monthly_data[month_year] = {
                "income": 0,
                "expense": 0
            }

        if t["type"] == "Income":
            monthly_data[month_year]["income"] += t["amount"]

        elif t["type"] == "Expense":
            monthly_data[month_year]["expense"] += t["amount"]

    print("\n===== MONTHLY EXPENSE REPORT =====")

    if not monthly_data:
        print("No monthly records found.")
        return

    for month, data in sorted(monthly_data.items()):

        month_name = datetime.strptime(
            month, "%m-%Y"
        ).strftime("%B %Y")

        print("\nMonth:", month_name)
        print("Income: ₹", data["income"])
        print("Expenses: ₹", data["expense"])
        print("Balance: ₹", data["income"] - data["expense"])


# 8. Graphical Expense Dashboard
def expense_dashboard():

    category_totals = {}
    monthly_expenses = {}

    total_income = 0
    total_expense = 0

    for t in transactions:

        amount = t["amount"]

        if t["type"] == "Income":
            total_income += amount

        elif t["type"] == "Expense":

            total_expense += amount

            category = t["category"]

            category_totals[category] = (
                category_totals.get(category, 0) + amount
            )

            try:
                month = datetime.strptime(
                    t["date"], "%d-%m-%Y"
                ).strftime("%b %Y")

                monthly_expenses[month] = (
                    monthly_expenses.get(month, 0) + amount
                )

            except (ValueError, KeyError, TypeError):
                continue

    if not transactions:
        print("No transactions available.")
        return

    fig, axes = plt.subplots(1, 3, figsize=(16, 5))

    fig.suptitle(
        "PERSONAL EXPENSE TRACKER DASHBOARD",
        fontsize=16,
        fontweight="bold"
    )

    if category_totals:
        axes[0].pie(
            category_totals.values(),
            labels=category_totals.keys(),
            autopct="%1.1f%%",
            startangle=90
        )
    else:
        axes[0].text(
            0.5, 0.5, "No Expenses",
            ha="center", va="center"
        )

    axes[0].set_title("Category-wise Expenses")

    axes[1].bar(
        ["Income", "Expenses"],
        [total_income, total_expense]
    )

    axes[1].set_title("Income vs Expenses")
    axes[1].set_ylabel("Amount (₹)")

    if monthly_expenses:
        axes[2].bar(
            list(monthly_expenses.keys()),
            list(monthly_expenses.values())
        )

        axes[2].tick_params(axis="x", rotation=45)

    else:
        axes[2].text(
            0.5, 0.5, "No Expenses",
            ha="center", va="center"
        )

    axes[2].set_title("Monthly Expenses")
    axes[2].set_ylabel("Amount (₹)")

    plt.tight_layout()
    plt.show()


# 9. Edit Transaction
def edit_transaction():

    print("\n===== EDIT TRANSACTION =====")

    if not transactions:
        print("No transactions available to edit.")
        return

    for i, t in enumerate(transactions, start=1):

        print(
            i, ".", t["type"],
            "| ₹", t["amount"],
            "|", t["category"],
            "|", t["date"]
        )

    try:
        number = int(input("\nEnter transaction number to edit: "))

        if number < 1 or number > len(transactions):
            print("Invalid transaction number!")
            return

    except ValueError:
        print("Please enter a valid number!")
        return

    transaction = transactions[number - 1]

    print("\nSelected Transaction:")
    print(transaction)

    print("\nWhat do you want to edit?")
    print("1. Amount")
    print("2. Category")
    print("3. Date")
    print("4. Transaction Type")

    choice = input("Enter your choice: ")

    if choice == "1":

        transaction["amount"] = get_amount(
            "Enter new amount: "
        )

    elif choice == "2":

        if transaction["type"] == "Income":
            print("Income category cannot be changed.")
            return

        transaction["category"] = get_category()

    elif choice == "3":

        while True:

            new_date = input("Enter new date (DD-MM-YYYY): ")

            try:
                datetime.strptime(new_date, "%d-%m-%Y")
                transaction["date"] = new_date
                break

            except ValueError:
                print("Invalid date format! Try again.")

    elif choice == "4":

        print("1. Income")
        print("2. Expense")

        type_choice = input("Select new type: ")

        if type_choice == "1":

            transaction["type"] = "Income"
            transaction["category"] = "Income"

        elif type_choice == "2":

            transaction["type"] = "Expense"
            transaction["category"] = get_category()

        else:
            print("Invalid choice!")
            return

    else:
        print("Invalid choice!")
        return

    save_data()

    print("\nTransaction updated successfully!")


# 10. Delete Transaction
def delete_transaction():

    print("\n===== DELETE TRANSACTION =====")

    if not transactions:
        print("No transactions available to delete.")
        return

    for i, t in enumerate(transactions, start=1):

        print(
            i, ".", t["type"],
            "| ₹", t["amount"],
            "|", t["category"],
            "|", t["date"]
        )

    try:
        number = int(input("\nEnter transaction number to delete: "))

        if number < 1 or number > len(transactions):
            print("Invalid transaction number!")
            return

    except ValueError:
        print("Please enter a valid number!")
        return

    print("\nSelected Transaction:")
    print(transactions[number - 1])

    confirm = input("Are you sure you want to delete? (yes/no): ")

    if confirm.lower() == "yes":

        transactions.pop(number - 1)
        save_data()

        print("Transaction deleted successfully!")

    else:
        print("Deletion cancelled.")


# 11. Search Transactions
def search_transactions():

    print("\n===== SEARCH TRANSACTIONS =====")

    print("1. Search by Category")
    print("2. Search by Transaction Type")
    print("3. Search by Date")

    choice = input("Enter your choice: ")

    results = []

    if choice == "1":

        category = input(
            "Enter category: "
        ).strip().lower()

        results = [
            t for t in transactions
            if t["category"].lower() == category
        ]

    elif choice == "2":

        transaction_type = input(
            "Enter Income or Expense: "
        ).strip().lower()

        results = [
            t for t in transactions
            if t["type"].lower() == transaction_type
        ]

    elif choice == "3":

        search_date = input("Enter date (DD-MM-YYYY): ")

        try:
            datetime.strptime(search_date, "%d-%m-%Y")

        except ValueError:
            print("Invalid date format!")
            return

        results = [
            t for t in transactions
            if t["date"] == search_date
        ]

    else:
        print("Invalid choice!")
        return

    print("\n===== SEARCH RESULTS =====")

    if not results:
        print("No matching transactions found.")

    else:
        for t in results:

            print(
                t["type"],
                "| ₹", t["amount"],
                "|", t["category"],
                "|", t["date"]
            )


# 12. Export Transactions to CSV
def export_to_csv():

    print("\n===== EXPORT TRANSACTIONS =====")

    if not transactions:
        print("No transactions available to export.")
        return

    with open(
        "transactions_report.csv",
        "w",
        newline="",
        encoding="utf-8"
    ) as file:

        writer = csv.writer(file)

        writer.writerow([
            "Transaction Type",
            "Amount",
            "Category",
            "Date"
        ])

        for t in transactions:

            writer.writerow([
                t["type"],
                t["amount"],
                t["category"],
                t["date"]
            ])

    print("Transactions exported successfully!")
    print("File created: transactions_report.csv")


# 13. Monthly Budget Management
def monthly_budget():

    print("\n===== MONTHLY BUDGET MANAGEMENT =====")

    budget_data = {}

    if os.path.exists(BUDGET_FILE):

        try:
            with open(BUDGET_FILE, "r") as file:
                budget_data = json.load(file)

        except (json.JSONDecodeError, OSError):
            budget_data = {}

    current_month = date.today().strftime("%m-%Y")

    print("1. Set or Update Monthly Budget")
    print("2. View Monthly Budget Status")

    choice = input("Enter your choice: ")

    if choice == "1":

        budget = get_amount("Enter your monthly budget: ₹")

        budget_data[current_month] = budget

        with open(BUDGET_FILE, "w") as file:
            json.dump(budget_data, file, indent=4)

        print("Monthly budget saved successfully!")

    elif choice == "2":

        if current_month not in budget_data:
            print("No budget set for this month.")
            return

        total_expenses = 0

        for t in transactions:

            try:
                transaction_date = datetime.strptime(
                    t["date"], "%d-%m-%Y"
                )

            except (ValueError, KeyError, TypeError):
                continue

            if (
                transaction_date.strftime("%m-%Y") == current_month
                and t["type"] == "Expense"
            ):
                total_expenses += t["amount"]

        budget = budget_data[current_month]
        remaining = budget - total_expenses

        month_name = date.today().strftime("%B %Y")

        print("\n===== MONTHLY BUDGET STATUS =====")
        print("Month:", month_name)
        print("Monthly Budget: ₹", budget)
        print("Total Expenses: ₹", total_expenses)
        print("Remaining Budget: ₹", remaining)

        if remaining > 0:
            print("\nYou are within your monthly budget!")

        elif remaining == 0:
            print("\nYou have used your entire monthly budget!")

        else:
            print("\nWarning! You have exceeded your monthly budget!")

    else:
        print("Invalid choice!")


# 14. Savings Goal Tracker
def savings_goal_tracker():

    print("\n===== SAVINGS GOAL TRACKER =====")

    savings_data = {
        "goal": 0,
        "saved": 0
    }

    if os.path.exists(SAVINGS_FILE):

        try:
            with open(SAVINGS_FILE, "r") as file:
                loaded_data = json.load(file)

            if isinstance(loaded_data, dict):
                savings_data.update(loaded_data)

        except (json.JSONDecodeError, OSError):
            pass

    while True:

        print("\n1. Set or Update Savings Goal")
        print("2. Update Saved Amount")
        print("3. View Savings Progress")
        print("4. Back to Main Menu")

        choice = input("Enter your choice: ")

        if choice == "1":

            goal = get_amount(
                "Enter your savings goal amount: ₹"
            )

            savings_data["goal"] = goal

            with open(SAVINGS_FILE, "w") as file:
                json.dump(savings_data, file, indent=4)

            print("Savings goal saved successfully!")

        elif choice == "2":

            if savings_data["goal"] <= 0:
                print("Please set a savings goal first.")
                continue

            saved = get_amount(
                "Enter your total saved amount: ₹"
            )

            savings_data["saved"] = saved

            with open(SAVINGS_FILE, "w") as file:
                json.dump(savings_data, file, indent=4)

            print("Saved amount updated successfully!")

        elif choice == "3":

            goal = savings_data["goal"]
            saved = savings_data["saved"]

            print("\n===== YOUR SAVINGS PROGRESS =====")
            print("Savings Goal: ₹", goal)
            print("Amount Saved: ₹", saved)

            remaining = max(goal - saved, 0)

            print("Remaining Amount: ₹", remaining)

            if goal > 0:

                progress = min((saved / goal) * 100, 100)

                print(f"Savings Progress: {progress:.2f}%")

                if saved >= goal:
                    print("Congratulations! You achieved your savings goal!")

                else:
                    print("Keep saving! You are making progress.")

            else:
                print("Please set a savings goal first.")

        elif choice == "4":
            break

        else:
            print("Invalid choice! Try again.")


# 15. Income vs Expense Analysis
def income_expense_analysis():

    total_income = sum(
        t["amount"] for t in transactions
        if t["type"] == "Income"
    )

    total_expense = sum(
        t["amount"] for t in transactions
        if t["type"] == "Expense"
    )

    net_savings = total_income - total_expense

    print("\n===== INCOME VS EXPENSE ANALYSIS =====")

    print("Total Income: ₹", total_income)
    print("Total Expenses: ₹", total_expense)
    print("Net Savings: ₹", net_savings)

    if total_income > 0:

        savings_percentage = (
            net_savings / total_income
        ) * 100

        print(
            f"Savings Percentage: {savings_percentage:.2f}%"
        )

    else:
        print("Savings Percentage: Not available")

    if net_savings > 0:
        print("Financial Status: You are saving money!")

    elif net_savings == 0:
        print("Financial Status: Income and expenses are equal.")

    else:
        print("Financial Status: Your expenses exceed your income!")

    labels = ["Income", "Expenses"]
    values = [total_income, total_expense]

    plt.figure(figsize=(7, 5))
    plt.bar(labels, values)
    plt.title("Income vs Expenses Analysis")
    plt.ylabel("Amount (₹)")
    plt.show()




# 16. Generate PDF Report
def generate_pdf_report():

    print("\n===== GENERATE PDF REPORT =====")

    total_income = sum(
        float(t.get("amount", 0))
        for t in transactions
        if t.get("type") == "Income"
    )

    total_expense = sum(
        float(t.get("amount", 0))
        for t in transactions
        if t.get("type") == "Expense"
    )

    balance = total_income - total_expense

    category_totals = {}
    for t in transactions:
        if t.get("type") == "Expense":
            category = t.get("category", "Other")
            category_totals[category] = (
                category_totals.get(category, 0) + float(t.get("amount", 0))
            )

    pdf_file = "expense_report.pdf"

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "ReportTitle",
        parent=styles["Title"],
        alignment=TA_CENTER,
        fontSize=18,
        spaceAfter=8
    )
    subtitle_style = ParagraphStyle(
        "ReportSubtitle",
        parent=styles["Normal"],
        alignment=TA_CENTER,
        fontSize=9,
        textColor=colors.grey,
        spaceAfter=18
    )
    section_style = ParagraphStyle(
        "SectionHeading",
        parent=styles["Heading2"],
        fontSize=13,
        spaceBefore=12,
        spaceAfter=8
    )

    document = SimpleDocTemplate(
        pdf_file,
        pagesize=A4,
        rightMargin=35,
        leftMargin=35,
        topMargin=40,
        bottomMargin=40
    )

    story = []
    story.append(Paragraph("PERSONAL EXPENSE TRACKER", title_style))
    story.append(Paragraph(
        "Financial Report | Generated on " + datetime.now().strftime("%d-%m-%Y %I:%M %p"),
        subtitle_style
    ))

    story.append(Paragraph("Financial Summary", section_style))
    summary_data = [
        ["Description", "Amount"],
        ["Total Income", f"INR {total_income:,.2f}"],
        ["Total Expenses", f"INR {total_expense:,.2f}"],
        ["Remaining Balance", f"INR {balance:,.2f}"]
    ]
    summary_table = Table(summary_data, colWidths=[260, 220])
    summary_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#263A5B")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("BACKGROUND", (0, 1), (-1, -1), colors.whitesmoke),
        ("PADDING", (0, 0), (-1, -1), 8),
        ("ALIGN", (1, 1), (1, -1), "RIGHT")
    ]))
    story.append(summary_table)

    story.append(Paragraph("Category-Wise Expense Summary", section_style))
    category_data = [["Category", "Total Expense"]]
    for category, amount in sorted(category_totals.items()):
        category_data.append([str(category), f"INR {amount:,.2f}"])

    if not category_totals:
        category_data.append(["No expenses recorded", "INR 0.00"])

    category_table = Table(category_data, colWidths=[260, 220], repeatRows=1)
    category_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#263A5B")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("PADDING", (0, 0), (-1, -1), 7),
        ("ALIGN", (1, 1), (1, -1), "RIGHT")
    ]))
    story.append(category_table)

    story.append(Paragraph("Complete Transaction History", section_style))
    transaction_data = [["No.", "Type", "Amount", "Category", "Date"]]

    for index, t in enumerate(transactions, start=1):
        transaction_data.append([
            str(index),
            str(t.get("type", "N/A")),
            f"INR {float(t.get('amount', 0)):,.2f}",
            str(t.get("category", "N/A")),
            str(t.get("date", "N/A"))
        ])

    if not transactions:
        transaction_data.append(["-", "No transactions recorded", "-", "-", "-"])

    transaction_table = Table(
        transaction_data,
        colWidths=[30, 75, 105, 125, 90],
        repeatRows=1
    )
    transaction_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#263A5B")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.whitesmoke]),
        ("PADDING", (0, 0), (-1, -1), 6),
        ("FONTSIZE", (0, 0), (-1, -1), 8)
    ]))
    story.append(transaction_table)

    try:
        document.build(story)
        print("\nPDF report generated successfully!")
        print("File created:", pdf_file)
        print("You can find it in your project folder.")
    except Exception as error:
        print("\nUnable to generate PDF report.")
        print("Error:", error)


# Start Program: Password Authentication
if not authenticate():
    sys.exit()

# Load Existing Data
load_data()


# 16. Main Program
while True:

    print("\n===== PERSONAL EXPENSE TRACKER =====")

    print("1. Add Income")
    print("2. Add Expense")
    print("3. View Transactions")
    print("4. View Balance")
    print("5. Category-Wise Expense Analysis")
    print("6. Monthly Expense Report")
    print("7. Graphical Expense Dashboard")
    print("8. Exit")
    print("9. Edit Transaction")
    print("10. Delete Transaction")
    print("11. Search Transactions")
    print("12. Export Transactions to CSV")
    print("13. Monthly Budget Management")
    print("14. Savings Goal Tracker")
    print("15. Income vs Expense Analysis")
    print("16. Generate PDF Report")

    choice = input("Enter your choice: ")

    if choice == "1":

        amount = get_amount("Enter income amount: ")

        transactions.append({
            "type": "Income",
            "amount": amount,
            "category": "Income",
            "date": date.today().strftime("%d-%m-%Y")
        })

        save_data()

        print("Income added successfully!")

    elif choice == "2":

        amount = get_amount("Enter expense amount: ")
        category = get_category()

        transactions.append({
            "type": "Expense",
            "amount": amount,
            "category": category,
            "date": date.today().strftime("%d-%m-%Y")
        })

        save_data()

        print("Expense added successfully!")

    elif choice == "3":

        print("\n===== TRANSACTION HISTORY =====")

        if not transactions:
            print("No transactions found.")

        else:
            for i, t in enumerate(transactions, start=1):

                print(
                    i, t["type"],
                    "₹", t["amount"],
                    t["category"],
                    t["date"]
                )

    elif choice == "4":

        total_income = sum(
            t["amount"] for t in transactions
            if t["type"] == "Income"
        )

        total_expense = sum(
            t["amount"] for t in transactions
            if t["type"] == "Expense"
        )

        print("\n===== FINANCIAL SUMMARY =====")
        print("Total Income: ₹", total_income)
        print("Total Expenses: ₹", total_expense)
        print(
            "Remaining Balance: ₹",
            total_income - total_expense
        )

    elif choice == "5":
        category_analysis()

    elif choice == "6":
        monthly_report()

    elif choice == "7":
        expense_dashboard()

    elif choice == "8":

        print("Thank you for using Expense Tracker!")
        break

    elif choice == "9":
        edit_transaction()

    elif choice == "10":
        delete_transaction()

    elif choice == "11":
        search_transactions()

    elif choice == "12":
        export_to_csv()

    elif choice == "13":
        monthly_budget()

    elif choice == "14":
        savings_goal_tracker()

    elif choice == "15":
        income_expense_analysis()

    elif choice == "16":
        generate_pdf_report()

    else:
        print("Invalid choice! Enter a number between 1 and 16.")
