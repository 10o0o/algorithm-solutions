# PRD: High-Rank CP AI Training OS (`algorithm-solutions` 전면 개편)

## 1. Introduction / Overview

현재 `algorithm-solutions` 저장소는 과거(2026-10) 구축된 대규모 메타문서(`docs/` ~150KB, `.specify/`, `.superpowers/`)와 감사 중심 기록 체계의 높은 행정 비용 때문에 2026-11-27(`c77f8bc`) 루트 AI 파일(`AGENTS.md`, `CLAUDE.md`, `ROADMAP.md`, `STATE.md`)이 삭제된 상태다. 이로 인해 `.agents/skills/*` 4종, `unittest` 2건, `scripts/validate_notes.py` 8건이 모두 깨져 있으며, 기존 커리큘럼 또한 AtCoder Blue(1600) 중심의 토픽 순회 구조라 **AtCoder 하이랭크(Orange 2400+ / Red 2800+) 및 Codeforces Red(GM 2400+)** 목표와 맞지 않는다.

본 PRD는 기존 풀이 자산(`atcoder/`, `baekjoon/`, `cses/`, `contests/`, `knowledge/`)은 보존하되 구 메타문서·관료주의를 전면 제거하고, **Python(PyPy3) 주력 + C++20 옵션 듀얼 지원** 기반의 초경량 실전형 AI 협업 CP 훈련 OS("Lean High-Rank Training OS")로 저장소를 재구축하는 요구사항을 정의한다.

- **대상 사용자 및 핸들:** `10o0o` (AtCoder 1090 Green / ABC482 기준, Codeforces Unrated, BOJ, LeetCode)
- **핵심 훈련 철학:** Um_nik의 깊이(태그 숨김 `+200` 아카이브) vs 속도(ThemeCP·버추얼) 분리, `-is-this-fft-` 자기기만 방지, 균형 스파링 AI 코칭(L1→L3 단계 힌트 + `cp-stress` 무스포일러 최소 반례 + `D+3`/`D+14` Re-solve 간격 반복)

---

## 2. Goals

- **깨진 저장소 & CI 100% 복구:** 구 메타문서·감사 테스트를 제거하고 `archive/leetcode/` 분리 및 깨진 링크 7건을 수정하여 `make check`와 GitHub Actions CI가 0 오류로 통과한다.
- **초경량 AI 코칭 체계 확립:** `AGENTS.md`(≤60줄), `CURRICULUM.md`, `TRACKER.yaml`, 실전형 4대 스킬(`cp-coach`, `cp-stress`, `cp-postmortem`, `cp-library`)로 문서 행정 비용을 90% 이상 줄이면서 균형 스파링 가드레일을 강제한다.
- **Python(PyPy3) 주력 + C++20 듀얼 파이프라인:** `companion_router.py`, `stress.py`, `validate_notes.py`, `templates/`, `lib/`, `Makefile`, `.vscode/`가 모두 Python을 기본값으로 동작하되 `--lang cpp` / `.cpp` 확장을 매끄럽게 지원한다.
- **자동화된 훈련 루프 인프라:** `10o0o` 핸들의 AtCoder/Codeforces 공개 API 동기화 + **태그 숨김 `+200` 미해결 문제 픽업 CLI(`scripts/sync_stats.py`)**, Re-solve 복습 큐 & 5종 실패코드(`OBS`/`MOD`/`KNOW`/`IMPL`/`SPEED`) 집계 CLI(`scripts/tracker.py`), 그리고 무스포일러 최소 반례 스트레스 테스터(`scripts/stress.py`)를 제공한다.
- **검증된 개인 CP 라이브러리 기반 마련:** PyPy3 최적화 스타터 라이브러리(`lib/py/`)와 단위 테스트, `yosupo/`(Library Checker) 라우팅 경로를 구축한다.

---

## 3. User Stories

### US-001: 구 메타문서 정리, LeetCode 아카이브 분리 및 노트 검증 경량화
**Tier:** standard  
**Description:** As a competitive programmer (`10o0o`), I want legacy meta-docs and broken tests removed, LeetCode files moved to `archive/leetcode/`, broken links in preserved notes fixed, and `validate_notes.py` updated for `.py`/`.cpp` dual support so that the repository starts from a clean, green baseline.

