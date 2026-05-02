## Project Overview

This project implements the FP-Growth algorithm to extract frequent itemsets and generate association rules from retail transaction data. The goal is to identify relationships between products that are frequently purchased together.

## Author

* **Sahil Tanna**

## Features

- Data preprocessing (cleaning, filtering transactions)
- FP-tree construction
- Frequent itemset mining using FP-Growth
- Association rule generation (confidence-based)
- Mapping StockCodes to product descriptions

## Dataset

- Source: Online Retail Dataset
- Format: Excel (.xlsx)
- Contains transaction records with:
  - InvoiceNo
  - StockCode
  - Description
  - Quantity
  - InvoiceDate
  - UnitPrice
  - Country
- Sourced: https://archive.ics.uci.edu/dataset/352/online+retail

## Project Structure

├── FPGrowth.py
├── FPTreeNode.py
├── Online Retail.xlsx
├── README.md

## How to Run

1. Install dependencies:
   pip install pandas
2. Place dataset:
   Ensure "Online Retail.xlsx" is in the project folder
3. Run:
   python FPGrowth.py
