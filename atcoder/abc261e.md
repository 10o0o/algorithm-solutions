---
title: "ABC 261 E - Many Operations"
updated: "2026-12-10"
tags: ["bitmask", "composition"]
url: "https://atcoder.jp/contests/abc261/tasks/abc261_e"
solution: "abc261e.py"
---

# ABC 261 E - Many Operations

- **Failure Code:** `MOD`
- **Key Observation:** 비트 연산(AND/OR/XOR)은 자리올림이 없어 비트별 독립이며, 연산 $1 \sim i$의 합성 함수 $f_i: \{0,1\} \to \{0,1\}$는 초기값 `f0 = 0`, `f1 = (1 << 30) - 1` 두 정수에 연산을 누적 적용해 $O(1)$로 유지하고 `x = (x & f1) | (~x & f0)`로 전이할 수 있다.
- **Mistake / Counterexample:** 매 단계 $i$에서 연산 $1 \sim i$를 처음부터 다시 적용하는 구조를 놓쳤고, `C = 0, op1 = XOR 1, op2 = AND 1`처럼 이전 단계 출력 `X`의 비트가 뒤집힐 때 단일 값 추적(`C` 하나)으로는 다음 입력 비트의 결과를 알 수 없다.
- **Next Action:** `d3` Re-solve에서 힌트 없이 `(f0, f1)` 합성 모델링과 `sys.stdin.buffer.read` 빠른 I/O로 재구현.
