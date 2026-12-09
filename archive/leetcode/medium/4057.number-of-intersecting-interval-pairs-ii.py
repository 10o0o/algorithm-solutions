#
# @lc app=leetcode id=4057 lang=python3
#
# [4057] Number of Intersecting Interval Pairs II
#

# @lc code=start
class Solution:
    def countIntersectingIntervals(self, intervals: list[list[int]]) -> int:
        times = set()

        for s, e in intervals:
            times.add(s)
            times.add(e + 1)

        times = sorted(times)
        t_to_i = {t: i for i, t in enumerate(times)}

        n = len(times)
        add = [0] * (n)
        rm = [0] * (n)

        for s, e in intervals:
            add[t_to_i[s]] += 1
            rm[t_to_i[e + 1]] += 1

        active = 0
        ans = 0

        for i in range(n):
            active -= rm[i]

            if add[i] != 0:
                ans += active * add[i]
                ans += add[i] * (add[i] - 1) // 2
                active += add[i]

        return ans


# @lc code=end
