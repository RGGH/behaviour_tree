# Behavior Trees in Python: Building a Simple Decision-Making Tree

Behavior trees are a way of organizing decision-making logic into a tree of small, reusable pieces. They started out in video game AI—controlling how non-player characters decide what to do—but they've since become popular anywhere you need modular, readable control flow: robotics, and more recently, orchestrating steps in LLM-powered applications (check the cache, otherwise call the model, otherwise fall back to something else).

In this tutorial, you'll build a tiny behavior tree from scratch that simulates a common pattern: check a cache first, and only call an expensive LLM if the cache misses.

<img width="994" height="631" alt="image-1" src="https://github.com/user-attachments/assets/86b1cbf3-060e-49c2-aa92-b391f8977b4d" />


**In this tutorial, you'll learn how to:**

- Represent node outcomes with an `Enum`
- Share data between nodes using a **blackboard** pattern
- Write **leaf nodes** that do actual work
- Write a **composite node** (`Selector`) that controls how children run
- Assemble leaves and composites into a working tree
- Trace through execution to understand *why* the tree behaves the way it does

## Prerequisites

You should be comfortable with basic Python classes and the `enum` module. No third-party packages are required—everything here is pure Python.

## Step 1: Define the Possible Outcomes With an `Enum`

Every node in a behavior tree needs to report back how it went. Rather than passing around `True`/`False` or magic strings, you define a small `Enum`:

```python
from enum import Enum

class Status(Enum):
    SUCCESS = 1
    FAILURE = 2
```

Using an `Enum` here instead of booleans has two benefits:

1. **Readability.** `Status.SUCCESS` is unambiguous, whereas a bare `True` returned from deep inside a tree doesn't tell you *what* succeeded.
2. **Room to grow.** Real behavior tree implementations often add a third state, `RUNNING`, for actions that take more than one tick to complete (like a robot moving to a location). Having an `Enum` in place makes that extension trivial later.

## Step 2: Create a Shared Blackboard

Nodes need a way to pass information to each other—the result of a cache check, the answer from an LLM call, and so on. The classic behavior tree solution is a **blackboard**: a single shared piece of state that every node can read from and write to.

```python
state = {"question": "what is Python", "answer": None}
```

It's nothing fancier than a dictionary. Each node's `tick` method will receive this dictionary and can read or update whatever keys it needs. This keeps nodes **decoupled**—`CallLLM` doesn't need to know that `Display` exists, it just needs to know that whatever it writes to `state["answer"]` will be there for someone else to use later.

> **Note:** In this toy example, `state` is a module-level variable for simplicity. In a larger application, you'd typically pass a fresh blackboard object into the tree explicitly rather than relying on a global.

## Step 3: Build Your Leaf Nodes

**Leaf nodes** are where the actual work happens—they're the "doing" part of the tree, as opposed to composite nodes, which are the "deciding" part. Every node in this tutorial follows the same contract: a `tick(state)` method that reads/writes the blackboard and returns a `Status`.

### `CacheLookup`

```python
class CacheLookup:

    def tick(self, state):
        # hardcoding it purely for this toy example
        print("Checking cache...")
        return Status.FAILURE
```

This node pretends to check a cache for an existing answer. In a real implementation, it might look up `state["question"]` in a dictionary or a database. Here it's hardcoded to always report `Status.FAILURE`, simulating a cache miss so you can see the fallback behavior in action.

### `CallLLM`

```python
class CallLLM:

    def tick(self, state):
        print()
        state["answer"] = "Python is a programming language"
        return Status.SUCCESS
```

This node simulates the "expensive" fallback: it writes an answer into the blackboard and reports success. Notice that this node doesn't return the answer directly—it writes it to the shared `state`. That's the blackboard pattern doing its job: any later node can pick up `state["answer"]` without `CallLLM` needing to know who's listening.

### `Display`

```python
class Display():

    def tick(self, state):
        print()
        print("Answer:")
        print(state["answer"])
        return Status.SUCCESS
```

`Display` doesn't compute anything—it just reads `state["answer"]` and prints it. It always succeeds, since printing can't really fail here.

## Step 4: Build a Composite Node — the `Selector`

Leaf nodes do work; **composite nodes** control *which* leaves run and *when*. The `Selector` you'll build implements one of the two most common composite behaviors in behavior trees:

> Try each child in order. Stop and succeed as soon as one child succeeds. If every child fails, the selector itself fails.

This is essentially an "OR" over its children—try the cache, *or else* call the LLM.

```python
class Selector:

    def __init__(self, *children):
        self.children = children

    def tick(self, state):
        print("\nSelector starts")

        for child in self.children:
            print(f"Trying {child.__class__.__name__}")
            result = child.tick(state)
            print(result)

            if result == Status.SUCCESS:
                print("Selector succeeds\n")
                return Status.SUCCESS

        print("Selctor failed\n")
        return Status.FAILURE
```

