class FPTreeNode:
    """ This class represents a node of a FP-tree
        it stores the item id, count, parent, child 
        and link to the header table.
    """
    def __init__(self, item, count, parent):
        self.item = item
        self.count = count
        self.parent = parent
        self.children = {}
        self.link = None  # for header table

    def increment(self, count=1):
        """Increments the count of an item's occurence."""
        self.count += count