**Acceptance Criteria:**
- [ ] 구 메타문서·Spec 디렉터리 및 깨진 레거시 테스트 제거: `docs/`, `.specify/`, `.superpowers/`, `tests/test_checkpoint_contract.py`, `tests/test_retired_site.py` 삭제
- [ ] 기존 `leetcode/` 디렉터리(207 `.py` + 3 `.md`)를 `archive/leetcode/`로 이동하고 `atcoder/`, `baekjoon/`, `cses/`, `contests/`, `knowledge/` 보존
- [ ] 보존된 노트의 깨진 링크 7건 수정: `atcoder/abc176d.md`, `atcoder/abc277e.md`, `knowledge/data-structures/segment-tree.md`
- [ ] `yosupo/.gitkeep`, `lib/py/.gitkeep`, `lib/cpp/.gitkeep` 생성 및 `.gitignore` 정리(`/.specify/workflows/runs/` 제거, C++ 컴파일 산출물 `*.out` 등 추가)
- [ ] `scripts/validate_notes.py` 리팩터링: `archive/` 제외, `yosupo` 플랫폼 지원, 문제 노트 `solution` 필드에 `.py` 및 `.cpp` 모두 허용, 신규 초경량 10줄 복기 포맷 허용(YAML frontmatter, H1==`title`, raw HTML 금지, 깨진 로컬 링크 금지 유지)
- [ ] `tests/test_validate_notes.py`가 `.py`/`.cpp` 듀얼 검증, `yosupo` 경로, `archive/` 제외, 초경량 복기 통과 케이스를 검증
- [ ] `uv run --frozen python -m unittest discover -s tests -v` 및 `uv run --frozen python scripts/validate_notes.py`가 오류 0건으로 통과
- [ ] Typecheck passes

---

### US-002: 핵심 운영 문서(`AGENTS.md`, `CURRICULUM.md`, `README.md`) 및 초기 `TRACKER.yaml` 구축
**Tier:** simple  
**Description:** As a learner aiming for AtCoder Orange/Red and Codeforces Red, I want a concise root rulebook (`AGENTS.md`), a 4-phase high-rank curriculum (`CURRICULUM.md`), a clean entry `README.md`, and an initialized `TRACKER.yaml` for handle `10o0o` so that every study session follows consistent high-rank principles without bureaucracy.

**Acceptance Criteria:**
- [ ] `AGENTS.md` 작성 (60줄 이하): 균형 스파링 규칙(기본 풀이 코드 5줄 초과 작성 금지, L1→L3 단계 힌트, WA/TLE 시 `cp-stress` 최소 반례 우선, 명시 요청 시 해제하되 `D+3`/`D+14` Re-solve 자동 등록, 실전/측정 버추얼 중 AI 전면 차단), Python(PyPy3) 주력 + C++20 옵션, `uv` 단일 `.venv` 및 `Fast Check` / `Full Check` 명령 명시
- [ ] `CURRICULUM.md` 작성: Phase 1(AtCoder Blue 1600 / CF Expert 1600) → Phase 2(Yellow 2000 / CM-Master) → Phase 3(Orange 2400 / IM-GM) → Phase 4(Red 2800+ / CF Red-IGM) 로드맵, Python/PyPy3 주력 및 C++20 선택 전환 기준, 주 10~15시간 루틴(ThemeCP/버추얼 2~3회 + 태그숨김 `+200` 아카이브 2~3회 + 매일 Re-solve + 주말 실전), 검증 자원(ThemeCP, Kenkoooo, USACO Guide, YouKn0wWho, ITMO EDU, CP-Algorithms, EDPC, Typical 90, ARC/AGC, Library Checker) 매핑, 5종 실패코드(`OBS`/`MOD`/`KNOW`/`IMPL`/`SPEED`) 정의
- [ ] `TRACKER.yaml` 생성: `10o0o` 핸들(`atcoder`, `codeforces`, `baekjoon`, `leetcode`), `preferences`(primary_lang `py`, optional_langs `[cpp]`, weekly_hours `"10-15"`, coaching_mode `balanced_sparring`), 초기 `ratings`(AtCoder 1090 Green / 2026-10-31 ABC482; Codeforces unrated), `phase: 1`, `resolve_queue: []`, `mistakes: []`, `contests`에 `abc482` 초기 기록 포함
- [ ] `README.md` 작성: 1페이지 분량 빠른 시작, 디렉터리 구조, 핵심 `make` 명령어, `AGENTS.md` / `CURRICULUM.md` / `TRACKER.yaml` 링크 포함
- [ ] `TRACKER.yaml`이 `pyyaml` `safe_load`로 오류 없이 파싱되고, `README.md`·`AGENTS.md`·`CURRICULUM.md`의 모든 상대 링크가 실제 파일을 가리킴
- [ ] `uv run --frozen python scripts/validate_notes.py` 통과
- [ ] Typecheck passes

