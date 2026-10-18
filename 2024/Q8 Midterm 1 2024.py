def E(x1, x2, x3, x4):
    pass

def minimum_energy(epsilon):
    energies = {}

    for x_1 in [-1,1]:
        for x_2 in [-1,1]:
            for x_3 in [-1,1]:
                for x_4 in [-1,1]:
                    energies[(x_1,x_2,x_3,x_4)] = E(x_1,x_2,x_3,x_4)
    
    minimum = energies[(-1,-1,-1,-1)]

    for value in energies.values():
        if value < minimum:
            minimum = value

    results = []
    for k, v in energies.values():
        if v <= minimum + epsilon:
            results.append(k)

    return results