A few things worth pointing out:

- `*children` lets you construct a `Selector` with any number of child nodes: `Selector(a, b, c)`.
- The `for` loop is short-circuiting: as soon as one child returns `Status.SUCCESS`, the loop returns immediately without ticking the remaining children.
- The `Selector` doesn't know or care *what* its children are—`CacheLookup`, `CallLLM`, or another `Selector` nested inside it would all work identically, as long as each one implements `tick(state)`. This is what makes behavior trees composable: composites can contain other composites.

> **Note:** The complementary composite node, not used in this example, is usually called a `Sequence`. It runs children in order and stops (failing) as soon as one fails—an "AND" instead of an "OR." You'll build one yourself in the exercises below.

## Step 5: Assemble the Tree

With the leaves and the composite defined, building the tree is just a matter of nesting constructor calls:

```python
tree = Selector(
    CacheLookup(),
    CallLLM()
)
```

This reads almost like a sentence: *"try the cache lookup, otherwise call the LLM."* That readability is the main selling point of behavior trees over deeply nested `if`/`else` chains—the structure of the code mirrors the structure of the decision-making.

## Step 6: Run the Tree

Ticking a behavior tree means calling `tick()` on the root node, which cascades down through its children:

```python
tree.tick(state)
Display().tick(state)
```

Run the full script, and you'll see:

```
Selector starts
Trying CacheLookup
Checking cache...
Status.FAILURE

Trying CallLLM

Status.SUCCESS
Selector succeeds

Answer:
Python is a programming language
```

## Step 7: Trace Through the Execution

Walking through what just happened, tick by tick, makes the control flow concrete:

1. `tree.tick(state)` calls `Selector.tick(state)`.
2. The `Selector` tries its first child, `CacheLookup`. It prints `"Checking cache..."` and returns `Status.FAILURE`.
3. Because the result wasn't `SUCCESS`, the `Selector`'s loop moves on to the next child, `CallLLM`.
4. `CallLLM` writes `"Python is a programming language"` into `state["answer"]` and returns `Status.SUCCESS`.
5. The `Selector` sees `SUCCESS`, prints `"Selector succeeds"`, and returns immediately—`CallLLM` was the last child anyway, but if there had been more children after it, they'd have been skipped.
6. Back outside the tree, `Display().tick(state)` reads `state["answer"]` and prints it.

The key insight: **the `Selector` never needed to know *how* `CacheLookup` or `CallLLM` did their jobs.** It only cared about the `Status` each one returned. That separation is what lets you swap in a real cache backend or a real API call later without touching the tree structure at all.

## Going Further

A few ways to extend what you've built, roughly in order of difficulty:

**1. Add a `Sequence` composite.**

```python
class Sequence:

    def __init__(self, *children):
        self.children = children

    def tick(self, state):
        for child in self.children:
            result = child.tick(state)
            if result == Status.FAILURE:
                return Status.FAILURE
        return Status.SUCCESS
```

Try building `tree = Sequence(CacheLookup(), Display())` and predict what happens before you run it.

**2. Make `CacheLookup` actually cache something.**

Give it access to a real `dict` cache, and have `CallLLM` write its answer into that cache on success. Run the tree twice with the same question and watch the second run take the cache path.

**3. Add a `RUNNING` status.**

Real behavior trees often need an action that doesn't finish in a single tick—imagine an LLM call that takes several ticks to stream back a response. Add `RUNNING = 3` to `Status`, and think through how `Selector` and `Sequence` would need to change to handle a child that returns `RUNNING` instead of immediately succeeding or failing.

**4. Wrap the whole thing at the top with a `Sequence`.**

Right now, `Display().tick(state)` is called manually after the tree runs. Fold it into the tree itself: `Sequence(Selector(CacheLookup(), CallLLM()), Display())`. This is closer to how a real tree would be structured—one root, no manual steps outside of it.

## Conclusion

You built a minimal behavior tree with:

- A `Status` enum to standardize how nodes report outcomes
- A blackboard dictionary for nodes to share state
- Leaf nodes (`CacheLookup`, `CallLLM`, `Display`) that do the actual work
- A `Selector` composite node that tries children in order until one succeeds

Small as it is, this structure scales surprisingly well. Swap `CacheLookup` for a real cache client, `CallLLM` for a real API call, add a `Sequence` and a retry `Decorator` node, and you have the bones of a genuinely useful control-flow system for anything that needs to try several strategies in order—exactly the kind of "try this, fall back to that" logic that's easy to write once but painful to maintain as a tangle of `if`/`elif`/`else`.
