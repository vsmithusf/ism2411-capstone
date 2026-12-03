"""
ISM2411 Capstone — Retail Store Sales Analysis
Author: Van Smith
Date:   [Submission Date]

Business Questions:
  1. Which category drives the most revenue, and is it the same in every region?
  2. Which categories get returned most, and what do returns cost?
  3. Do Corporate customers place bigger orders than Consumers?

AI Disclosure: AI was used to look up appropriate syntax for business questions. All interpretations and analysis of business questions were done without AI assistance.
"""

import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns

# ── 1. LOAD ───────────────────────────────────────────────────
DATA_FILE = "data/capstone_retail.csv"   # ← your dataset's file
df = pd.read_csv(DATA_FILE)
print("Raw shape:", df.shape)
print(df.head())
df.info()
print(df.isnull().sum())

# ── 2. CLEAN ──────────────────────────────────────────────────
# Document every decision with a comment explaining WHY.

# Standardize column names
df.columns = df.columns.str.lower().str.replace(" ", "_")

# Drop rows missing essential identifiers
# Reason: cannot attribute revenue without an order date
df = df.dropna(subset=["order_date"])

# Parse order_date — coerce bad dates to NaT
df["order_date"] = pd.to_datetime(df["order_date"], errors="coerce")

# Fix unit_price: strip "$" and ",", convert to float
df["unit_price"] = df["unit_price"].str.replace("$", "", regex=False)
df["unit_price"] = df["unit_price"].str.replace(",", "", regex=False).astype(float)

# Copy dataset before excluding returns (negative unit_price)
# Reason: Return statistics required for business question 2, cannot be excluded
return_df = df.copy()

# Exclude returns (negative unit_price)
# Reason: question focuses on forward sales; returns analyzed separately
df = df[df["unit_price"] >= 0]

# Remove impossible values that describe() reveals
# Reason: a quantity of 9999 is a placeholder someone typed, not a real order
df = df[df["quantity_sold"] != 9999]

# Fill missing quantity_sold with median (low %, aggregate impact minimal)
df["quantity_sold"] = df["quantity_sold"].fillna(df["quantity_sold"].median())

# Fix category typos: case and spaces first, then the misspellings
# that value_counts() shows
df["product_category"] = df["product_category"].str.strip().str.title()
df["product_category"] = df["product_category"].replace(
    {"Electronix": "Electronics", "Furnitu Re": "Furniture"}
)

# Remove duplicates
df = df.drop_duplicates()
print("Clean shape:", df.shape)

# Clean copied dataset
# Reason: Previous cleaning past returns exclusion skipped when dataset was copied; necessary to clean before calculating return statistics
return_df = return_df[return_df["quantity_sold"] != 9999]
return_df["quantity_sold"] = return_df["quantity_sold"].fillna(return_df["quantity_sold"].median())
return_df["product_category"] = return_df["product_category"].str.strip().str.title()
return_df["product_category"] = return_df["product_category"].replace(
    {"Electronix": "Electronics", "Furnitu Re": "Furniture"}
)
return_df = return_df.drop_duplicates()
print("Clean shape:", return_df.shape)

# ── 3. DERIVED COLUMNS ────────────────────────────────────────
df["revenue"] = df["unit_price"] * df["quantity_sold"]
df["month"] = df["order_date"].dt.month
df["quarter"] = df["order_date"].dt.quarter

# ── 4. DESCRIPTIVE SUMMARY ───────────────────────────────────
print("\nDescriptive stats (clean):")
print(df.describe())
print("\nRevenue by region:")
print(df.groupby("region")["revenue"].sum().sort_values(ascending=False))

# ── 5. BUSINESS QUESTION 1 ────────────────────────────────────
# Which category drives the most revenue, and is it the same in every region?
by_category = df.groupby(["product_category", "region"]).agg({"revenue" : "sum"}).reset_index().sort_values(["region", "revenue"], ascending=False)
print("\nRevenue by category per region:")
print(by_category)
plt.figure(figsize=(10, 5))
sns.barplot(data=by_category, x="region", y="revenue", hue="product_category")
plt.title('Revenue per Region by Category')
plt.xlabel("Region"); plt.ylabel("Revenue ($)")
plt.legend(title="Product Category")
plt.tight_layout()
plt.savefig("charts/q1_revenue_by_category.png", dpi=150)
plt.show()
# Electronics drives the most revenue, which is consistent for each region, as seen in the bar graph.

# ── 6. BUSINESS QUESTION 2 ────────────────────────────────────
# Which categories get returned most, and what do returns cost?
return_rows = return_df.loc[return_df["unit_price"] < 0].copy()
return_rows["return_cost"] = (return_rows["unit_price"] * return_rows["quantity_sold"]).abs()
category_returns = (return_rows.groupby("product_category", as_index=False).agg(return_count=("unit_price", "size"), return_cost=("return_cost", "sum"),).sort_values("return_count", ascending=False))
print("\nReturns per category:")
print(category_returns)
categories = category_returns["product_category"].tolist()
x = range(len(categories))
bar_width = 0.4
fig, ax1 = plt.subplots(figsize=(12, 5))
ax2 = ax1.twinx()
ax1.bar([i - bar_width / 2 for i in x], category_returns["return_count"], width=bar_width, color="#006747",)
ax2.bar([i + bar_width / 2 for i in x], category_returns["return_cost"], width=bar_width, color="#CFC493",)
ax1.set_xticks(list(x))
ax1.set_xticklabels(categories)
ax1.set_xlabel("Product Category")
ax1.set_ylabel("Total Returns", color="#006747")
ax2.set_ylabel("Return Cost ($)", color="#CFC493")
ax1.tick_params(axis="y", labelcolor="#006747")
ax2.tick_params(axis="y", labelcolor="#CFC493")
fig.tight_layout()
plt.savefig("charts/q2_returns_by_category.png", dpi=150)
plt.show()
# Furniture gets returned the most of all the categories, with a total return cost of $22364.53.

# ── 7. BUSINESS QUESTION 3 ────────────────────────────────────
# Do Corporate customers place bigger orders than Consumers?
segment_revenue = df.groupby(["customer_segment", "product_category"]).agg(order_count=("quantity_sold", "count"), revenue=("revenue", "sum"),).reset_index().sort_values(["customer_segment", "revenue"])
print("\nCustomer segment orders:")
print(segment_revenue.sort_values(["revenue", "order_count"], ascending=[False, False]))
plt.figure(figsize=(8,5))
sns.scatterplot(data=segment_revenue, x="order_count", y="revenue", hue="customer_segment", size="revenue", sizes=(50, 500))
plt.title('Order Count vs. Revenue per Customer Segment')
plt.xlabel('# of Orders')
plt.ylabel('Revenue ($)')
handles, labels = plt.gca().get_legend_handles_labels()
segments = segment_revenue["customer_segment"].unique()
legend_items = [(h, label) for h, label in zip(handles, labels) if label in segments]
plt.legend([h for h, _ in legend_items], [label for _, label in legend_items], title="Customer Segment",)
plt.tight_layout()
plt.savefig("charts/q3_revenue_by_customer_segment.png", dpi=150)
plt.show()
# As observed in the scatter plot, consumers on average placed larger orders than corporate customers; however, corporate customers 
# tended to place more expensive orders, with the most expensive order from corporate customers generating $402877.98 in revenue.

# ── 8. SAVE CLEAN DATA ────────────────────────────────────────
df.to_csv("data/clean_data.csv", index=False)
print("\nCapstone complete. Clean data saved to data/clean_data.csv")