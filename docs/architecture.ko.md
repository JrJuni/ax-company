# ax-company 아키텍처

## 조직과 책임

사장은 인간이며 Slack DM으로 정기 보고와 승인 요청을 받는다. 비서실장은 격리된 OpenClaw 게이트웨이에서 실행되며 AX 교육팀과 감사팀의 공유 로그를 8시간마다 집계한다. AX 교육팀은 자료 조사와 검증, 교안 품질 검수, 수강생 질의응답, 교안 게시 미리보기 준비를 담당한다. 사장은 Orca의 Notion MCP 연결을 사용해 사람이 검토하는 방식으로 Notion 쓰기를 수행한다. 감사팀은 로그 완전성, 취약점과 권한, 조용한 실패를 독립적으로 점검한다.

신입은 선택적인 격리 관찰자다. 저장소 코드와 내부 `logs/`에 접근하지 않는다. 승인된 교안 자료를 바탕으로 질문을 만들고 AX 교육팀 Q&A에 전달한다.

## 런타임 작업과 감사 흐름

```text
지정 회사 에이전트 작업 -> 입력·출력 digest + 결과 -> SQLite + JSONL
          |                                      |
          +-------------> 비서실장 집계 <---------+--> 감사팀
                                |
                     8시간 Slack DM / 승인 요청
                                |
                             사장(인간)
```

게이트웨이끼리 에이전트 직접 통신 기능을 사용하지 않는다. 지정 회사 에이전트 런타임에서 처리한 논리적 작업마다 안전한 입력·출력 digest와 결과를 담은 최종 기록 1건을 작성하며 감사팀은 기록과 실제 결과를 대조한다. 로그북은 프롬프트나 응답 원문, 숨겨진 사고 과정, 각 채팅 문장, 각 도구 호출, 각 셸 명령을 수집하지 않는다. 지정 회사 에이전트 런타임에 속한 예약 작업은 wrapper를 통해 실행되어 시작과 종료도 기록하므로 에이전트의 자발적 보고 누락을 탐지할 수 있다.

지정 회사 에이전트 런타임은 회사에서 정의한 에이전트 identity를 위해 프로비저닝한 운영 service, gateway, worker 또는 예약 작업 환경이다. 이 경계는 구현 프레임워크와 무관하다. 공유 로그북 접근 권한이 있는 identity는 회사 런타임 로그북을 사용하고 Rookie는 격리된 logging surface를 사용한다. 저장소 개발은 별도의 증거 영역이다. Codex, Orca, GitHub 코딩 에이전트, CI, 로컬 개발 도구는 런타임 로깅이 아니라 Git, Pull Request 이력, 검증 결과를 사용한다. 로그북 테스트는 임시 데이터베이스를 사용하며 회사 런타임 데이터베이스에 기록하지 않는다.

## 증거 영역과 활성화 상태

세 가지 증거 영역은 서로 다른 책임을 가진다. 한 영역의 기록을 다른 영역이 담당하는 사실의 증거로 사용하지 않는다.

| 영역 | 저장소 상태 | 현재 런타임 상태 | 답하는 핵심 질문 |
|---|---|---|---|
| 런타임 로그북 | 구현 및 로컬 테스트 완료 | 런타임 규칙에서 요구하지만 gateway가 호출할 interface와 실제 기록은 운영 검증하지 않음 | 어떤 논리 작업이 어떤 안전한 입력·출력 digest 및 결과로 끝났는가? |
| Coordination Registry | 구현 및 로컬 테스트 완료 | 어떤 gateway도 열거나 설정하거나 호출하지 않음 | 어떤 case 또는 task가 진행, 배정, 대기, 재시도, timeout, 전달 또는 종료 상태인가? |
| Thin gateway telemetry | Plugin 구현 및 로컬 테스트 완료 | Template이 load하지 않고 배포가 복사하지 않으며 실제 OpenClaw에서 inspect하지 않음 | Gateway가 입력을 관찰하고 run을 끝내거나 outbound 전송 시도를 보고했는가? |

Registry는 진행 상태를 저장하고 로그북은 논리 작업의 최종 기록을 저장한다. Thin telemetry는 fail-open 방식의 lifecycle 증거이므로 논리 작업 성공, 사장 확인 또는 최종 case 종료를 입증할 수 없다. 민감한 correlation 값은 digest와 불투명 식별자만 저장한다. 미래의 검증된 전송 경로가 coordination metadata를 전달하기 전까지 telemetry의 `case_id`와 `task_id`는 비어 있다.

현재 저장소 배포 helper는 agent workspace와 OpenClaw 설정을 복사한다. 호출 가능한 로그북 adapter, Registry database, telemetry plugin, telemetry secret, retention job, query API 또는 dashboard는 프로비저닝하지 않는다. 따라서 코드 존재와 로컬 테스트를 실제 운영 observability로 보고해서는 안 된다.

## 에스컬레이션 경로

팀은 동일 작업을 안전한 범위에서 최대 두 번 재시도할 수 있다. 계속 실패하면 task_id, 시도 내용, 오류, 필요한 도움을 비서실장에게 보고한다. 비서실장은 기존 지식과 로그로 해결을 시도한다. 예산, 정책, 대외 약속, 권한 확대 또는 그 밖의 인간 판단이 필요한 미해결 사안만 선택지와 권고안을 포함해 사장에게 전달한다.