---

### US-003: `TRACKER.yaml` 관리 CLI (`scripts/tracker.py`) 및 단위 테스트 구현
**Tier:** standard  
**Description:** As a learner practicing spaced repetition and weakness-driven study, I want a CLI tool (`scripts/tracker.py`) to validate `TRACKER.yaml`, manage the `D+3`/`D+14` Re-solve queue, and aggregate the 5 failure codes so that review scheduling and topic triggers are deterministic and effortless.

**Acceptance Criteria:**
- [ ] `scripts/tracker.py` 구현 (Python stdlib + `pyyaml`만 사용, `--tracker` 경로 오버라이드 지원, 임시 파일 후 원자적 교체 저장):
  - `validate`: `TRACKER.yaml` 스키마 검증(필수 키, 핸들, `phase` 1..4, 실패코드 `OBS|MOD|KNOW|IMPL|SPEED`, `YYYY-MM-DD` 날짜 형식, `resolve_queue` 상태 `d3|d14|graduated`)
  - `enqueue <problem_id> --platform <atcoder|codeforces|cses|baekjoon|yosupo> --url <https-url> --code <CODE> [--note "..."] [--today YYYY-MM-DD]`: Re-solve 큐에 `stage: d3`, `due_date = today + 3일`로 등록/갱신하고 `mistakes` 로그에 기록
  - `pass <problem_id> [--today YYYY-MM-DD]`: `d3` → `d14`(`today + 14일`), `d14` → `graduated`(`graduated_on = today`) 승급
  - `fail <problem_id> [--today YYYY-MM-DD]`: `stage: d3`, `due_date = today + 3일`로 리셋
  - `due [--today YYYY-MM-DD]`: 기한 도래(`due_date <= today`) 미졸업 항목을 날짜순 출력
  - `stats`: 5종 실패코드별 빈도 집계 및 `KNOW` ≥ 2회 누적 시 온디맨드 토픽 학습 트리거 안내 출력
- [ ] `tests/test_tracker.py` 작성: 정상/비정상 스키마, `enqueue`→`pass`→`graduated` 전이, `fail` 리셋, `due` 필터링, `stats` 집계 및 `KNOW` 트리거를 임시 디렉터리에서 검증
- [ ] `uv run --frozen python scripts/tracker.py validate`가 루트 `TRACKER.yaml`에서 종료코드 0으로 통과
- [ ] `uv run --frozen python -m unittest tests/test_tracker.py -v` 통과
- [ ] Typecheck passes

---

### US-004: 공개 API 레이팅 동기화 및 태그 숨김 `+200` 문제 픽업 CLI (`scripts/sync_stats.py`) 구현
**Tier:** hard  
**Description:** As a learner (`10o0o`) training on AtCoder and Codeforces, I want a CLI (`scripts/sync_stats.py`) that syncs my public AtCoder/Codeforces ratings and solved sets and picks unsolved `+200` problems with algorithm tags strictly hidden by default so that I can practice blind problem recognition without spoilers.

