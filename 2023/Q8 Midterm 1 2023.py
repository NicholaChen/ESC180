def is_almost_symmetric(M):
    errors = []

    for i in range(len(M)):
        for j in range(i):
            # pairs of (i, j) where i > j
            if M[i][j] != M[j][i]:
                errors.append((i,j))

    if len(errors) == 0:
        return True # no errors, you can swap two identical numbers
    elif len(errors) == 1:
        # you have to swap with an element on main diagonal

        for i in range(len(M)):
            if M[i][i] == M[errors[0][0]][errors[0][1]] or M[i][i] == M[errors[0][1]][errors[0][0]]:
                return True
    elif len(errors) == 2:
        # switch two errors

        err1_values = [M[errors[0][0]][errors[0][1]], M[errors[0][1]][errors[0][0]]]
        err2_values = [M[errors[1][0]][errors[1][1]], M[errors[1][1]][errors[1][0]]]

        err1_values.sort()
        err2_values.sort()

        if err1_values == err2_values:
            return True

    return False

print(is_almost_symmetric([[1,3,4],[2,5,2],[4,3,9]]))
