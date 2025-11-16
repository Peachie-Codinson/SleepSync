# preprocess/task_adapter.py
from math import ceil

def convert_tasks_to_blocks(tasks):
    """
    Convert list of tasks: [{"name": "...", "hours": 3.5}, ...]
    into fixed 60-minute study blocks.
    """
    blocks = []
    block_id = 0
    for t in tasks:
        total_minutes = t["hours"] * 60
        # Number of 60-min blocks needed (at least 1)
        n_blocks = max(1, ceil(total_minutes / 60))
        
        for _ in range(n_blocks):
            blocks.append({
                "id": block_id,
                "task": t["name"],
                "duration": 60  # fixed 1-hour blocks
            })
            block_id += 1
    return blocks