**Acceptance Criteria:**
- [ ] `scripts/sync_stats.py` 구현 (Python stdlib `urllib.request` + `pyyaml` 사용, 네트워크 타임아웃 설정, `solved.ac` 등 Cloudflare 보호 사이트 접근/스크래핑 일절 금지):
  - `sync [--platform all|atcoder|codeforces] [--tracker TRACKER.yaml] [--cache-dir .local/cache]`:
    - Codeforces 공개 API(`user.info`, `user.status`, `problemset.problems`) 조회 및 `.local/cache/` 저장
    - AtCoder 공개 엔드포인트(`users/<handle>/history/json`) 및 Kenkoooo 공개 API(`problems.json`, `problem-models.json`, `user/submissions`) 조회 및 `.local/cache/` 저장
    - `TRACKER.yaml`의 `ratings` 스냅샷과 `last_synced`만 원자적으로 갱신하며 `resolve_queue`와 `mistakes`는 절대 덮어쓰지 않음
    - 오프라인·타임아웃·HTTP 오류 시 `TRACKER.yaml`을 손상시키지 않고 명확한 에러 메시지와 함께 비정상 종료
  - `pick --platform <atcoder|codeforces> [--offset 200] [--band 150] [--count 1] [--seed N] [--show-tags] [--tracker TRACKER.yaml] [--cache-dir .local/cache]`:
    - 캐시된 문제 카탈로그와 기해결(AC) 목록을 필터링하여 `[base_rating + offset - band/2, base_rating + offset + band/2]` 구간의 미해결 문제 선정 (Codeforces가 Unrated인 경우 기본 기준 `1200` 사용, `--base`로 수동 지정 가능)
    - **핵심 스포일러 방지 조건:** 기본 출력에는 문제 ID, 제목, 난이도/레이팅, URL만 출력하고 **알고리즘 태그를 절대 출력하지 않음** (`--show-tags`를 명시한 경우에만 태그 출력)
- [ ] `tests/test_sync_stats.py` 작성: 모든 HTTP 호출을 목/픽스처로 주입하여 100% 오프라인 환경에서 CF/AtCoder 동기화 파싱, Unrated CF 기본값(1200), AC 제외, `+200` 난이도 필터, 기본 태그 비노출 및 `--show-tags` 동작, 네트워크 실패 시 `TRACKER.yaml` 무손상 보존 검증
- [ ] `uv run --frozen python -m unittest tests/test_sync_stats.py -v`가 오프라인에서 통과
- [ ] Typecheck passes

---

### US-005: 듀얼 언어 템플릿, Competitive Companion 라우터 확장 및 자동 스트레스 테스터(`scripts/stress.py`) 구축
**Tier:** hard  
**Description:** As a Python-primary CP learner with an optional C++20 track, I want `companion_router.py` extended for `--lang py|cpp` and `judge.yosupo.jp`, clean templates (Python/C++20/stress/10-line postmortem), and a universal `scripts/stress.py` runner so that I can import problems seamlessly and generate minimal WA counterexamples without spoiling bugs.

**Acceptance Criteria:**
- [ ] 템플릿 정비 및 생성:
  - `templates/python.py`: 기존 플레이스홀더(`$name$`, `$url$`, `$CURSOR_PLACEHOLDER`) 호환 유지하며 PyPy3 친화 빠른 I/O 유지
  - `templates/cpp20.cpp`: C++20 표준 헤더·빠른 I/O·`#ifdef LOCAL` 디버그 매크로 포함, `g++ -std=c++20 -O2 -Wall -Wextra -fsyntax-only templates/cpp20.cpp` 경고 0건 통과
  - `templates/stress_gen.py`: `--seed` 및 선택적 `--scale`을 받는 경량 랜덤 입력 생성기 스타터
  - `templates/postmortem.md` 및 `templates/contest-postmortem.md`: 10~15줄 초경량 복기 템플릿(YAML frontmatter, 핵심 아이디어 1줄, 실패코드, 반례, Re-solve 여부)
- [ ] `scripts/companion_router.py` 확장:
  - `--lang {py,cpp}` 옵션 추가(기본값 `py`, 환경변수 `COMPANION_LANG` 지원) — `cpp` 선택 시 `templates/cpp20.cpp` 기반 `.cpp` 파일과 CPH 메타데이터 생성
  - `judge.yosupo.jp/problem/<slug>` URL을 `yosupo/<slug>.<ext>`로 라우팅 추가
  - 기존 보안 검증(HTTPS 강제, 경로 탈출 차단, 기존 파일 덮어쓰기 금지, `--recover` 동작) 100% 유지
