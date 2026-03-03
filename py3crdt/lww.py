from datetime import datetime


class LWWElementSet:
    """
    Last-Writer-Wins Element Set CRDT Implementation.

    Notes:
        Similar to 2P-Set but each add/remove carries a timestamp.
        An element is a member if its latest add-timestamp is greater than its
        latest remove-timestamp (add-bias: equal timestamps → element is in).

        Internally uses ``dict[elem, datetime]`` for O(1) operations.

    Attributes:
        A (dict): elem → latest add timestamp.
        R (dict): elem → latest remove timestamp.
        id (any_type): ID of the class object.
    """

    def __init__(self, id):
        self._A = {}   # elem -> datetime
        self._R = {}   # elem -> datetime
        self.id = id

    # ------------------------------------------------------------------
    # Backwards-compatible list-of-dicts views for existing tests
    # ------------------------------------------------------------------
    @staticmethod
    def _to_list_view(d):
        return sorted(
            [{"elem": k, "timestamp": v} for k, v in d.items()],
            key=lambda i: i["elem"],
        )

    @property
    def A(self):
        return self._to_list_view(self._A)

    @A.setter
    def A(self, value):
        if isinstance(value, list):
            self._A = {item["elem"]: item["timestamp"] for item in value}
        else:
            self._A = value

    @property
    def R(self):
        return self._to_list_view(self._R)

    @R.setter
    def R(self, value):
        if isinstance(value, list):
            self._R = {item["elem"]: item["timestamp"] for item in value}
        else:
            self._R = value

    def add(self, elem):
        """Add *elem* with the current timestamp."""
        now = datetime.now()
        existing = self._A.get(elem)
        if existing is None or now > existing:
            self._A[elem] = now

    def remove(self, elem):
        """Remove *elem* with the current timestamp."""
        now = datetime.now()
        existing = self._R.get(elem)
        if existing is None or now > existing:
            self._R[elem] = now

    def query(self, elem):
        """
        Return True if *elem*'s latest add-timestamp >= its latest
        remove-timestamp (add-bias).
        """
        a_ts = self._A.get(elem)
        if a_ts is None:
            return False
        r_ts = self._R.get(elem)
        if r_ts is None:
            return True
        return a_ts >= r_ts

    def compare(self, lww):
        """Return True if self's A and R are subsets of *lww*'s."""
        for elem, ts in self._A.items():
            other_ts = lww._A.get(elem)
            if other_ts is None or ts > other_ts:
                return False
        for elem, ts in self._R.items():
            other_ts = lww._R.get(elem)
            if other_ts is None or ts > other_ts:
                return False
        return True

    def merge(self, lww):
        """Merge by taking the latest timestamp per element for both A and R."""
        for elem, ts in lww._A.items():
            existing = self._A.get(elem)
            if existing is None or ts > existing:
                self._A[elem] = ts

        for elem, ts in lww._R.items():
            existing = self._R.get(elem)
            if existing is None or ts > existing:
                self._R[elem] = ts

    def display(self):
        """Print both A and R."""
        print("A: ", end="")
        for elem, ts in sorted(self._A.items()):
            print(f"{elem}:{ts.microsecond}", end=", ")
        print()
        print("R: ", end="")
        for elem, ts in sorted(self._R.items()):
            print(f"{elem}:{ts.microsecond}", end=", ")
        print()

    # ------------------------------------------------------------------
    # Delta helpers
    # ------------------------------------------------------------------
    def delta(self, other):
        """
        Return a new LWWElementSet containing only entries in self where
        self's timestamp > other's timestamp (or other doesn't have it).
        """
        d = LWWElementSet(self.id)
        for elem, ts in self._A.items():
            other_ts = other._A.get(elem)
            if other_ts is None or ts > other_ts:
                d._A[elem] = ts
        for elem, ts in self._R.items():
            other_ts = other._R.get(elem)
            if other_ts is None or ts > other_ts:
                d._R[elem] = ts
        return d

    # ------------------------------------------------------------------
    # Membership helpers
    # ------------------------------------------------------------------
    def members(self):
        """Return set of all elements currently in the set."""
        return {elem for elem in self._A if self.query(elem)}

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
            "type": "LWWElementSet",
            "id": self.id,
            "A": {str(k): v.isoformat() for k, v in self._A.items()},
            "R": {str(k): v.isoformat() for k, v in self._R.items()},
        }

    @classmethod
    def from_dict(cls, d):
        """Deserialize from a dict produced by to_dict()."""
        obj = cls(d["id"])
        obj._A = {k: datetime.fromisoformat(v) for k, v in d["A"].items()}
        obj._R = {k: datetime.fromisoformat(v) for k, v in d["R"].items()}
        return obj


# Keep old name as alias for backwards compatibility
LWWFunctions = None  # removed — methods are now on the class directly
