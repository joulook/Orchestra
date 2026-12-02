"""Gates and loop quiescence of the stub model."""
import asyncio
import unittest

from orchestra.adapter import PrefixChooser
from orchestra.stub import AnswerBook, Gates, quiescent


class GatesTests(unittest.TestCase):
    """Forced completion order, quiescence and the answer book."""
    def test_forced_completion_order_and_quiescence(self):
        async def main():
            gates, done_order = Gates(), []

            async def stub(key):
                gates.arrive(key)
                await gates.wait(key)
                done_order.append(key)

            tasks = [asyncio.ensure_future(stub(k)) for k in (("a", 1), ("b", 1), ("c", 1))]
            self.assertTrue(await quiescent(gates, lambda: False))
            self.assertEqual(len(gates.pending), 3)
            for k in (("c", 1), ("a", 1), ("b", 1)):
                gates.release(k)
                self.assertTrue(await quiescent(gates, lambda: False))
            await asyncio.gather(*tasks)
            self.assertEqual(done_order, [("c", 1), ("a", 1), ("b", 1)])
            # cancellation is recorded at the gate
            t = asyncio.ensure_future(stub(("d", 1)))
            await quiescent(gates, lambda: False)
            t.cancel()
            await asyncio.gather(t, return_exceptions=True)
            self.assertEqual(gates.cancelled, [("d", 1)])
        asyncio.run(main())

    def test_answer_book(self):
        book = AnswerBook(PrefixChooser([1, 0]), lambda n: ["x", "y"])
        self.assertEqual(book.next("a"), (("a", 1), "y"))
        self.assertEqual(book.next("a"), (("a", 2), "x"))


if __name__ == "__main__":
    unittest.main()