- [ ] `scripts/stress.py` 신규 구현:
  - CLI: `--sol <path> --brute <path> --gen <path> [--cases 200] [--timeout 2.0] [--out-dir .local/stress] [--checker <path>] [--sanitize]`
  - `.py`(현재 `sys.executable`)와 `.cpp`(`g++ -std=c++20 -O2 -Wall -Wextra` 1회 컴파일, `--sanitize` 시 `-fsanitize=address,undefined`)를 자동 감지하여 `py vs py`, `cpp vs py`, `cpp vs cpp` 조합 모두 실행
  - 결정론적 시드(`1..cases`)로 테스트 실행, 공백 정규화 비교(또는 `--checker` 종료코드 0 판정), 불일치/RTE/TLE 발견 시 `--out-dir`에 `input.txt`, `expected.txt`, `actual.txt`, `meta.json` 저장 후 최소 반례 요약을 출력하고 비정상 종료코드 반환
  - 생성기가 `--scale`을 지원하는 경우 더 작은 입력을 우선 탐색해 작은 반례를 우선 획득
- [ ] `tests/test_companion_router.py` 확장(`--lang cpp`, `yosupo` 라우팅) 및 `tests/test_stress.py` 작성(`.py` vs `.py` 통과/불일치 반례 저장, `.cpp` vs `.py` 컴파일·불일치 검출, TLE/RTE 감지, 커스텀 체커 검증)
- [ ] `uv run --frozen python -m unittest tests/test_companion_router.py tests/test_stress.py -v` 통과
- [ ] Typecheck passes

---

### US-006: PyPy3 최적화 스타터 CP 라이브러리(`lib/py/`) 및 `lib/cpp/` 슬롯 구축
**Tier:** standard  
**Description:** As a Python(PyPy3)-primary competitor preparing for 2000–2400+ problems, I want a unit-tested, PyPy3-optimized starter library in `lib/py/` and a ready `lib/cpp/` slot so that my core data structures are fast, bug-free, and ready for Library Checker verification.

**Acceptance Criteria:**
- [ ] `lib/README.md` 작성: 라이브러리 승격 기준(직접 구현 + 단위 테스트/Library Checker 검증본만 승격) 및 **PyPy3 상수 시간 최적화 치트시트**(`sys.stdin.buffer.read`, 반복형 DFS/세그트리, 튜플·딕셔너리 남용 회피, 재귀 한계·객체 오버헤드 주의) 포함
- [ ] `lib/py/` 스타터 모듈 4종 구현 (Python 3.12 / PyPy3 호환, 외부 의존성 없음):
  - `lib/py/fast_io.py`: 바이트 버퍼 기반 고속 정수/토큰 입력 리더 및 출력 버퍼 헬퍼
  - `lib/py/dsu.py`: 반복형 경로 압축(path halving) + 크기 기준 합치기(union by size) DSU
  - `lib/py/segtree.py`: ACL 인터페이스(`op`, `e`, `set`, `get`, `prod`, `all_prod`, `max_right`)를 따르는 반복형 `2*n` 세그먼트 트리
  - `lib/py/fenwick.py`: 1-indexed BIT (`add`, `sum`, `range_sum`, `lower_bound`)
- [ ] `lib/cpp/README.md` 작성: `g++ -std=c++20` 플래그, 선택적 AtCoder Library(ACL) 로컬 배치 경로(`third_party/ac-library`) 안내 및 승격 기준 명시
- [ ] `tests/test_lib_py.py` 작성: `fast_io`, `dsu`, `segtree`, `fenwick`에 대한 경계값 및 랜덤 브루트포스 대조 테스트
- [ ] `uv run --frozen python -m unittest tests/test_lib_py.py tests/test_segtree.py -v` 통과
- [ ] Typecheck passes

---

### US-007: 실전형 AI 코칭 스킬 4종(`.agents/skills/`) 전면 교체 및 정합성 테스트
**Tier:** standard  
**Description:** As a user training daily with an AI agent, I want the 4 legacy heavy documentation skills replaced with 4 lean, sparring-oriented CP skills (`cp-coach`, `cp-stress`, `cp-postmortem`, `cp-library`) wired to the new CLI tools so that the AI enforces anti-spoiler rules automatically.

