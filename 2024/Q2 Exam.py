def num_tasks(tasks, elf_name):
    count = 0
    for k, v in tasks.items():
        if v == elf_name:
            count += 1
    
    return count

def hardest_worker(tasks):
    counts = {}

    for k,v in tasks.items():
        if v in counts:
            counts[v] += 1
        else:
            counts[v] = 1
    
    hardest_worker = v
    hardest_worker_count = counts[v]

    for k,v in counts.items():
        if v > hardest_worker_count:
            hardest_worker_count = v
            hardest_worker = k
    
    return hardest_worker