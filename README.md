# 🏠 Bachelor Manager Pro

A simple and smart way to manage shared house expenses and meals.

**Bachelor Manager Pro** is a web-based application designed for people living in shared flats (mess). It helps housemates track daily meals, shared costs, and individual payments without any manual paperwork or confusing calculations.

---

## 🚀 Features

### 🍲 Meal Management
- Record **daily meal counts** for every member.
- Automatically calculates the **Meal Rate** based on total food expenses.

Formula: Meal Rate = Total Market Cost ÷ Total Meals



---

### 🛒 Market & Expenses
- Log daily shopping costs (Rice, Oil, Meat, etc.).
- Track common bills such as:
  - 🏠 Rent
  - 💡 Utilities (Electricity/Water)
  - 👩‍🍳 Bua (House Help)

---

### 💵 Deposits & Payments
- Record every **Taka deposited** into the house fund.
- Track payment method:
  - Cash
  - Bkash
- Includes a **Notes section** for extra details.

---

### 📊 Final Financial Summary
The app automatically performs all calculations and shows:

- Total **Meal Cost**
- **Rent + Utility Bills**
- **Bua Bill**
- **Total Deposits**
- **Final Net Payable** (remaining amount to pay)

Additional features:
- ✔ **Settled Checkbox** to mark members who cleared their dues.

---

## 🛠️ How to Use

### 1️⃣ Add Members
Use the sidebar to add the names of everyone living in the house.

### 2️⃣ Input Daily Data
- Enter **daily meals** in the **Meals page**.
- Enter **market costs** in the **Market page**.

### 3️⃣ Add Monthly Bills
When bills arrive, enter:
- Rent
- Utility bills

### 4️⃣ Check Summary
Go to the **Summary page** to view the total bill for each member.

### 5️⃣ Admin Mode
If you make a mistake:
- Use the **Admin tab**
- Edit or delete incorrect entries.

---

## 💻 Tech Stack

| Technology | Purpose |
|------------|--------|
| Python | Core programming language |
| Streamlit | Web application interface |
| SQLite3 | Database for storing data |
| Pandas | Data processing and calculations |

---

## 📝 Setup Instructions

### 1️⃣ Install Python
Download and install Python from the official website.

### 2️⃣ Install Required Libraries

```bash
pip install streamlit pandas


3️⃣ Run the Application
streamlit run app.py

Perfect for:

Bachelor mess management

Shared apartment expense tracking

Student housing cost management


📄 License

This project is open-source and available for personal use.



