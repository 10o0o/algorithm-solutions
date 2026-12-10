def solve() -> None:
    N, C = map(int, input().split())

    f0, f1 = 0, 2**32 - 1
    ans = []

    while N:
        N -= 1
        T, A = map(int, input().split())
        if T == 1:
            f0 &= A
            f1 &= A
        elif T == 2:
            f0 |= A
            f1 |= A
        else:
            f0 ^= A
            f1 ^= A

        C = (C & f1) | (~C & f0)
        ans.append(C)

    print(*ans, sep="\n")


if __name__ == "__main__":
    solve()
