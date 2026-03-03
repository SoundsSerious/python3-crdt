from .gset import GSet


class TwoPSet:
    """
    Two-Phase Set CRDT Implementation.

    Notes:
        Elements can be added then removed, but once removed they can never be
        re-added.  Combines two GSets: A (add-set) and R (remove-set / tombstones).
        An element is a member iff it is in A and NOT in R.

    Attributes:
        A (GSet): Add-set.
        R (GSet): Remove-set (tombstones).
        id (any_type): ID of the class object.
    """

    def __init__(self, id):
        self.A = GSet(id)
        self.R = GSet(id)
        self.id = id

    def add(self, elem):
        """Add *elem* to the set."""
        self.A.add(elem)

    def remove(self, elem):
        """Remove *elem* (tombstone — cannot be re-added)."""
        self.R.add(elem)

    def query(self, elem):
        """Return True if *elem* is in A and NOT in R."""
        return self.A.query(elem) and not self.R.query(elem)

    def compare(self, tps2):
        """Return True if both A and R are subsets of *tps2*'s."""
        return self.A.compare(tps2.A) and self.R.compare(tps2.R)

    def merge(self, tps2):
        """Merge by independently merging A and R."""
        self.A.merge(tps2.A)
        self.R.merge(tps2.R)

    def display(self):
        """Print both sub-sets."""
        print("A: ", end="")
        self.A.display()
        print("R: ", end="")
        self.R.display()

    # ------------------------------------------------------------------
    # Delta helpers
    # ------------------------------------------------------------------
    def delta(self, other):
        """
        Return a new TwoPSet containing only elements in self's A or R
        that are not in other's A or R.
        """
        d = TwoPSet(self.id)
        d.A = self.A.delta(other.A)
        d.R = self.R.delta(other.R)
        return d

    # ------------------------------------------------------------------
    # Membership helpers
    # ------------------------------------------------------------------
    def members(self):
        """Return set of all elements currently in the set (in A, not in R)."""
        return self.A._set - self.R._set

    def __len__(self):
        return len(self.members())

    def __iter__(self):
        return iter(self.members())

    def __contains__(self, elem):
        return self.query(elem)

    # ------------------------------------------------------------------
    # Serialization for IPFS dag_put / dag_get
    # ------------------------------------------------------------------
    def to_dict(self):
        """Serialize to a plain dict suitable for JSON / IPFS dag_put."""
        return {
            "type": "TwoPSet",
            "id": self.id,
            "A": self.A.payload,
            "R": self.R.payload,
        }

    @classmethod
    def from_dict(cls, d):
        """Deserialize from a dict produced by to_dict()."""
        obj = cls(d["id"])
        obj.A.payload = d["A"]
        obj.R.payload = d["R"]
        return obj
