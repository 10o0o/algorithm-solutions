#
# @lc app=leetcode id=756 lang=python3
#
# [756] Pyramid Transition Matrix
#

# @lc code=start
from collections import defaultdict
from functools import cache


class Solution:
    def pyramidTransition(self, bottom: str, allowed: list[str]) -> bool:
        transitions = defaultdict(list)

        # 아래 두 블록 -> 위에 올릴 수 있는 블록들
        for a, b, c in allowed:
            transitions[a + b].append(c)

        @cache
        def dfs(row: str) -> bool:
            if len(row) == 1:
                return True

            def build(index: int, next_row: str) -> bool:
                if index == len(row) - 1:
                    return dfs(next_row)

                pair = row[index : index + 2]

                for top in transitions[pair]:
                    if build(index + 1, next_row + top):
                        return True

                return False

            return build(0, "")

        return dfs(bottom)


# @lc code=end