**Acceptance Criteria:**
- [ ] 구 스킬 4종 디렉터리 삭제: `.agents/skills/study-algorithms`, `.agents/skills/review-algorithm-problem`, `.agents/skills/record-algorithm-knowledge`, `.agents/skills/review-algorithm-contest`
- [ ] 신규 스킬 4종 작성 (각 파일 80줄 이내, 유효한 YAML frontmatter `name`/`description` 포함, 실제 저장소 파일·CLI 명령만 참조):
  - `.agents/skills/cp-coach/SKILL.md`: `TRACKER.yaml` + `CURRICULUM.md` 읽기 → `scripts/tracker.py due` 확인 또는 `scripts/sync_stats.py pick`(태그 비노출) 출제 → 균형 스파링(L1 관찰 질문 → L2 불변량/제약 단서 → L3 구조 방향, 기본 5줄 초과 코드 금지, 명시 해제 시 `scripts/tracker.py enqueue` 자동 등록, 증명 반례 스파링, 실전/측정 버추얼 중 전면 거부)
  - `.agents/skills/cp-stress/SKILL.md`: WA/TLE 시 버그 위치를 바로 말하지 않고 `.local/stress/`에 브루트포스+제너레이터 작성 후 `scripts/stress.py` 실행 → 최소 반례 1개(`input`, `expected`, `actual`)만 전달
  - `.agents/skills/cp-postmortem/SKILL.md`: AC·업솔빙·종료 대회 후 `templates/postmortem.md` / `templates/contest-postmortem.md`로 10~15줄 초경량 복기 작성, 공식 해설 대비 과잉 설계 3~5줄 피드백, 5종 실패코드 태깅 및 `scripts/tracker.py` 갱신, `scripts/validate_notes.py` 검증
  - `.agents/skills/cp-library/SKILL.md`: `KNOW` 2회 이상 누적 또는 새 기법 학습 시 핵심 원리·불변식·PyPy3 주의점 압축 정리 → `lib/py/`(또는 `lib/cpp/`) 구현 및 `yosupo/`(Library Checker) + 단위 테스트 검증
- [ ] `tests/test_skills_integrity.py` 작성: 구 스킬 부재 확인, 신규 스킬 4종 YAML frontmatter 유효성, 모든 상대 마크다운 링크 실존 여부, 참조하는 `scripts/*.py` 파일 실존 여부 검증
- [ ] `uv run --frozen python -m unittest tests/test_skills_integrity.py -v` 통과
- [ ] Typecheck passes

---

### US-008: 루트 `Makefile`, VS Code 듀얼 설정 및 GitHub Actions CI 최종 복구
**Tier:** simple  
**Description:** As a developer switching between VS Code and terminal/Antigravity, I want a unified root `Makefile`, updated `.vscode/` tasks/settings for Python-default + C++20 option, and an updated CI workflow so that every daily command and full verification gate works in one command.

**Acceptance Criteria:**
- [ ] 루트 `Makefile` 작성 (`.PHONY` 타깃):
  - `run` (`FILE=... [IN=...] [SAN=0|1]`): `.py`는 `uv run --frozen python`, `.cpp`는 `g++ -std=c++20 -O2 -Wall -Wextra`(+`SAN=1` 시 `-fsanitize=address,undefined`) 컴파일 후 실행
  - `stress` (`SOL=... BRUTE=... GEN=... [CASES=200]`): `scripts/stress.py` 실행
  - `route` (`[LANG=py|cpp]`): `scripts/companion_router.py --open --lang $(LANG)` 실행
  - `sync`: `scripts/sync_stats.py sync`
  - `pick` (`[PLATFORM=atcoder] [OFFSET=200] [COUNT=1]`): `scripts/sync_stats.py pick`
  - `due` / `stats`: `scripts/tracker.py due` / `stats`
  - `test`: `uv run --frozen python -m unittest discover -s tests -v`
  - `check`: 전체 결정론적 검증 (`py_compile` + `unittest` + `scripts/tracker.py validate` + `scripts/validate_notes.py` + `g++ -std=c++20 -O2 -Wall -Wextra -fsyntax-only templates/cpp20.cpp` + `uv lock --check`)
- [ ] `.vscode/tasks.json` 및 `.vscode/settings.json` 갱신: Python 기본값 유지하면서 C++ 라우터 태스크 추가 및 `cph.general.menuChoices`에 `python, cpp` 허용
- [ ] `.github/workflows/validate.yml` 갱신: `uv sync --frozen`, `uv run --frozen python -m unittest discover -s tests -v`, `uv run --frozen python scripts/tracker.py validate`, `uv run --frozen python scripts/validate_notes.py`, C++20 템플릿 문법 컴파일 체크(`g++ -std=c++20 -O2 -Wall -Wextra -fsyntax-only templates/cpp20.cpp`), `uv lock --check` 실행
- [ ] `tests/test_setup_workspace.py` 포함 전체 테스트 스위트와 `make check`가 종료코드 0으로 통과
- [ ] `git diff --check` 공백/줄끝 오류 0건
- [ ] Typecheck passes

