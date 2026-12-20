def optimize_matrix(A):
    min_matrix = None
    min_sum = None

    for a in [-2, -1, 1, 2]:
        for b in [-2, -1, 1, 2]:
            for c in [-2, -1, 1, 2]:
                for d in [-2, -1, 1, 2]:
                    result = multiply(A, [[a, b], [c, d]])

                    if min_sum == None:
                        min_sum = result[0][1] ** 2 + result[1][0] ** 2
                        min_matrix = [[a,b],[c,d]]
                    elif  result[0][1] ** 2 + result[1][0] ** 2 < min_sum:
                        min_sum = result[0][1] ** 2 + result[1][0] ** 2
                        min_matrix = [[a,b],[c,d]]
    return min_matrix

def multiply(A, B):
    return [
        [A[0][0] * B[0][0] + A[0][1] * B[1][0], A[0][0] * B[0][1] + A[0][1] * B[1][1]],
        [A[1][0] * B[0][0] + A[1][1] * B[1][0], A[1][0] * B[0][1] + A[1][1] * B[1][1]]
    ]