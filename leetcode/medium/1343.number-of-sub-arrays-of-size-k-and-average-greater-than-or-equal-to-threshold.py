#
# @lc app=leetcode id=1343 lang=python3
#
# [1343] Number of Sub-arrays of Size K and Average Greater than or Equal to Threshold
#

# @lc code=start
class Solution:
    def numOfSubarrays(self, arr: list[int], k: int, threshold: int) -> int:
        arr = [0] + arr

        ans = 0
        s = sum(arr[:k])
        thres_s = threshold * k

        for i in range(len(arr) - k):
            s -= arr[i]
            s += arr[i + k]

            if s >= thres_s:
                ans += 1

        return ans


# @lc code=end
