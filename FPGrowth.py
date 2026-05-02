import pandas as pd
from collections import Counter
from FPTreeNode import FPTreeNode
from itertools import combinations
import time
        
def load_transactions_from_online_retail(path) -> list[list[str]]:
    """
    Generates a list of unique transactions with each item in the list being the unique stockcode of the purchased item.
    Parameters:
        File Path to the dataset. Type: Path
    Returns:
        A list of unique transactions with purchased items. Type: list
    """
    df = pd.read_excel(path)
    
    df["InvoiceNo"] = df["InvoiceNo"].astype(str)
    df["StockCode"] = df["StockCode"].astype(str)
    df["Description"] = df["Description"].astype(str)
    stock_mapping = df.groupby("StockCode")["Description"].first().to_dict()

    if "Quantity" in df.columns:
        df = df[df["Quantity"] > 0]

    # Excludes canceled invoices in this dataset (invoice IDs prefixed by "C").
    df = df[~df["InvoiceNo"].str.startswith("C", na=False)]

    grouped = (
        df.groupby("InvoiceNo")["StockCode"]
        # For each grouped invoice item list remove any duplicates
        .apply(lambda items: list(set(items)))
        .tolist()
    )
    return grouped,stock_mapping

def get_frequent_items(transactions, min_support):
    """
    Calculate and filter item's support count to get frequent items.
    Parameters:
        grouped list of unique transactions. Type: list()
        minimun support count to filter items. Type: int
    Returns:
        a dictionary of frequent items and their count. Type: dict()
    """
    counter = Counter()

    for transaction in transactions:
        counter.update(transaction)
    
    freq_items = {}
    for item, count in counter.items():
        if count >= min_support:
            freq_items[item] = count

    return freq_items

def sort_transactions(transactions, freq_items):
    """
    Filter the unique transactions list to remove infrequent items
    and sort items in a transaction in descending order for creating
    trees easily.
    Parameters:
        grouped list of unique transactions. Type: list()
        a dictionary of frequent items and their count. Type: dict()
    Returns:
        A sorted list with only frequent items. list()
    """
    sorted_transactions = []

    for transaction in transactions:
        # Keep only frequent items
        filtered = [item for item in transaction if item in freq_items]

        # Sort by frequency (descending)
        filtered.sort(key=lambda x: freq_items[x], reverse=True)

        if filtered:
            sorted_transactions.append(filtered)

    return sorted_transactions

def build_fp_tree(transactions, freq_items):
    """ 
        For each item in the sorted transaction list,
        if item is child of root increment the count,
        else add the item as a new children of the exisiting node
        and update the header table with the node link for that item.
    """
    root = FPTreeNode(None, 1, None)

    header_table = {item: [freq_items[item], None] for item in freq_items}

    for transaction in transactions:
        current_node = root

        for item in transaction:
            if item in current_node.children:
                current_node.children[item].increment()
            else:
                new_node = FPTreeNode(item, 1, current_node)
                current_node.children[item] = new_node

                # Update node link to the item
                if header_table[item][1] is None:
                    header_table[item][1] = new_node
                else:
                    node = header_table[item][1]
                    while node.link is not None:
                        node = node.link
                    node.link = new_node

            current_node = current_node.children[item]

    return root, header_table
    
def get_conditional_pattern_base(item, header_table):
    """
        For each item in header table,
        generate transaction patterns based on the tree path
        Parameters:
            StockCode of the item. Type: String
            Header Table. Type: dict
        Returns:
            list of patterns for a specific item. Type: list()
    """
    patterns = []
    node = header_table[item][1]

    while node is not None:
        path = []
        parent = node.parent

        while parent is not None and parent.item is not None:
            path.append(parent.item)
            parent = parent.parent

        path.reverse()

        if path:
            patterns.append((path, node.count))

        node = node.link

    return patterns

