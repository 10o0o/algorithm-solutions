#
# @lc app=leetcode id=448 lang=python3
#
# [448] Find All Numbers Disappeared in an Array
#

# @lc code=start
class Solution:
    def findDisappearedNumbers(self, nums: list[int]) -> list[int]:
        n = len(nums)
        s = set(nums)
        ans = []

        for i in range(1, n + 1):
            if i not in s:
                ans.append(i)

        return ans


# @lc code=end
