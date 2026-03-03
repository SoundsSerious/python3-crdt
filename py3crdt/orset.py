class ORSet:
    """
    Observed-Remove Set CRDT Implementation.

    Notes:
        Each element is tracked with a set of unique tags.  Adding an element
        creates a new unique tag in A.  Removing an element copies all of its
        *currently observed* tags from A into R.  An element is a member iff
        it has at least one tag in A that is not in R.

        **Add-wins semantics**: a concurrent add (new tag) and remove (old
        tags) results in the element surviving, because the new tag was not
        observed by the remover.

        Internally uses ``dict[elem, set[tag]]`` for O(1) operations instead
        of the original list-of-dicts approach.

    Attributes:
        A (dict): elem → set of add-tags.
        R (dict): elem → set of remove-tags.
        id (any_type): ID of the class object.
    """

    def __init__(self, id):
        self._A = {}   # elem -> set(tags)
        self._R = {}   # elem -> set(tags)
        self.id = id

    # ------------------------------------------------------------------
    # Backwards-compatible properties: tests assert on list-of-dicts views
    # ------------------------------------------------------------------
    @staticmethod
    def _to_list_view(d):
        """Convert internal dict repr to sorted list-of-dicts for compat."""
        return sorted(
            [{"elem": k, "tags": sorted(v)} for k, v in d.items()],
            key=lambda i: i["elem"],
        )

    @property
    def A(self):
        return self._to_list_view(self._A)

    @A.setter
    def A(self, value):
        if isinstance(value, list):
            self._A = {item["elem"]: set(item["tags"]) for item in value}
        else:
            self._A = value

    @property
    def R(self):
        return self._to_list_view(self._R)

    @R.setter
    def R(self, value):
        if isinstance(value, list):
            self._R = {item["elem"]: set(item["tags"]) for item in value}
        else:
            self._R = value

    def add(self, elem, unique_tag):
        """
        Add *elem* with a new unique tag.

        Args:
            elem (any_type): The element to add.
            unique_tag (any_type): Globally unique tag for this add operation.
        """
        if elem not in self._A:
            self._A[elem] = set()
        self._A[elem].add(unique_tag)

    def remove(self, elem):
        """
        Remove *elem* by copying all its currently-observed A-tags into R.

        Args:
            elem (any_type): The element to remove.
        """
        tags = self._A.get(elem, set())
        if not tags:
            return
        if elem not in self._R:
            self._R[elem] = set()
        self._R[elem] |= tags

    def query(self, elem):
        """
        Return True if *elem* has at least one A-tag not in R.

        Args:
            elem (any_type): The element to check.

        Returns:
            bool
        """
        a_tags = self._A.get(elem, set())
        r_tags = self._R.get(elem, set())
        return bool(a_tags - r_tags)

    def compare(self, orset):
        """
        Return True if self's A and R are subsets of *orset*'s.

        Args:
            orset (ORSet): Object to compare to.

        Returns:
            bool
        """
        for elem, tags in self._A.items():
            other_tags = orset._A.get(elem, set())
            if not tags <= other_tags:
                return False
        for elem, tags in self._R.items():
            other_tags = orset._R.get(elem, set())
            if not tags <= other_tags:
                return False
        return True

    def merge(self, orset):
        """
        Merge *orset* into this set (union tags per element for both A and R).

        Args:
            orset (ORSet): Object to merge from.
        """
        for elem, tags in orset._A.items():
            if elem not in self._A:
                self._A[elem] = set()
            self._A[elem] |= tags

        for elem, tags in orset._R.items():
            if elem not in self._R:
                self._R[elem] = set()
            self._R[elem] |= tags

    def display(self):
        """Print both A and R payloads."""
        print("A:")
        for elem, tags in sorted(self._A.items()):
            print(f"  {elem}: {sorted(tags)}")
        print("R:")
        for elem, tags in sorted(self._R.items()):
            print(f"  {elem}: {sorted(tags)}")

    # ------------------------------------------------------------------
    # Delta helpers
    # ------------------------------------------------------------------
    def delta(self, other):
        """
        Return a new ORSet containing only tags in self that are not in other.
        For both A and R, compute the set difference per element.
        """
        d = ORSet(self.id)
        for elem, tags in self._A.items():
            other_tags = other._A.get(elem, set())
            diff = tags - other_tags
            if diff:
                d._A[elem] = diff
        for elem, tags in self._R.items():
            other_tags = other._R.get(elem, set())
            diff = tags - other_tags
            if diff:
                d._R[elem] = diff
        return d

    # ------------------------------------------------------------------
    # Membership helpers
    # ------------------------------------------------------------------
    def members(self):
        """Return set of all elements currently in the set."""
        result = set()
        for elem in self._A:
            if self.query(elem):
                result.add(elem)
        return result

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
            "type": "ORSet",
            "id": self.id,
            "A": {str(k): sorted(v) for k, v in self._A.items()},
            "R": {str(k): sorted(v) for k, v in self._R.items()},
        }

    @classmethod
    def from_dict(cls, d):
        """Deserialize from a dict produced by to_dict()."""
        obj = cls(d["id"])
        obj._A = {k: set(v) for k, v in d["A"].items()}
        obj._R = {k: set(v) for k, v in d["R"].items()}
        return obj
