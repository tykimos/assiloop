# AssiLoop CLI - Product Requirements Document

## 1. 개요

### 1.1 제품 소개
AssiLoop CLI는 **Claude Agent SDK**를 기반으로 한 AI 코딩 어시스턴트입니다. Claude Code와 동일한 도구 및 에이전트 루프를 사용하여 파일 읽기/쓰기, 명령 실행, 웹 검색 등 다양한 개발 작업을 자율적으로 수행합니다.

### 1.2 핵심 가치
- **순정 Claude Agent SDK 사용**: GLM 등 다른 모델 없이 Claude만 사용
- **Ralph Loop**: 자율 실행 루프로 복잡한 작업 자동화
- **세션 지속성**: 대화 컨텍스트 유지 및 이어하기 지원
- **CLI 우선**: 터미널 환경에 최적화된 사용자 경험

### 1.3 참조 문서
- [Claude Agent SDK Overview](https://platform.claude.com/docs/en/agent-sdk/overview)
- [Python SDK Reference](https://platform.claude.com/docs/en/agent-sdk/python)
- [Quickstart Guide](https://platform.claude.com/docs/en/agent-sdk/quickstart)

---

## 2. 기술 스택

### 2.1 핵심 의존성
```toml
[project]
requires-python = ">=3.10"

[project.dependencies]
claude-agent-sdk = ">=0.1.0"   # Claude Agent SDK
click = ">=8.1.0"              # CLI 프레임워크
rich = ">=13.7.0"              # 터미널 UI
pydantic = ">=2.5.0"           # 데이터 검증
aiofiles = ">=23.2.1"          # 비동기 파일 I/O
pyyaml = ">=6.0.1"             # 설정 파일
python-dotenv = ">=1.0.0"      # 환경 변수
```

### 2.2 사전 요구사항
- Python 3.10+
- Node.js 18+ (Claude Code CLI 런타임)
- Claude Code 설치 (`brew install --cask claude-code`)

---

## 3. 아키텍처

### 3.1 프로젝트 구조 (간소화)
```
assiloop/
├── loop/
│   ├── __init__.py
│   ├── agent/                    # Claude Agent SDK 래퍼 (얇은 레이어)
│   │   ├── __init__.py
│   │   ├── client.py             # ClaudeSDKClient 래퍼 (~50 LOC)
│   │   └── hooks.py              # 커스텀 훅 (~50 LOC)
│   ├── core/
│   │   ├── __init__.py
│   │   ├── config.py             # 설정 → ClaudeAgentOptions 매핑
│   │   ├── session.py            # SDK session_id 저장
│   │   ├── ralph_loop.py         # 자율 실행 루프
│   │   └── errors.py             # SDK 에러 래핑
│   └── cli/
│       ├── __init__.py
│       ├── main.py               # CLI 엔트리포인트
│       ├── commands.py           # 슬래시 명령어
│       └── ui.py                 # Rich UI 컴포넌트
├── config/
│   └── default.yaml
├── pyproject.toml
├── .env.example
└── README.md

# 삭제된 디렉토리/파일:
# ├── loop/tools/          ❌ SDK 내장 도구 사용
# ├── loop/skills/         ❌ 선택사항 (추후 추가 가능)
# ├── loop/web/            ❌ CLI 전용
# └── frontend/            ❌ CLI 전용
```

### 3.2 시스템 다이어그램 (간소화)
```
┌──────────────────────────────────────────────────────────────┐
│                        CLI Layer                              │
│  ┌──────────┐   ┌──────────────┐   ┌─────────────────────┐   │
│  │ main.py  │   │ commands.py  │   │       ui.py         │   │
│  │ (Click)  │   │   (Slash)    │   │      (Rich)         │   │
│  └────┬─────┘   └──────┬───────┘   └──────────┬──────────┘   │
└───────┼────────────────┼──────────────────────┼──────────────┘
        │                │                      │
        ▼                ▼                      ▼
┌──────────────────────────────────────────────────────────────┐
│                 Core Layer (간소화)                           │
│  ┌──────────────┐  ┌─────────────┐  ┌─────────────────────┐  │
│  │ ralph_loop   │  │   session   │  │      config         │  │
│  │  (Circuit)   │  │ (session_id)│  │ (→ SDK Options)     │  │
│  └──────┬───────┘  └──────┬──────┘  └──────────┬──────────┘  │
└─────────┼─────────────────┼─────────────────────┼────────────┘
          │                 │                     │
          ▼                 ▼                     ▼
┌──────────────────────────────────────────────────────────────┐
│              Agent Layer (얇은 래퍼 ~100 LOC)                 │
│  ┌──────────────────────┐  ┌─────────────────────────────┐   │
│  │ client.py            │  │ hooks.py                    │   │
│  │ (ClaudeSDKClient     │  │ (위험 명령 차단, 로깅)        │   │
│  │  래핑)               │  │                              │   │
│  └──────────┬───────────┘  └──────────────┬──────────────┘   │
└─────────────┼──────────────────────────────┼─────────────────┘
              │                              │
              ▼                              ▼
┌──────────────────────────────────────────────────────────────┐
│              Claude Agent SDK (모든 것이 여기서 처리)          │
│  ┌─────────────────────────────────────────────────────────┐ │
│  │                   ClaudeSDKClient                        │ │
│  │  • query() / receive_response()                         │ │
│  │  • 에이전트 루프 (자동)                                   │ │
│  │  • 도구 실행 (자동)                                       │ │
│  │  • 스트리밍 (자동)                                        │ │
│  │  • 세션 관리 (resume)                                    │ │
│  └─────────────────────────────────────────────────────────┘ │
│                                                               │
│  Built-in Tools (직접 구현 불필요):                            │
│  Read, Write, Edit, Bash, Glob, Grep, WebFetch, WebSearch    │
└──────────────────────────────────────────────────────────────┘

❌ 삭제된 레이어:
- Model Provider Layer (GLM4ModelProvider, ClaudeModelProvider)
- Tools Layer (ReadTool, BashTool, EditTool, ...)
- 자체 Agent Loop (_agent_loop, tool call 처리)
```

---

## 4. Claude Agent SDK 사용

### 4.1 SDK 선택: `query()` vs `ClaudeSDKClient`

| 기능 | `query()` | `ClaudeSDKClient` |
|------|-----------|-------------------|
| 세션 | 매번 새로 생성 | 재사용 가능 |
| 대화 연속성 | ❌ | ✅ |
| Interrupt | ❌ | ✅ |
| Hooks | ❌ | ✅ |
| 커스텀 도구 | ❌ | ✅ |
| 용도 | 단일 작업 | 대화형 세션 |

**AssiLoop은 `ClaudeSDKClient`를 사용합니다.**
- 세션 내 대화 연속성 필요
- Ralph Loop에서 interrupt 지원 필요
- 커스텀 hooks 필요

### 4.2 기본 사용 패턴

```python
from claude_agent_sdk import (
    ClaudeSDKClient,
    ClaudeAgentOptions,
    AssistantMessage,
    ResultMessage,
    TextBlock,
    ToolUseBlock
)

async def run_session():
    options = ClaudeAgentOptions(
        allowed_tools=["Read", "Write", "Edit", "Bash", "Glob", "Grep"],
        permission_mode="acceptEdits",
        system_prompt="You are AssiLoop, an AI coding assistant.",
        cwd="/path/to/project"
    )

    async with ClaudeSDKClient(options=options) as client:
        # 첫 번째 쿼리
        await client.query("프로젝트 구조를 분석해줘")

        async for message in client.receive_response():
            if isinstance(message, AssistantMessage):
                for block in message.content:
                    if isinstance(block, TextBlock):
                        print(block.text)
                    elif isinstance(block, ToolUseBlock):
                        print(f"Tool: {block.name}")
            elif isinstance(message, ResultMessage):
                print(f"Done: {message.subtype}")

        # 후속 쿼리 (컨텍스트 유지)
        await client.query("README.md를 작성해줘")
        async for message in client.receive_response():
            # ...
```

### 4.3 도구 (Tools)

SDK에서 제공하는 기본 도구 사용:

| 도구 | 설명 |
|------|------|
| `Read` | 파일 읽기 (이미지, PDF, 노트북 포함) |
| `Write` | 파일 쓰기/생성 |
| `Edit` | 문자열 치환으로 파일 편집 |
| `Bash` | 셸 명령 실행 |
| `Glob` | 패턴으로 파일 검색 |
| `Grep` | 정규식으로 내용 검색 |
| `WebFetch` | 웹 페이지 읽기 |
| `WebSearch` | 웹 검색 |

### 4.4 권한 모드 (Permission Mode)

| 모드 | 동작 | 용도 |
|------|------|------|
| `default` | `can_use_tool` 콜백 필요 | 커스텀 승인 플로우 |
| `acceptEdits` | 파일 편집 자동 승인 | 개발 워크플로우 |
| `bypassPermissions` | 모든 권한 우회 | CI/CD, 자동화 |

### 4.5 Hooks

```python
from claude_agent_sdk import HookMatcher, HookContext

async def log_tool_use(
    input_data: dict,
    tool_use_id: str | None,
    context: HookContext
) -> dict:
    """모든 도구 사용 로깅"""
    print(f"Tool: {input_data.get('tool_name')}")
    return {}

async def block_dangerous_commands(
    input_data: dict,
    tool_use_id: str | None,
    context: HookContext
) -> dict:
    """위험한 Bash 명령 차단"""
    if input_data['tool_name'] == 'Bash':
        command = input_data['tool_input'].get('command', '')
        dangerous = ['rm -rf /', 'dd if=', 'mkfs', '> /dev/sda']
        if any(d in command for d in dangerous):
            return {
                'hookSpecificOutput': {
                    'hookEventName': 'PreToolUse',
                    'permissionDecision': 'deny',
                    'permissionDecisionReason': 'Dangerous command blocked'
                }
            }
    return {}

options = ClaudeAgentOptions(
    hooks={
        'PreToolUse': [
            HookMatcher(matcher='Bash', hooks=[block_dangerous_commands]),
            HookMatcher(hooks=[log_tool_use])
        ],
        'PostToolUse': [
            HookMatcher(hooks=[log_tool_use])
        ]
    }
)
```

---

## 5. 기능 요구사항

### 5.1 CLI 명령어

#### 5.1.1 메인 명령어
```bash
# 대화형 REPL 시작
loop run [--session ID] [--verbose]

# 단일 질문
loop ask "질문 내용" [--verbose]

# Ralph Loop 실행
loop ralph "작업 설명" [--max-loops 100]
```

#### 5.1.2 슬래시 명령어 (REPL 내)
| 명령어 | 설명 |
|--------|------|
| `/help` | 도움말 표시 |
| `/exit`, `/quit`, `/q` | 세션 저장 후 종료 |
| `/clear` | 대화 기록 초기화 |
| `/save` | 현재 세션 저장 |
| `/tools` | 사용 가능한 도구 목록 |
| `/session` | 현재 세션 정보 |
| `/history` | 대화 기록 표시 |
| `/interrupt` | 현재 작업 중단 |
| `/ralph start` | Ralph Loop 시작 |
| `/ralph stop` | Ralph Loop 중지 |
| `/ralph status` | Ralph Loop 상태 |

### 5.2 세션 관리

#### 5.2.1 세션 저장소
- 위치: `.assiworks/sessions/`
- 형식: JSON
- 자동 저장: 종료 시

#### 5.2.2 세션 구조
```json
{
  "id": "uuid",
  "created_at": "2026-01-17T10:00:00",
  "updated_at": "2026-01-17T10:30:00",
  "sdk_session_id": "claude-sdk-session-id",
  "metadata": {
    "working_directory": "/path/to/project",
    "model": "claude-sonnet-4-20250514"
  }
}
```

#### 5.2.3 세션 재개
```python
options = ClaudeAgentOptions(
    resume="previous-session-id",  # 이전 세션 ID
    continue_conversation=True
)
```

### 5.3 Ralph Loop (자율 실행)

#### 5.3.1 실행 단계
```
PLANNING → READY → RUNNING → COMPLETED
                      ↓
                   PAUSED/HALTED
```

#### 5.3.2 Circuit Breaker 패턴
```python
@dataclass
class CircuitBreaker:
    state: CircuitBreakerState = CircuitBreakerState.CLOSED
    no_progress_count: int = 0
    same_error_count: int = 0

    NO_PROGRESS_THRESHOLD: int = 3   # 진행 없음 임계값
    SAME_ERROR_THRESHOLD: int = 5    # 동일 에러 임계값
```

#### 5.3.3 종료 조건
- 작업 완료 신호 감지
- 최대 루프 횟수 도달 (기본: 100)
- Circuit Breaker 트리거
- 사용자 중단 요청

#### 5.3.4 Ralph Loop 구현
```python
class RalphLoop:
    async def start(self, client: ClaudeSDKClient, prompt: str):
        while not self.should_stop():
            # 루프 실행
            await client.query(f"Continue with: {prompt}")

            async for message in client.receive_response():
                # 진행 상황 추적
                if isinstance(message, AssistantMessage):
                    self.track_progress(message)

            # Circuit Breaker 체크
            if self.circuit_breaker.should_halt():
                break

            # Interrupt 체크
            if self._stop_requested:
                await client.interrupt()
                break
```

---

## 6. 설정 관리

### 6.1 인증 및 환경 변수
Claude Code 구독 인증 사용 (API 키 불필요):
```bash
# 최초 1회 실행
claude setup-token
```

환경 변수 (`.env`):
```bash
CLAUDE_MODEL=claude-sonnet-4-20250514
LOG_LEVEL=INFO
```

### 6.2 설정 파일 (`config/default.yaml`)
```yaml
agent:
  model: "claude-sonnet-4-20250514"
  permission_mode: "acceptEdits"

tools:
  allowed:
    - Read
    - Write
    - Edit
    - Bash
    - Glob
    - Grep
  bash_blocked_commands:
    - "rm -rf /"
    - "dd if="
    - "mkfs"

session:
  persistence_enabled: true
  persistence_dir: ".assiloop/sessions"
  auto_save: true

ralph:
  max_iterations: 100
  no_progress_threshold: 3
  same_error_threshold: 5
```

### 6.3 설정 클래스 (간소화 - SDK 옵션으로 매핑)
```python
from dataclasses import dataclass, field
from typing import List, Optional
from pathlib import Path
from claude_agent_sdk import ClaudeAgentOptions, HookMatcher

@dataclass
class Config:
    """설정 → ClaudeAgentOptions 직접 매핑"""

    # SDK 옵션
    model: str = "claude-sonnet-4-20250514"
    permission_mode: str = "acceptEdits"
    allowed_tools: List[str] = field(default_factory=lambda: [
        "Read", "Write", "Edit", "Bash", "Glob", "Grep"
    ])
    cwd: Optional[str] = None

    # 세션
    session_dir: str = ".assiloop/sessions"

    # Ralph Loop
    ralph_max_iterations: int = 100
    ralph_no_progress_threshold: int = 3
    ralph_same_error_threshold: int = 5

    # 차단 명령어 (hooks에서 사용)
    bash_blocked_commands: List[str] = field(default_factory=lambda: [
        "rm -rf /", "dd if=", "mkfs", "> /dev/sda"
    ])

    def to_sdk_options(self) -> ClaudeAgentOptions:
        """Config → ClaudeAgentOptions 변환"""
        from loop.agent.hooks import create_safety_hooks

        return ClaudeAgentOptions(
            model=self.model,
            permission_mode=self.permission_mode,
            allowed_tools=self.allowed_tools,
            cwd=self.cwd or str(Path.cwd()),
            hooks=create_safety_hooks(self.bash_blocked_commands)
        )
```

---

## 7. UI/UX 요구사항

### 7.1 터미널 UI (Rich)

#### 7.1.1 시작 배너
```
╭─────────────────────────────────────╮
│      ▄▀█ █▀ █▀ █ █   █▀█ █▀█ █▀█   │
│      █▀█ ▄█ ▄█ █ █▄▄ █▄█ █▄█ █▀    │
│          ASSILOOP v0.3.0            │
│     Powered by Claude Agent SDK     │
╰─────────────────────────────────────╯
Model: claude-sonnet-4  Session: abc123...
Working dir: /path/to/project
Type /help for commands
```

#### 7.1.2 프롬프트
```
> 사용자 입력
```

#### 7.1.3 도구 실행 표시
```
╭─── Read ───────────────────────────────
│ Reading: /path/to/file.py
│ Output: 150 lines, 4.2KB
╰─── ✓ Done (0.15s) ─────────────────────
```

#### 7.1.4 에러 표시
```
╭─── Error ──────────────────────────────
│ Type: APIConnectionError
│ Message: Failed to connect to API
╰────────────────────────────────────────
```

### 7.2 스트리밍 출력
- 응답 실시간 출력
- 도구 실행 상태 표시
- 진행률 표시 (Ralph Loop)

---

## 8. 기존 코드 대비 변경사항

### 8.1 삭제 항목 (직접 구현 → SDK 대체)

#### 8.1.1 Model Provider (전체 삭제)
| 파일 | 내용 | SDK 대체 |
|------|------|----------|
| `core/model_provider.py` | `BaseModelProvider`, `GLM4ModelProvider`, `ClaudeModelProvider` | `ClaudeSDKClient` |
| `core/client.py` | HTTP 클라이언트, API 호출 | SDK 내부 처리 |
| `agent/glm_adapter.py` | GLM-4 어댑터 | 삭제 (Claude만 사용) |
| `agent/unified.py` | 통합 프로바이더 | 삭제 (단일 provider) |
| `agent/message.py` | 메시지 타입 정의 | SDK 타입 사용 |

#### 8.1.2 도구 구현 (전체 삭제)
| 파일 | 내용 | SDK 대체 |
|------|------|----------|
| `tools/base.py` | `BaseTool`, `ToolResult`, `ToolPermission` | SDK 내장 |
| `tools/read.py` | `ReadTool` (aiofiles) | SDK `Read` 도구 |
| `tools/write.py` | `WriteTool` | SDK `Write` 도구 |
| `tools/edit.py` | `EditTool` | SDK `Edit` 도구 |
| `tools/bash.py` | `BashTool` (asyncio.subprocess) | SDK `Bash` 도구 |
| `tools/glob.py` | `GlobTool` | SDK `Glob` 도구 |
| `tools/grep.py` | `GrepTool` | SDK `Grep` 도구 |
| `tools/registry.py` | 도구 레지스트리 | SDK `allowed_tools` |
| `tools/sdk_adapter.py` | SDK 어댑터 | 삭제 |
| `tools/web.py` | 웹 도구 | SDK `WebFetch`, `WebSearch` |

#### 8.1.3 Agent 구현 (전체 삭제)
| 파일 | 내용 | SDK 대체 |
|------|------|----------|
| `agent/sdk_agent.py` | `Agent`, `AgentConfig`, `AgentEvent`, `AgentState` | `ClaudeSDKClient`, `ClaudeAgentOptions` |
| 자체 `_agent_loop()` | 에이전트 루프, 도구 호출/결과 처리 | SDK 내부 처리 |
| 스트리밍 파싱 | SSE 응답 파싱 | SDK `receive_response()` |

#### 8.1.4 기타 삭제
| 파일 | 사유 |
|------|------|
| `web/app.py` | Web UI 제외 (CLI 전용) |
| `frontend/` | Web UI 제외 |

### 8.2 유지 항목 (리팩토링)
| 항목 | 파일 | 변경 사항 |
|------|------|-----------|
| CLI 구조 | `cli/main.py` | `ClaudeSDKClient` 호출로 변경 |
| Ralph Loop | `core/ralph_loop.py` | `ClaudeSDKClient` 연동 |
| 설정 시스템 | `core/config.py` | `ClaudeAgentOptions` 매핑으로 간소화 |
| 에러 체계 | `core/errors.py` | SDK 에러 래핑만 유지 |
| 세션 관리 | `core/session.py` | SDK `session_id` 저장으로 간소화 |

### 8.3 신규 작성
| 항목 | 파일 | 설명 |
|------|------|------|
| SDK 클라이언트 래퍼 | `agent/client.py` | `ClaudeSDKClient` 래핑 (얇은 래퍼) |
| Hook 정의 | `agent/hooks.py` | 위험 명령 차단, 로깅 훅 |

### 8.4 코드량 비교 (예상)
| 구분 | 기존 | SDK 사용 후 |
|------|------|------------|
| 도구 구현 | ~800 LOC | 0 LOC (SDK 내장) |
| Model Provider | ~700 LOC | 0 LOC (SDK 내장) |
| Agent 구현 | ~600 LOC | ~100 LOC (얇은 래퍼) |
| **총 삭제** | **~2,100 LOC** | - |

---

## 9. 구현 로드맵

### Phase 1: 기본 구조 (MVP)
- [ ] 프로젝트 스캐폴딩 (`pyproject.toml`, 디렉토리 구조)
- [ ] Claude Agent SDK 기본 연동 (`ClaudeSDKClient`)
- [ ] CLI 기본 명령어 (`loop run`, `loop ask`)
- [ ] 기본 UI 컴포넌트 (Rich)

### Phase 2: 핵심 기능
- [ ] 세션 관리 시스템
- [ ] 슬래시 명령어 구현
- [ ] 설정 관리 (YAML, 환경 변수)
- [ ] Hook 시스템 (도구 로깅, 위험 명령 차단)

### Phase 3: Ralph Loop
- [ ] 자율 실행 루프 구현
- [ ] Circuit Breaker 패턴
- [ ] Interrupt 지원
- [ ] 진행 상태 저장/복원

### Phase 4: 안정화
- [ ] 에러 핸들링 강화
- [ ] 테스트 작성
- [ ] 문서화
- [ ] 패키지 배포

---

## 10. 에러 처리

### 10.1 SDK 에러 래핑
```python
from claude_agent_sdk import (
    ClaudeSDKError,
    CLINotFoundError,
    CLIConnectionError,
    ProcessError
)

class AssiLoopError(Exception):
    """Base error for AssiLoop"""
    pass

class AgentError(AssiWorksError):
    """Agent execution error"""

    @classmethod
    def from_sdk_error(cls, e: ClaudeSDKError):
        if isinstance(e, CLINotFoundError):
            return cls("Claude Code CLI not found. Install: brew install --cask claude-code")
        elif isinstance(e, CLIConnectionError):
            return cls(f"Failed to connect: {e}")
        elif isinstance(e, ProcessError):
            return cls(f"Process error (exit={e.exit_code}): {e.stderr}")
        return cls(str(e))
```

### 10.2 에러 처리 패턴
```python
try:
    async with ClaudeSDKClient(options=options) as client:
        await client.query(prompt)
        async for message in client.receive_response():
            # ...
except CLINotFoundError:
    console.print("[red]Claude Code CLI not installed[/red]")
    console.print("Install: brew install --cask claude-code")
except ProcessError as e:
    console.print(f"[red]Process failed: {e.stderr}[/red]")
except ClaudeSDKError as e:
    console.print(f"[red]SDK Error: {e}[/red]")
```

---

## 부록

### A. 용어 정의
| 용어 | 정의 |
|------|------|
| Ralph Loop | 자율 실행 루프 (Circuit Breaker 포함) |
| Circuit Breaker | 무한 루프/정체 방지 패턴 |
| REPL | Read-Eval-Print Loop |
| Hook | 도구 실행 전후 커스텀 로직 |

### B. Claude Agent SDK 버전
- SDK 버전: `claude-agent-sdk >= 0.1.0`
- Claude Code CLI: 번들 포함 (자동 설치)

### C. 주요 클래스 API

#### ClaudeAgentOptions
```python
@dataclass
class ClaudeAgentOptions:
    allowed_tools: list[str]           # 허용할 도구 목록
    system_prompt: str | None          # 시스템 프롬프트
    permission_mode: str | None        # 권한 모드
    cwd: str | Path | None             # 작업 디렉토리
    mcp_servers: dict | None           # MCP 서버 설정
    hooks: dict | None                 # 훅 설정
    resume: str | None                 # 재개할 세션 ID
    max_turns: int | None              # 최대 턴 수
    model: str | None                  # 모델 지정
```

#### Message Types
```python
AssistantMessage  # Claude 응답
UserMessage       # 사용자 입력
SystemMessage     # 시스템 메시지
ResultMessage     # 최종 결과 (비용, 사용량 포함)

TextBlock         # 텍스트 콘텐츠
ToolUseBlock      # 도구 호출
ToolResultBlock   # 도구 결과
```
