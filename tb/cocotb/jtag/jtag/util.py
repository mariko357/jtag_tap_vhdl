import random
from cocotb.types import Range, LogicArray

rng = random.Random(1337)

def randint(range : Range) -> int:
    width = range.left - range.right + 1
    return rng.randint(0, (1 << width) - 1)

def randLogicArray(range : Range) -> LogicArray:
    i = randint(range)
    return LogicArray(i, range)