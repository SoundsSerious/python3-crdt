class GSet:
    """
    Grow Only Set CRDT Implementation.

    Notes:
        A set of elements where elements can only be added and once an element
        is added, it cannot be removed.  Merging returns union of the two G-Sets.

        Backed by a Python ``set`` for O(1) add / query / merge.
        A sorted ``list`` view is available via the ``payload`` property for
        backwards-compatible iteration and serialization.

    Attributes:
        id (any_type): ID of the class object.
    """

    def __init__(self, id):
        self._set = set()
        self.id = id

    # ------------------------------------------------------------------
    # Backwards-compatible property: external code that reads .payload
    # gets a deterministically-sorted list (needed for serialization &
    # existing tests that assert on list equality).
    # ------------------------------------------------------------------
    @property
    def payload(self):
        return sorted(self._set)

    @payload.setter
    def payload(self, value):
        """Accept a list assignment for deserialization / compat."""
        self._set = set(value)

    def add(self, elem):
        """
        Add an element to the set.  O(1) amortized.

        Args:
            elem (any_type): The element to be added.
        """
        self._set.add(elem)

    def query(self, elem):
        """
        Return True if *elem* is in the set.  O(1).

        Args:
            elem (any_type): The element to be searched for.

        Returns:
            bool: True if element is present, False otherwise.
        """
        return elem in self._set

    def compare(self, gs2):
        """
        Return True if every element in *self* is also in *gs2* (subset check).

        Args:
            gs2 (GSet): The GSet object to be compared.

        Returns:
            bool: True if self ⊆ gs2, False otherwise.
        """
        return self._set <= gs2._set

    def merge(self, gs2):
        """
        Merge *gs2* into this set (union).  O(len(gs2)).

        Args:
            gs2 (GSet): The GSet object to merge from.
        """
        self._set |= gs2._set

    def display(self):
        """Print the payload."""
        print(self.payload)

    # ------------------------------------------------------------------
    # Delta helpers (not in original py3crdt)
    # ------------------------------------------------------------------
    def delta(self, other):
        """
        Return a new GSet containing elements in *self* that are not in *other*.
        Useful for bandwidth-efficient replication.
        """
        g = GSet(self.id)
        g._set = self._set - other._set
        return g

    def __len__(self):
        return len(self._set)

    def __iter__(self):
        return iter(self._set)

    def __contains__(self, elem):
        return elem in self._set

    # ------------------------------------------------------------------
    # Serialization for IPFS dag_put / dag_get
    # ------------------------------------------------------------------
    def to_dict(self):
        """Serialize to a plain dict suitable for JSON / IPFS dag_put."""
        return {
            "type": "GSet",
            "id": self.id,
            "payload": self.payload,
        }

    @classmethod
    def from_dict(cls, d):
        """Deserialize from a dict produced by to_dict()."""
        obj = cls(d["id"])
        obj.payload = d["payload"]
        return obj