def build_conditional_tree(patterns, min_support):
    """
        After generating transaction patterns,
        create a tree from these patterns.
        Parameters:
            List of transaction patterns for a specific item. Type: list()
            minimum support count to filter transactions. Type: int
        Returns:
            A new FP-tree with the header table as a tuple. type: tuple
    """

    counter = Counter()

    for path, count in patterns:
        for item in path:
            counter[item] += count

    freq_items = {k: v for k, v in counter.items() if v >= min_support}
    if not freq_items:
        return None, None

    new_transactions = []
    for path, count in patterns:
        filtered = [i for i in path if i in freq_items]
        filtered.sort(key=lambda x: freq_items[x], reverse=True)

        for _ in range(count):
            new_transactions.append(filtered)

    return build_fp_tree(new_transactions, freq_items)

def mine_fp_tree(header_table, min_support, prefix, freq_itemsets):
    """
    Sort the header table in ascending order of count to start with
    the least frequent item and generate patterns that creates a new tree.
    This tree is mined recursively for each item.
    Parameters:
        Header Table. Type: dict
        minimum support count to filter transactions. Type: int
        a prefix branch. Type: set()
        frequent itemsets which store valid transactions with their support. Type: list()
    """
    # Sort items by frequency (ascending for FP-growth)
    sorted_items = sorted(header_table.items(), key=lambda x: x[1][0])

    for item, (support, _) in sorted_items:
        new_prefix = prefix.copy()
        new_prefix.add(item)

        freq_itemsets.append((new_prefix, support))

        # Get conditional patterns
        patterns = get_conditional_pattern_base(item, header_table)

        # Build conditional tree
        cond_tree, cond_header = build_conditional_tree(patterns, min_support)

        if cond_header:
            mine_fp_tree(cond_header, min_support, new_prefix, freq_itemsets)

def generate_rules(freq_itemsets, min_confidence):
    """
    This method uses the frequent itemsets derived from the conditional pattern tree
    to create rules that satisfy the minimum confidence.
    Parameters:
        A list of frequent itemsets with their count. Type: list()
        User provided minimum confidence for filtering. Type: float
    Returns:
        A list of rules that satisfy the minimum support. Type: list()
    """
    rules = []

    # Convert to dict again but using forzenset to ensure 0 duplicate itemsets.
    support_dict = {frozenset(items): support for items, support in freq_itemsets}

    for items, support in freq_itemsets:
        """For each frequent item, generate all possible combinations at each index"""
        if len(items) < 2:
            continue

        for i in range(1, len(items)):
            for purchased_item_condition in combinations(items, i):
                """For each combination subtract it with the frequent itemset to obtain the result purchased product"""
                purchased_item_condition = frozenset(purchased_item_condition )
                result_purchase = frozenset(items) - purchased_item_condition
                # We calculate the confidence only if the combination exists in the frequent itemset.
                if purchased_item_condition in support_dict:
                    confidence = support / support_dict[purchased_item_condition]
                    # Using set ensures we don't add duplicate combinations in the rules list.
                    if confidence >= min_confidence:
                        rules.append((set(purchased_item_condition), set(result_purchase), confidence))

    return rules


transactions, stock_map = load_transactions_from_online_retail('Online Retail.xlsx')
min_support = round(float(input("Enter the minimum support value (Between 0.1-1.0) (Try to use a lower support value between 0.01-0.04 given the large size of our dataset.:")),2)
min_confidence = round(float(input("Enter the minimum confidence value (Between 0.1-1.0): ")),2)

min_support_count = int(min_support * (len(transactions)))

frequent_items = get_frequent_items(transactions, min_support_count)
sorted_transactions = sort_transactions(transactions, frequent_items)

fp_tree, header_table = build_fp_tree(sorted_transactions, frequent_items)
freq_itemsets = []

start = time.time()
mine_fp_tree(header_table, min_support_count, set(), freq_itemsets)
end = time.time()

print(f"Number of frequent patterns found: {len(freq_itemsets)}")
print(f"Runtime: {end - start:.2f} seconds")

rules = generate_rules(freq_itemsets, min_confidence)

for a, b, c in rules:
    A = []
    B = []
    for items in a:
        A.append(stock_map.get(items))
    for items in b:
        B.append(stock_map.get(items))
    print(f"{A} → {B} (confidence={c:.2f})")
