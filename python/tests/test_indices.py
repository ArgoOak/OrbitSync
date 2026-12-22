"""Check hand-computed coordinates independently of any solver."""

import json
import unittest
from dataclasses import FrozenInstanceError
from pathlib import Path
from typing import Any

from orbitsync_engine.domain import IndexSet, IterationIndex, ScenarioIndices

EXAMPLE = Path(__file__).resolve().parents[2] / "examples" / "two_satellites.json"


class ScenarioIndexTests(unittest.TestCase):
    def test_two_satellites_share_one_station_slot(self) -> None:
        sample = json.loads(EXAMPLE.read_text(encoding="utf-8"))
        axes = ScenarioIndices(**sample["axes"])
        self.assertEqual(axes.satellites.ids, ("sat-B", "sat-A"))
        self.assertEqual(axes.tasks.ids, ("task-1", "task-2"))
        self.assertEqual(axes.stations.ids, ("station-A",))
        self.assertEqual(axes.slots.ids, ("slot-1",))
        expected = [(0, 1, 0, 0), (1, 0, 0, 0)]
        for row, coordinates in zip(sample["demands"], expected, strict=True):
            i = axes.satellites.position(row["satellite"])
            j = axes.tasks.position(row["task"])
            g = axes.stations.position(row["station"])
            t = axes.slots.position(row["slot"])
            self.assertEqual((i, j, g, t), coordinates)
            self.assertEqual(axes.satellites.id_at(i), row["satellite"])
            self.assertEqual(axes.tasks.id_at(j), row["task"])
            self.assertEqual(axes.stations.id_at(g), row["station"])
            self.assertEqual(axes.slots.id_at(t), row["slot"])
            self.assertEqual(row["data_bytes"], 8)
        self.assertEqual(sample["capacity_bytes"], 8)

    def test_snapshot_is_immutable_and_order_sensitive(self) -> None:
        ids = ["B", "A"]
        snapshot = IndexSet(ids)
        ids.reverse()
        self.assertEqual(snapshot, IndexSet(["B", "A"]))
        self.assertNotEqual(snapshot, IndexSet(ids))
        self.assertEqual(snapshot.position("B"), 0)
        with self.assertRaises(FrozenInstanceError):
            snapshot.ids = ()  # type: ignore[misc]

    def test_station_and_slot_order_are_independent(self) -> None:
        slots = ["late", "early"]
        axes = ScenarioIndices(satellites=[], tasks=[], stations=["G1", "G2", "G3"], slots=slots)
        slots.clear()
        self.assertEqual(axes.stations.position("G3"), 2)
        self.assertEqual(axes.slots.position("early"), 1)
        self.assertEqual(axes.slots.id_at(0), "late")
        self.assertEqual(len(axes.slots), 2)

    def test_names_are_local_to_each_axis(self) -> None:
        axes = ScenarioIndices(satellites=["S"], tasks=["s", "S"], stations=["站"], slots=["T"])
        self.assertEqual(axes.satellites.position("S"), 0)
        self.assertEqual(axes.tasks.position("S"), 1)
        self.assertEqual(axes.stations.id_at(0), "站")
        with self.assertRaises(KeyError):
            axes.satellites.position("s")

    def test_empty_tasks_and_slots(self) -> None:
        axes = ScenarioIndices(satellites=["S"], tasks=[], stations=["G"], slots=[])
        self.assertEqual(len(axes.tasks), 0)
        self.assertEqual(len(axes.slots), 0)
        with self.assertRaises(IndexError):
            axes.tasks.id_at(0)
        with self.assertRaises(KeyError):
            axes.slots.position("missing")

    def test_invalid_ids(self) -> None:
        for ids in (["A", "A"], [""], [" "], [" A"], ["A\n"]):
            with self.subTest(ids=ids), self.assertRaises(ValueError):
                IndexSet(ids)

    def test_invalid_axes(self) -> None:
        invalid: tuple[Any, ...] = ("AB", b"AB", {"A", "B"}, {"A": 1}, [1], [None])
        for ids in invalid:
            with self.subTest(ids=ids), self.assertRaises(TypeError):
                IndexSet(ids)

    def test_out_of_range_and_invalid_positions(self) -> None:
        axis = IndexSet(["only"])
        for index in (-1, 1):
            with self.subTest(index=index), self.assertRaises(IndexError):
                axis.id_at(index)
        invalid: tuple[Any, ...] = (False, True, 0.0, "0")
        for index in invalid:
            with self.subTest(index=index), self.assertRaises(TypeError):
                axis.id_at(index)


class IterationIndexTests(unittest.TestCase):
    def test_zero_is_different_from_an_inactive_counter(self) -> None:
        events = {
            IterationIndex(outer=0),
            IterationIndex(outer=0, cbba_round=0),
            IterationIndex(outer=0, admm_step=0),
            IterationIndex(outer=1, cbba_round=0),
        }
        self.assertEqual(len(events), 4)

    def test_ambiguous_event(self) -> None:
        with self.assertRaises(ValueError):
            IterationIndex(outer=0, cbba_round=0, admm_step=0)

    def test_invalid_counters(self) -> None:
        for name in ("outer", "cbba_round", "admm_step"):
            for value in (-1, True, 1.5, "0"):
                arguments: dict[str, Any] = {"outer": 0, name: value}
                error = ValueError if value == -1 else TypeError
                with self.subTest(name=name, value=value), self.assertRaises(error):
                    IterationIndex(**arguments)
        with self.assertRaises(TypeError):
            IterationIndex(outer=None)  # type: ignore[arg-type]
