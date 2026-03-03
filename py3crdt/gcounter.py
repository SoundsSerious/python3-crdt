class GCounter:
    """
    Grow Only Counter CRDT Implementation.

    Notes:
        It implements a dict of node-key → count where the counter value is the
        sum of all node counts.  Each node increments only its own slot.
        Merging takes the max of each slot across replicas.

    Attributes:
        payload (dict): Dict of node_key : node_value.
        id (any_type): ID of the class object.
    """

    def __init__(self, id):
        self.payload = {}
        self.id = id

    def add_new_node(self, key):
        """
        Add a new node with an initial count of 0.
        If the key already exists its value is preserved (no-op).

        Args:
            key (any_type): The key of the node to be added.
        """
        if key not in self.payload:
            self.payload[key] = 0

    def inc(self, key):
        """
        Increment the node's count.

        Args:
            key (any_type): The key of the node to increment.

        Raises:
            KeyError: If the key has not been added via add_new_node.
        """
        if key not in self.payload:
            raise KeyError(
                f"Node '{key}' not found. Call add_new_node(key) first."
            )
        self.payload[key] += 1

    def query(self):
        """
        Return the aggregate counter value (sum of all node counts).

        Returns:
            int: Sum of the payload values.
        """
        return sum(self.payload.values())

    def compare(self, gc2):
        """
        Return True if *self* ≤ *gc2* (every slot in self is ≤ the
        corresponding slot in gc2).

        Args:
            gc2 (GCounter): The GCounter object to be compared.

        Returns:
            bool: True if self ≤ gc2, False otherwise.
        """
        for key in self.payload:
            if self.payload[key] > gc2.payload.get(key, 0):
                return False
        return True

    def merge(self, gc2):
        """
        Merge *gc2* into this counter by taking max per slot.
        Handles keys that exist in gc2 but not in self.

        Args:
            gc2 (GCounter): The GCounter object to merge from.
        """
        all_keys = set(self.payload) | set(gc2.payload)
        self.payload = {
            key: max(self.payload.get(key, 0), gc2.payload.get(key, 0))
            for key in all_keys
        }

    def display(self):
        """Print the payload."""
        print(self.payload)

    # ------------------------------------------------------------------
    # Delta helpers (not in original py3crdt)
    # ------------------------------------------------------------------
    def delta(self, other):
        """
        Return a new GCounter containing only slots where self > other.
        Useful for bandwidth-efficient replication.
        """
        g = GCounter(self.id)
        for key, val in self.payload.items():
            other_val = other.payload.get(key, 0)
            if val > other_val:
                g.payload[key] = val
        return g

    # ------------------------------------------------------------------
    # Serialization for IPFS dag_put / dag_get
    # ------------------------------------------------------------------
    def to_dict(self):
        """Serialize to a plain dict suitable for JSON / IPFS dag_put."""
        return {
            "type": "GCounter",
            "id": self.id,
            "payload": dict(self.payload),
        }

    @classmethod
    def from_dict(cls, d):
        """Deserialize from a dict produced by to_dict()."""
        obj = cls(d["id"])
        obj.payload = dict(d["payload"])
        return obj
