def shortest_composition(N):
    return bfs(N, [(1, [])], depth=1, seen={1})

def bfs(N, level, depth, seen):
    if depth > 10 or len(level) == 0:
        return None

    next_level = []
    for value, chain in level:
        for i in range(1,N+1):
            exec("result = f"+str(i)+"("+str(value)+")", globals())
            new_chain = chain + ["f"+str(i)]

            if result == 1:
                return new_chain
            if result not in seen:
                seen.add(result)
            
                next_level.append((result, new_chain))
    
    return bfs(N, next_level, depth+1, seen)

def f1(x):
    return x + 5

def f2(x):
    return x * 2

def f3(x):
    return x - 11

print(shortest_composition(3))
