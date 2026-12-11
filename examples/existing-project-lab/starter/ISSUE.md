# Issue #42: stock goes negative

**Reported by:** the warehouse team

**What happens:** SKU `A-1` had 3 units. An order took 5. The inventory now says `-2` units of `A-1`, and the low-stock report shows it as if it could still be counted.

**Steps to reproduce:**

```python
from inventory import Inventory

inventory = Inventory()
inventory.add("A-1", 3)
inventory.remove("A-1", 5)
print(inventory.available("A-1"))  # -2
```

**Expected:** an order larger than the stock is refused with an error, and the stock stays at 3 units.
