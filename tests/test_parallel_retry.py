import unittest
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from pocketflow import AsyncParallelBatchNode


class Parallel(AsyncParallelBatchNode):
    """Items "bad" and "late": "bad" always fails, "late" starts its work while "bad" is on its last attempt."""
    def __init__(self):
        super().__init__(max_retries=3)
        self.attempts, self.seen = [], []

    async def prep_async(self, shared):
        return ["bad", "late"]

    async def exec_async(self, item):
        if item == "late":
            await asyncio.sleep(0.05)
            return "ok"
        number = self.cur_retry
        self.attempts.append(number)
        if number == 2:
            await asyncio.sleep(0.01)
        self.seen.append(self.cur_retry)
        raise ValueError("bad")


class Flaky(AsyncParallelBatchNode):
    """Each item follows its own script of (delay, succeeds) pairs."""
    def __init__(self, plan):
        super().__init__(max_retries=3)
        self.plan, self.calls = plan, {k: [] for k in plan}

    async def prep_async(self, shared):
        return list(self.plan)

    async def exec_async(self, item):
        delay, succeeds = self.plan[item][len(self.calls[item])]
        number = self.cur_retry
        await asyncio.sleep(delay)
        self.calls[item].append((number, self.cur_retry))
        if not succeeds:
            raise ValueError(item)
        return item

    async def post_async(self, shared, prep_res, exec_res):
        shared["results"] = exec_res


class TestParallelRetry(unittest.TestCase):
    def test_always_failing_item_raises(self):
        node = Parallel()
        with self.assertRaises(ValueError):
            asyncio.run(node.run_async({}))
        self.assertEqual(node.attempts, [0, 1, 2])
        self.assertEqual(node.seen, [0, 1, 2])

    def test_items_retry_independently(self):
        node = Flaky({"A": [(0.05, False), (0, True)],
                      "B": [(0.01, False), (0.01, False), (0.2, True)]})
        shared = {}
        asyncio.run(node.run_async(shared))
        self.assertEqual(shared["results"], ["A", "B"])
        self.assertEqual(node.calls, {"A": [(0, 0), (1, 1)], "B": [(0, 0), (1, 1), (2, 2)]})


if __name__ == "__main__":
    unittest.main()
