from monitor.state import Monitor, observations, calibrate
from monitor.experiment import sweep
from monitor.__main__ import process
from pathlib import Path
import tempfile, unittest, io, json


def sample(name):
    return Path("examples/" + name + ".csv").read_text()


def monitor():
    return calibrate(observations(io.StringIO(sample("quiet"))))


class Chunks(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.p = Path(t.name) / "state"
        self.out = io.StringIO()

    def test_restart(self):
        process(monitor(), io.StringIO(sample("a")), self.out, self.p)
        self.assertFalse(self.out.getvalue())
        process(Monitor.read(self.p), io.StringIO(sample("b")), self.out, self.p)
        self.assertEqual(
            [json.loads(r)["kind"] for r in self.out.getvalue().splitlines()],
            ["high", "gap", "low"],
        )
        joined = io.StringIO()
        process(
            monitor(),
            io.StringIO(sample("a") + sample("b").split("\n", 1)[1]),
            joined,
            self.p,
        )
        self.assertEqual(joined.getvalue(), self.out.getvalue())

    def test_bad_tail(self):
        monitor().write(self.p)
        before = self.p.read_bytes()
        with self.assertRaises(ValueError):
            process(
                Monitor.read(self.p),
                io.StringIO(sample("b") + "21,y,1\n"),
                self.out,
                self.p,
            )
        self.assertEqual(before, self.p.read_bytes())
        self.assertFalse(self.out.getvalue())

    def test_unknown_channel(self):
        with self.assertRaises(ValueError):
            monitor().feed(4, "z", 8)

    def test_robust_scale(self):
        m = calibrate(
            [(i, "x", v) for i, v in enumerate([4, 4, 4, 5, 5000])], floor=0.1
        )
        self.assertEqual(m.channels["x"].detector.limit, 0.5)
        self.assertEqual(m.channels["x"].detector.center, 4)

    def test_corrupt_state(self):
        monitor().write(self.p)
        doc = json.loads(self.p.read_text())
        doc["channels"]["x"]["detector"]["up"] = 200
        self.p.write_text(json.dumps(doc))
        with self.assertRaises(ValueError):
            Monitor.read(self.p)

    def test_empty(self):
        with self.assertRaises(ValueError):
            calibrate([])

    def test_contiguous(self):
        m = monitor()
        self.assertEqual(m.feed(1, "x", 10), [])
        self.assertEqual(m.feed(6, "x", 10), [])
        self.assertEqual(m.feed(12, "x", 10)[0]["elapsed"], 6)

    def test_censoring(self):
        result = list(sweep(10, -1, limits=[1e6]))[0]
        self.assertEqual(result["missed"], 10)
        self.assertIsNone(result["median_delay"])

    def test_experiment(self):
        a, b, c = sweep(200, 1)
        self.assertGreater(a["early"], c["early"])
        self.assertLess(a["median_delay"], c["median_delay"])


class Retry(unittest.TestCase):
    def test_invalid_chunk_keeps_in_memory_state(self):
        with tempfile.TemporaryDirectory() as d:
            state = monitor()
            stream = io.StringIO("second,channel,reading\n10,x,10.2\n9,x,10.1\n")
            with self.assertRaises(ValueError):
                process(state, stream, io.StringIO(), Path(d) / "checkpoint")
            self.assertIsNone(state.channels["x"].last)
            self.assertEqual(state.channels["x"].detector.up, 0)
