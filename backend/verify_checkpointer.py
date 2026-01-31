import sys
import os

# Add the backend directory to sys.path to allow imports from src
sys.path.append(os.getcwd())

try:
    from src.agents.combined.graph import combined_graph
    from langgraph.checkpoint.memory import MemorySaver

    print(f"Checkpointer type: {type(combined_graph.checkpointer)}")
    
    if isinstance(combined_graph.checkpointer, MemorySaver):
        print("SUCCESS: MemorySaver checkpointer is configured.")
    else:
        print("FAILURE: Checkpointer is not MemorySaver.")
        
except Exception as e:
    print(f"Error during verification: {e}")