---

## 4. Functional Requirements

- **FR-1 (자산 보존 및 아카이브):** 기존 `atcoder/`, `baekjoon/`, `cses/`, `contests/`, `knowledge/`의 풀이·노트를 유실 없이 보존하며, `leetcode/`는 `archive/leetcode/`로 이동한다. 구 메타문서(`docs/`, `.specify/`, `.superpowers/`)와 구 계약 테스트는 삭제한다.
- **FR-2 (Python 주력 + C++20 듀얼):** 모든 CLI(`companion_router.py`, `stress.py`, `validate_notes.py`, `Makefile`)는 기본값으로 Python을 사용하되, C++20(`.cpp`, `g++ -std=c++20 -O2 -Wall -Wextra`)을 동일 인터페이스로 지원한다.
- **FR-3 (균형 스파링 AI 가드레일):** `AGENTS.md`와 `cp-coach`/`cp-stress` 스킬은 기본 모드에서 5줄 초과 풀이 코드 제공 금지, L1→L3 단계 힌트, WA/TLE 시 최소 반례 우선 원칙을 명시한다. 사용자가 명시적으로 해설 요약·직접 디버깅을 요청하면 허용하되 해당 문제를 Re-solve 큐에 자동 등록한다. 실전 및 측정용 버추얼 진행 중에는 일체의 풀이/힌트/디버깅을 거부한다.
- **FR-4 (Re-solve 간격 반복 & 5종 실패코드):** `TRACKER.yaml`과 `scripts/tracker.py`는 `d3` → `d14` → `graduated` 상태 머신과 5종 실패코드(`OBS`, `MOD`, `KNOW`, `IMPL`, `SPEED`) 집계를 제공한다.
- **FR-5 (공개 API 동기화 및 스포일러 없는 문제 선정):** `scripts/sync_stats.py`는 `10o0o` 핸들의 AtCoder·Codeforces 공개 JSON API만 사용해 레이팅과 기해결 캐시를 갱신하며, `pick` 명령은 기본값에서 알고리즘 태그를 숨긴 채 `+200` 난이도 대역 미해결 문제를 선정한다. Cloudflare 보호 사이트(`solved.ac`)는 호출하지 않는다.
- **FR-6 (무스포일러 스트레스 테스터):** `scripts/stress.py`는 `.py`/`.cpp` 조합의 정답 코드와 브루트포스, 랜덤 제너레이터를 실행해 불일치·RTE·TLE 발생 시 최소 반례(`input.txt`, `expected.txt`, `actual.txt`, `meta.json`)를 `.local/stress/`에 저장한다.
- **FR-7 (초경량 노트 검증 & CI):** `scripts/validate_notes.py`는 YAML frontmatter, H1==`title`, raw HTML 금지, 깨진 로컬 링크 금지, `.py`/`.cpp` `solution` 링크를 검증하되, `archive/`는 제외하고 신규 초경량 10줄 복기를 허용한다.

---

## 5. Non-Goals (Out of Scope)

- **웹 대시보드/정적 사이트 구축:** Astro 등 웹 UI는 재도입하지 않는다(CLI + Markdown + YAML로 완결).
- **자동 제출 봇 / 브라우저 로그인 스크래핑:** AtCoder/Codeforces/BOJ 자동 제출, 세션 쿠키 저장, `solved.ac` Cloudflare 우회 스크래핑은 일절 구현하지 않는다.
- **실전 대회 중 AI 보조 기능:** 대회 중 번역 자동화나 IDE 자동완성 연동은 포함하지 않는다.
- **로컬 PyPy3 바이너리 또는 ACL 자동 다운로드 설치:** 시스템 패키지 설치는 제외하고, 저장소 내 코드가 CPython 3.12 및 PyPy3 모두에서 동작하며 향후 로컬 ACL 배치(`third_party/ac-library`)를 쉽게 연결할 수 있도록 구조만 준비한다.
- **과거 모든 풀이에 대한 소급 복기 작성:** 기존 `.py` 파일에 없는 `.md` 노트를 일괄 자동 생성하지 않는다.

