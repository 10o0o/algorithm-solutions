# 세 용액
# https://acmicpc.net/problem/2473

import sys

input = sys.stdin.readline


def solve() -> None:
    n = int(input())
    a = sorted(map(int, input().split()))
    ans = a[:3]
    best_distance = abs(sum(ans))

    for i in range(n - 2):
        fixed = a[i]
        left, right = i + 1, n - 1

        while left < right:
            total = fixed + a[left] + a[right]
            distance = abs(total)

            if distance < best_distance:
                best_distance = distance
                ans = [fixed, a[left], a[right]]

            if total < 0:
                left += 1
            elif total > 0:
                right -= 1
            else:
                print(*ans)
                return

    print(*ans)


if __name__ == "__main__":
    solve()