## 런타임과 배포 경계

OpenClaw는 별도로 설치하며 이 저장소에 포함하지 않는다. 비서실장, AX 교육팀, 감사팀은 각각 격리된 상태 디렉터리, workspace, 게이트웨이 포트, Slack 앱, OpenAI OAuth 로그인을 사용한다. 선택적인 신입은 네 번째 격리 인스턴스를 사용한다. `infra/deploy.sh`는 저장소가 관리하는 workspace 파일과 설정 템플릿을 `~/openclaw-workspaces/<name>/` 및 `~/openclaw-homes/<name>/`으로 복사한다. OpenClaw 설치나 OAuth는 수행하지 않는다.

OpenClaw는 선택된 런타임 구현이며 로그북 범위 정의의 일부가 아니다. 이후 Hermes, LangChain 또는 직접 구현한 런타임도 같은 지정 런타임 계약을 따른다. 설정된 topology는 한 서버에 격리 gateway를 두고 승인된 identity가 shared logbook을 사용하도록 의도하지만, 저장소 검증으로 실제 gateway의 logbook 기록을 입증하지는 않았다. OpenAI OAuth 자격 증명은 각 상태 디렉터리 안에만 두고 저장소에서 배포하지 않는다.

## 교안과 Notion

Git은 `curriculum/**/*.md`의 원본이다. 기본 게시 경로는 사람이 검토하는 방식이다. AX 교육팀이 교안 변경안을 준비하고, 사장이 Orca에서 검토한 뒤, Orca에 인증된 Notion MCP 연결이 대상 페이지를 읽거나 쓴다. 모든 쓰기에는 명시적인 `--apply` 지시가 필요하다. 이 Orca 감독 경로는 지정 회사 에이전트 런타임 밖에 있으며 Git과 Notion 이력으로 출처를 관리한다. Notion MCP OAuth 상태는 클라이언트가 관리하며 저장소에 커밋하거나 OpenClaw 게이트웨이에 배포하지 않는다.

`core.notion_sync`는 향후 무인 또는 예약 동기화 요구가 생길 때를 위한 보류된 선택 기능이며 실행 컨텍스트에 중립적인 adapter다. 스스로 런타임 작업으로 지정하지 않고 `core.logbook`을 작성하지 않는다. 지정 AX 교육팀 런타임이 호출하면 그 런타임 호출자가 논리 작업 결과를 기록하며, 예약 호출은 `core/logbook/cron_wrapper.sh`를 거친다. 사람이 감독하는 수동 실행은 Git과 Notion 이력을 사용한다. 추적되는 mapping에 로컬 경로와 Notion page ID를 두고, gitignore된 상태에 마지막 동기화 해시를 저장하며, 미리 보기에서 각 페이지를 변경 없음, Git만 변경, Notion만 변경, 충돌로 분류한다. 충돌 시 어느 쪽도 변경하지 않는다. 선택적 자동화 자격 증명은 호출 환경에만 제공할 수 있으며 비서실장, 신입, 감사팀에는 제공하지 않는다.

## 목표 오케스트레이션 방향

승인된 미래 방향은 비서실장의 내부 오케스트레이션과 우선순위가 낮은 외부 Front Desk를 분리하고, 구현된 coordination contract, 결정론적인 case/task Registry, thin telemetry를 별도 증거 영역으로 활성화하는 것이다. 목표 책임, end-to-end correlation 모델, 신뢰 경계, 구현 순서는 [target-architecture.md](target-architecture.md)를 참고한다.

목표 trace는 하나의 `case_id`와 관련 `task_id`를 사장 요청부터 dispatch, 구조화된 agent 결과, 비서실장 평가, 사장에게 전달하는 최종 산출물까지 이어 준다. 사장에게 반환하는 최종 값에는 case ID, 최종 outcome, 간결하게 승인된 결과 또는 안전한 reference, 증거 요약, 한계, 아직 필요한 의사결정을 포함한다. Task 성공은 최종 전달이나 사장 확인과 같지 않다.

이 목표는 현재 활성 런타임 동작이 아니다. 특히 gateway 사이의 agent 직접 messaging 금지는 별도로 승인된 transport, authority, correlation, verification 작업 단위를 함께 구현할 때까지 계속 적용한다. 구현된 Registry와 plugin이 이 금지를 완화하지 않는다.

## 문서 언어 정책

모든 저장소 문서와 런타임 지침의 원본 언어는 영어다. 유지 관리하는 한글 동반 문서는 `AGENTS.ko.md`와 `docs/architecture.ko.md`뿐이다. 영문 원본의 의미가 바뀌면 같은 변경에서 한글 동반 문서도 함께 갱신한다.

## 문서 계층

작업에 필요한 최소한의 컨텍스트를 불러오려면 `docs/README.md`를 사용한다. 문서가 서로 충돌하면 소스 코드와 실행 가능한 테스트, `docs/baseline.md`, `docs/status.md`의 최신 항목, `docs/lesson-learned.md`의 과거 기록 순으로 우선한다.

지속되는 계약은 baseline에, 최근의 정확한 검증 증거는 status에, 실제로 재현된 실패만 append-only lessons 로그에 기록한다. 다른 저장소의 제품별 문서는 그 동작이 이 프로젝트에 구현되지 않는 한 이 아키텍처에 포함하지 않는다.