---

## 6. Design Considerations

- **인지 부하 최소화:** `AGENTS.md`는 60줄 이내, 일일 상태 파일 `TRACKER.yaml`은 기계·사람 모두 한눈에 읽히는 구조화 YAML로 유지하고, 문제/대회 복기 템플릿은 10~15줄을 넘지 않게 설계한다.
- **기존 VS Code 사용자 경험 호환:** `scripts/companion_router.py`의 포트(`127.0.0.1:27121`), 기존 URL 정규화 규칙, 기존 `templates/python.py` 플레이스홀더를 유지하여 Competitive Companion 브라우저 확장이 별도 재설정 없이 바로 이어서 동작하게 한다.
- **오프라인·CI 결정론성:** 모든 단위 테스트(`tests/test_*.py`)는 외부 네트워크에 의존하지 않아야 하며(HTTP는 mock/fixture 주입), 로컬 임시 디렉터리에서만 파일을 생성·검증한다.

---

## 7. Technical Considerations

- **Python 환경 (`uv`):** `pyproject.toml`의 Python 3.12 핀과 단일 루트 `.venv`를 유지한다(`uv run --frozen ...`). 새 외부 패키지를 추가하지 않고 Python 표준 라이브러리 + 기존 `dev` 의존성(`pyyaml`, `markdown-it-py`)만으로 모든 스크립트를 구현해 `uv.lock` 안정성을 유지한다.
- **로컬 C++ 컴파일러:** 로컬 Ubuntu 환경의 `g++ 15.2.0`(`/usr/bin/g++`) 및 GitHub Actions `ubuntu-latest` 기본 `g++`를 사용해 `-std=c++20 -O2 -Wall -Wextra`로 컴파일한다.
- **설정·비밀 분리:** 비비밀 설정은 `TRACKER.yaml`에 저장하며 API 키나 쿠키 등 비밀 정보는 저장소에 일절 기록하지 않는다. 로컬 루프백 통신(예: `companion_router.py` 테스트) 시 프록시 환경변수 간섭을 피한다.
- **Verification Commands (`Fast Check` / `Full Check` / `Typecheck passes`):**
  - **Typecheck passes (본 저장소 기준):** 변경된 Python 파일 구문·정적 검사(`uv run --frozen python -m py_compile <touched .py>` + 설치된 경우 `ruff check <touched .py>`) 및 변경된 C++ 파일 문법 검사(`g++ -std=c++20 -O2 -Wall -Wextra -fsyntax-only <touched .cpp/.hpp>`).
  - **Fast Check:** 변경된 모듈의 `uv run --frozen python -m unittest tests/test_<module>.py -v` + `py_compile`.
  - **Full Check:** `make check` (`py_compile` + `uv run --frozen python -m unittest discover -s tests -v` + `uv run --frozen python scripts/tracker.py validate` + `uv run --frozen python scripts/validate_notes.py` + `g++ -std=c++20 -O2 -Wall -Wextra -fsyntax-only templates/cpp20.cpp` + `uv lock --check`).

---

## 8. Success Metrics

- **CI/검증 100% 통과:** `make check` 실행 시 단위 테스트, `TRACKER.yaml` 검증, 노트 링크 검증, C++20 템플릿 컴파일 체크가 모두 오류 0건으로 통과한다.
- **문서 오버헤드 90% 이상 감축:** 루트 운영 문서(`AGENTS.md`) ≤ 60줄, 신규 복기 템플릿 ≤ 15줄, 메타 감사 폴더(`docs/`, `.specify/`, `.superpowers/`) 0개.
- **일일 훈련 착수 마찰 0:** `make due` → `make pick PLATFORM=atcoder` → `make route` → `make stress` 흐름이 각 1개 명령어로 동작한다.
- **스포일러 0건 보장:** `scripts/sync_stats.py pick` 기본 출력에 태그가 포함되지 않음이 자동 테스트로 검증된다.

---

## 9. Open Questions

- 없음 (`/grill-me` 인터뷰를 통해 언어 전략, 자산 정리 범위, 주간 예산, AI 코칭 강도, API 동기화/픽업, 로컬 워크플로우, CI 게이트 7개 항목 모두 확정 완료).
