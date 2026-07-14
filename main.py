from enum import Enum

# Every node returns one of these:
class Status(Enum):
    SUCCESS = 1
    FAILURE = 2

# shared memory 'blackboard'
state = {"question":"what is Python", "answer":None}
    
#-----------------
# leaf nodes
#-----------------

class CacheLookup:
    
    def tick(self,state):

        # hardcoding it purely for this toy example
        print("Checking cache...")

        return Status.FAILURE

class CallLLM:
    
    def tick(self,state):

        print()

        state["answer"] = "Python is a programming language"

        return Status.SUCCESS


class Display():
    
    def tick(self,state):

        print()

        print("Answer:")
        print(state["answer"])

        return Status.SUCCESS

class Selector:

    def __init__(self,*children):
        self.children = children

    def tick(self,state):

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

#--------------
# Build Tree
#--------------

tree = Selector(
    CacheLookup(),
    CallLLM()
)

# run tree
tree.tick(state)

Display().tick(state)