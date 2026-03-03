"""Tests for delta(), to_dict()/from_dict(), and __init__ exports."""

import unittest
import uuid
from datetime import datetime, timedelta

# Test that __init__.py exports work
from py3crdt import (
    GSet, GCounter, PNCounter, ORSet, TwoPSet, LWWElementSet, Sequence, Node,
)


class TestGSetDeltaSerial(unittest.TestCase):
    def test_delta(self):
        a = GSet("a")
        b = GSet("b")
        for x in [1, 2, 3, 4, 5]:
            a.add(x)
        for x in [1, 2, 3]:
            b.add(x)
        d = a.delta(b)
        self.assertEqual(d.payload, [4, 5])

    def test_roundtrip(self):
        g = GSet("test")
        for x in ["alpha", "beta", "gamma"]:
            g.add(x)
        d = g.to_dict()
        g2 = GSet.from_dict(d)
        self.assertEqual(g2.id, "test")
        self.assertEqual(g2.payload, g.payload)


class TestGCounterDeltaSerial(unittest.TestCase):
    def test_delta(self):
        a = GCounter("a")
        b = GCounter("b")
        for k in ["x", "y", "z"]:
            a.add_new_node(k)
            b.add_new_node(k)
        a.inc("x"); a.inc("x"); a.inc("y")
        b.inc("x")
        d = a.delta(b)
        # x: a=2 > b=1, so included. y: a=1 > b=0, so included. z: a=0 == b=0, not included.
        self.assertEqual(d.payload, {"x": 2, "y": 1})

    def test_roundtrip(self):
        g = GCounter("test")
        g.add_new_node("n1"); g.inc("n1"); g.inc("n1")
        g.add_new_node("n2"); g.inc("n2")
        d = g.to_dict()
        g2 = GCounter.from_dict(d)
        self.assertEqual(g2.query(), 3)
        self.assertEqual(g2.payload, {"n1": 2, "n2": 1})


class TestPNCounterDeltaSerial(unittest.TestCase):
    def test_delta(self):
        a = PNCounter("a")
        b = PNCounter("b")
        for k in ["u1", "u2"]:
            a.add_new_node(k)
            b.add_new_node(k)
        a.inc("u1"); a.inc("u2"); a.dec("u2")
        b.inc("u1")
        d = a.delta(b)
        # P: u1 a=1 == b=1 (no delta), u2 a=1 > b=0 (delta)
        # N: u2 a=1 > b=0 (delta)
        self.assertEqual(d.P.payload, {"u2": 1})
        self.assertEqual(d.N.payload, {"u2": 1})

    def test_roundtrip(self):
        pn = PNCounter("test")
        pn.add_new_node("a"); pn.add_new_node("b")
        pn.inc("a"); pn.inc("a"); pn.dec("b")
        self.assertEqual(pn.query(), 1)  # 2 - 1
        d = pn.to_dict()
        pn2 = PNCounter.from_dict(d)
        self.assertEqual(pn2.query(), 1)
        self.assertEqual(pn2.id, "test")


class TestORSetDeltaSerial(unittest.TestCase):
    def test_delta(self):
        a = ORSet("a")
        b = ORSet("b")
        a.add("x", "t1"); a.add("x", "t2"); a.add("y", "t3")
        b.add("x", "t1")
        d = a.delta(b)
        # A: x has t2 not in b. y has t3 not in b.
        self.assertIn("t2", d._A.get("x", set()))
        self.assertIn("t3", d._A.get("y", set()))
        self.assertNotIn("t1", d._A.get("x", set()))

    def test_members(self):
        o = ORSet("test")
        o.add("a", "t1"); o.add("b", "t2"); o.add("c", "t3")
        o.remove("b")
        self.assertEqual(o.members(), {"a", "c"})
        self.assertEqual(len(o), 2)
        self.assertIn("a", o)
        self.assertNotIn("b", o)

    def test_roundtrip(self):
        o = ORSet("test")
        o.add("x", "t1"); o.add("y", "t2")
        o.remove("x")
        d = o.to_dict()
        o2 = ORSet.from_dict(d)
        self.assertTrue(o2.query("y"))
        self.assertFalse(o2.query("x"))


class TestTwoPSetDeltaSerial(unittest.TestCase):
    def test_delta(self):
        a = TwoPSet("a")
        b = TwoPSet("b")
        a.add(1); a.add(2); a.add(3); a.remove(3)
        b.add(1)
        d = a.delta(b)
        self.assertEqual(d.A.payload, [2, 3])
        self.assertEqual(d.R.payload, [3])

    def test_members(self):
        tp = TwoPSet("test")
        tp.add("a"); tp.add("b"); tp.add("c"); tp.remove("b")
        self.assertEqual(tp.members(), {"a", "c"})
        self.assertEqual(len(tp), 2)
        self.assertIn("a", tp)
        self.assertNotIn("b", tp)

    def test_roundtrip(self):
        tp = TwoPSet("test")
        tp.add("x"); tp.add("y"); tp.remove("y")
        d = tp.to_dict()
        tp2 = TwoPSet.from_dict(d)
        self.assertTrue(tp2.query("x"))
        self.assertFalse(tp2.query("y"))


class TestLWWDeltaSerial(unittest.TestCase):
    def test_delta(self):
        a = LWWElementSet("a")
        b = LWWElementSet("b")
        a.add("x"); a.add("y")
        b.add("x")
        # a's x timestamp >= b's x timestamp, a has y that b doesn't
        d = a.delta(b)
        self.assertIn("y", d._A)

    def test_members(self):
        lww = LWWElementSet("test")
        lww.add("a"); lww.add("b"); lww.add("c")
        lww.remove("b")
        m = lww.members()
        self.assertIn("a", m)
        self.assertNotIn("b", m)
        self.assertIn("c", m)

    def test_roundtrip(self):
        lww = LWWElementSet("test")
        lww.add("x"); lww.add("y")
        lww.remove("y")
        d = lww.to_dict()
        lww2 = LWWElementSet.from_dict(d)
        self.assertTrue(lww2.query("x"))
        self.assertFalse(lww2.query("y"))
        self.assertEqual(lww2.id, "test")


class TestImports(unittest.TestCase):
    def test_all_classes_importable(self):
        """Verify __init__.py exports all CRDT classes."""
        self.assertIsNotNone(GSet)
        self.assertIsNotNone(GCounter)
        self.assertIsNotNone(PNCounter)
        self.assertIsNotNone(ORSet)
        self.assertIsNotNone(TwoPSet)
        self.assertIsNotNone(LWWElementSet)
        self.assertIsNotNone(Sequence)
        self.assertIsNotNone(Node)


if __name__ == "__main__":
    unittest.main()
