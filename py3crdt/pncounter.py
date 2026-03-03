from .gcounter import GCounter


class PNCounter:
    """
    Positive-Negative Counter CRDT Implementation.

    Notes:
        Supports both increment and decrement by combining two GCounters:
        P (positive / increment) and N (negative / decrement).
        The effective value is P.query() - N.query().
        Merging independently merges P and N.

    Attributes:
        P (GCounter): Positive (increment) counter.
        N (GCounter): Negative (decrement) counter.
        id (any_type): ID of the class object.
    """

    def __init__(self, id):
        self.P = GCounter(id)
        self.N = GCounter(id)
        self.id = id

    def add_new_node(self, key):
        """
        Add a node to both P and N counters.

        Args:
            key (any_type): The key of the node to be added.
        """
        self.P.add_new_node(key)
        self.N.add_new_node(key)

    def inc(self, key):
        """
        Increment the counter for *key*.

        Args:
            key (any_type): The key of the node to increment.
        """
        self.P.inc(key)

    def dec(self, key):
        """
        Decrement the counter for *key*.

        Args:
            key (any_type): The key of the node to decrement.
        """
        self.N.inc(key)

    def query(self):
        """
        Return the effective counter value (P - N).
        """
        return self.P.query() - self.N.query()

    def compare(self, pnc2):
        """
        Return True if self ≤ pnc2 (both P and N satisfy ≤).

        Args:
            pnc2 (PNCounter): The PNCounter object to compare.

        Returns:
            bool
        """
        return self.P.compare(pnc2.P) and self.N.compare(pnc2.N)

    def merge(self, pnc2):
        """
        Merge *pnc2* into this counter (independently merge P and N).

        Args:
            pnc2 (PNCounter): The PNCounter object to merge from.
        """
        self.P.merge(pnc2.P)
        self.N.merge(pnc2.N)

    def display(self, name="PNCounter"):
        """Print both sub-counters."""
        print(f"{name}.P: ", end="")
        self.P.display()
        print(f"{name}.N: ", end="")
        self.N.display()

    # ------------------------------------------------------------------
    # Delta helpers
    # ------------------------------------------------------------------
    def delta(self, other):
        """
        Return a new PNCounter containing only slots where self > other
        in either P or N.  Useful for bandwidth-efficient replication.
        """
        d = PNCounter(self.id)
        d.P = self.P.delta(other.P)
        d.N = self.N.delta(other.N)
        return d

    # ------------------------------------------------------------------
    # Serialization for IPFS dag_put / dag_get
    # ------------------------------------------------------------------
    def to_dict(self):
        """Serialize to a plain dict suitable for JSON / IPFS dag_put."""
        return {
            "type": "PNCounter",
            "id": self.id,
            "P": self.P.payload,
            "N": self.N.payload,
        }

    @classmethod
    def from_dict(cls, d):
        """Deserialize from a dict produced by to_dict()."""
        obj = cls(d["id"])
        obj.P.payload = dict(d["P"])
        obj.N.payload = dict(d["N"])
        return obj
