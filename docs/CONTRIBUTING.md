# 기여 가이드 — 매핑 데이터 1건 추가하기

이 프로젝트의 핵심 자산은 코드가 아니라 **검증된 매핑 데이터**입니다. 이 문서는 매핑 1건을 추가하는 전 과정을 10분 안에 따라할 수 있게 안내합니다.

## 1. 준비

```bash
git clone https://github.com/acceptha/safety-law-mapper
cd safety-law-mapper
pip install -e ".[dev]"
```

## 1-2. 무엇을 추가할지 고르기

고를 것이 없으면 두 리포트가 알려줍니다. **둘은 다른 질문에 답하므로 둘 다 봐야 합니다.**

| 리포트 | 질문 | 찾는 것 |
|---|---|---|
| [사고 커버리지](incidents/coverage.md) | 들어온 사고 중 몇 건을 받았나 | **아직 받지 못한 사고** |
| [법령 커버리지](법령-커버리지.md) | 법이 요구하는 것 중 못 말하는 것은 어디인가 | **매핑은 되지만 조문이 빠진 작업** |

두 번째가 왜 필요한지는 실제 사례가 설명합니다. 달비계 사망 7건은 사고 커버리지에서 내내 *매핑됨*이었습니다. `scaffold-assembly`(제56~58조, 비계 조립)로 가고 있었으니까요. 그런데 7건의 사고 원인은 전부 로프 파단·풀림이었고, 그것을 규정하는 제63조는 어떤 매핑에도 없었습니다. 같은 모양으로 **39건**이 더 나왔습니다(기획서 §7.20).

### 법령 커버리지에서 고르는 순서

1. **빈 절을 고른다** — 조문 3개 이상인데 매핑이 하나도 없는 곳
2. **사고 데이터에서 그 절의 작업을 찾는다** — `slm incidents --gaps`와 원문. **키워드 검색만 믿지 마세요**: '항만하역'으로 10건이 걸렸지만 원문을 읽으니 전부 물류창고 하역이었고 제394~404조 대상이 아니었습니다
3. 사고가 있으면 **지금 어디로 가고 있는지** 본다 — `slm incidents`로 매핑 결과를 확인
4. **새 매핑인지 조문 추가인지** 정한다

4번의 기준은 하나입니다 — **조문이 같으면 매핑도 하나, 다르면 매핑도 다르다.** 달비계·이동식비계·줄걸이는 전용 조문이 있어 새 매핑이 됐고, 지게차·밀폐공간·굴착은 기존 매핑에 조문을 채우는 것으로 끝났습니다.

### 새 매핑을 만들었는데 사고가 옮겨오지 않는다면

넓은 매핑이 그 말을 키워드로 들고 있을 가능성이 높습니다. 달비계가 그랬습니다 — `scaffold-assembly`가 `달비계`를 들고 있어 2-2 동점이 되고 알파벳순이 갈랐습니다. 두 가지를 더 해야 했습니다.

1. **소유권 회수** — 넓은 매핑에서 그 키워드를 빼고 `data/keyword_policy.yaml`에 소유자를 적습니다
2. **합성어 억제** — 그래도 `비계`(넓은 쪽)와 `달비계`(좁은 쪽)가 다시 동점이 됩니다. `비계`가 `달비계` 안에만 나타날 때는 비계 조립작업이 아니므로, 렉시콘에 `suppress`를 넣습니다

### 측정은 상위 3순위까지

top-1만 비교하면 **자기가 만든 오탐을 못 봅니다.** 달비계 매핑을 넣은 뒤 이동식비계 사고의 2순위에 달비계가 올라와 있었는데, top-1 비교에서는 잡히지 않았습니다.

## 2. 템플릿 복사

`data/mappings/` 아래에 새 YAML 파일을 만듭니다. 파일명 = `mapping_id` (kebab-case 영문 슬러그).

```yaml
mapping_id: my-work-type            # 파일명과 동일, 고유해야 함
work_type:
  name_ko: 작업 이름(한국어)
  category: hot-work                 # 아래 통제 어휘 중 하나
  keywords: [키워드1, 키워드2]        # 검색에 쓰일 한국어 키워드
conditions:                          # 모두 선택 사항. 없으면 항상 적용
  min_employees: null
  max_employees: null
  substances: []
  equipment: []
applicable_laws:
  - law_id: osh-rule                 # data/laws/ 에 있는 law_id 여야 함
    articles:
      - article_ref: 제000조          # 형식: 제N조 또는 제N조의M
        article_title: 조문 제목
        obligation_type: general     # 아래 통제 어휘 중 하나
        obligation_subject: employer # 선택: employer|principal-contractor|supervisor|worker|owner
        summary_ko: 의무 내용 한 줄 요약
        valid_from: "2024-01-01"     # 시행일 (필수)
        valid_until: null            # 실효일 (선택)
        source_url: https://www.law.go.kr/법령/...   # 필수 — 반드시 law.go.kr 원문 링크
references: []                       # 선택: KOSHA GUIDE 등
last_verified: null                  # 조문을 직접 대조 확인한 날짜. 미확인이면 null
verified_by: null                    # 확인자 GitHub 핸들
```

### 통제 어휘

- `work_type.category`: `hot-work`, `confined-space`, `work-at-height`, `lifting`, `excavation`, `electrical`, `chemical-handling`, `machinery`, `demolition`, `transport`, `physical-hazard`(소음·고열·한랭·방사선·진동 등 물리적 유해인자), `forestry`(벌목 등 임업), `falling-object`(낙하물·전도 — 피해자가 아래에 있는 위험)
- `obligation_type`: `general`, `appointment`(선임), `measurement`(측정), `education`(교육), `report`(보고), `permit`(허가), `inspection`(점검), `provision`(지급/설치)
- `conditions.equipment`: 아래 [설비 통제 어휘](#conditionsequipment--설비-통제-어휘) 표의 값

`category`와 `obligation_type`은 스키마가 enum 으로 막습니다. `equipment`와 `substances`는 **슬러그 모양만** 검사하므로(`^[a-z0-9]+(-[a-z0-9]+)*$`) 목록에 없는 값을 써도 `slm validate`가 통과합니다. 그래서 아래 목록을 사람이 지켜야 합니다.

### `conditions.equipment` — 설비 통제 어휘

현재 데이터에 있는 값은 **17종**입니다(2026-12-10, 매핑 47건 기준). 새 값을 만들기 전에 이 표에 같은 설비가 있는지 먼저 보세요 — `welder`/`welding-machine`, `fork-lift`/`forklift` 처럼 표기가 갈리면 같은 설비가 서로 다른 조건이 됩니다.

| 값 | 설비 | 쓰는 매핑 |
|---|---|---|
| `aerial-work-platform` | 고소작업대 | `aerial-work-platform` |
| `car-wash-machine` | 자동세차기 | `carwash-operation` |
| `compactor` | 압축기 | `compactor-crusher-work` |
| `conveyor` | 컨베이어 | `conveyor-operation` |
| `crane` | 크레인 | `crane-lifting`, `tower-crane-assembly` |
| `crusher` | 파쇄기·분쇄기 | `compactor-crusher-work` |
| `excavator` | 굴착기 | `excavator-operation` |
| `forklift` | 지게차 | `forklift-operation` |
| `gas-cylinder` | 가스용기 | `gas-welding` |
| `grinder` | 연삭기 | `grinder-work` |
| `industrial-robot` | 산업용 로봇 | `industrial-robot-work` |
| `lift` | 리프트(양중기) | `hoist-lift-operation` |
| `pile-driver` | 항타기·항발기 | `pile-driver-work` |
| `press` | 프레스·전단기 | `press-operation` |
| `pressure-washer` | 고압세척기 | `carwash-operation` |
| `tower-crane` | 타워크레인 | `tower-crane-assembly` |
| `welding-machine` | 용접기 | `welding-cutting`, `confined-space-welding` |

표기 규칙은 지금 있는 값에서 읽히는 대로입니다.

- **영문 소문자 kebab-case 단수형**, 설비의 일반 명칭 (`forklift`, `industrial-robot`). 상표·모델명·한글은 쓰지 않습니다
- **설비 하나에 값 하나.** 한 매핑이 설비 둘을 다루면 둘 다 적습니다 (`compactor-crusher-work` → `[compactor, crusher]`)
- 새 값을 추가하면 **같은 PR에서 이 표에 한 줄을 더합니다**

`substances`는 지금 `asbestos` 하나뿐입니다(`asbestos-removal`). 같은 규칙을 따릅니다.

#### 매처가 `equipment`를 쓰는 방식

값을 적기 전에 그것이 실제로 무엇을 바꾸는지 알아야 합니다(`matcher.py`).

1. **제외 필터** — 질의가 설비를 주고 매핑에도 설비가 있을 때, **겹치는 값이 하나도 없으면** 그 매핑을 뺍니다. 문자열 완전일치이고 상하위 관계는 모릅니다(`tower-crane`은 `crane`이 아닙니다). 어느 한쪽이 비어 있으면 제외하지 않습니다 — 모르는 것은 제약이 아닙니다
2. **조건 특이도** — 순위의 세 번째 기준입니다. `equipment` 값 **하나마다 +1** 입니다. 키워드 점수가 같으면 설비를 더 많이 적은 매핑이 위로 옵니다

지금 실제로 작동하는 것은 **2번뿐**입니다. `slm search`·REST API·MCP·웹 어느 쪽도 질의에 설비를 받지 않아 1번은 테스트에서만 실행됩니다. 즉 **`equipment`에 값을 하나 더 적는 것은 그 매핑의 동점 순위를 올리는 일**입니다. `tower-crane-assembly`가 `해체` 질의에서 구축물 해체를 밀어낸 것이 이 경로였습니다(`keyword_policy.yaml`의 `해체` 항목). 검색에 잡히게 하려는 목적이라면 `equipment`가 아니라 `keywords`에 적으세요 — 설비 값은 키워드 점수에 들어가지 않습니다.

### 매핑의 단위 — 작업·설비가 기본, 업종은 예외 1건

매핑 47건 중 46건은 **작업 또는 설비 하나**를 단위로 합니다(용접·용단, 지게차, 비계 조립). 위 1-2의 기준 — *조문이 같으면 매핑도 하나, 다르면 매핑도 다르다* — 이 이 단위를 전제로 합니다.

**업종(사업장) 단위 매핑은 `carwash-operation`(세차장 작업) 하나입니다.** 특정 작업이 아니라 "세차장에서 일어나는 일 전체"를 묶었고, 그래서 조문 11건이 한 분야에 모이지 않습니다.

| 분야 | 조문 |
|---|---|
| 기계 4 | 기준규칙 제87·88·89·92조 |
| 전기 3 | 기준규칙 제302·304·316조 |
| 화학 2 | 산업안전보건법 제114·115조 |
| 전도 1 | 기준규칙 제3조 |
| 보호구 1 | 기준규칙 제32조 |

이 매핑이 지금 데이터에 들어 있는 모양이 곧 현행 관행입니다. 스키마에 업종을 나타내는 필드는 없고, 작업 매핑과 같은 틀에 담겨 있습니다.

| 항목 | `carwash-operation`의 현재 모양 |
|---|---|
| `mapping_id` | `{업종}-operation`. 설비 매핑(`forklift-operation`, `press-operation`)과 **같은 접미사**라 이름만으로는 구별되지 않습니다 |
| `category` | 하나만 고를 수 있어 조문이 가장 많은 분야(`machinery`)로 뒀습니다. `--category electrical` 로는 나오지 않습니다 |
| `keywords` | 업종명과 그 업종의 고유 표현(`세차장`, `세차`, `고압세척`, `세차기`, `습윤장소`) |
| `equipment` | 그 업종의 대표 설비 2종 → 조건 특이도 2 |
| 조문 | 다른 매핑을 **참조하지 않고 복제**합니다. 11건 중 8건은 다른 작업 매핑에도 있습니다(제87·92조 → `machine-servicing`, 제302조 → `electrical-work`, 법 제114·115조 → `chemical-msds` …) |
| `summary_ko` | 조문 원문이 아니라 **그 업종의 장면으로** 다시 씁니다("자동세차기의 회전 브러시·구동 체인", "물기 있는 세차장 바닥"). 업종 매핑이 작업 매핑에 더하는 것은 이것입니다 |

업종 매핑에 대해 **정해진 것과 정해지지 않은 것**을 구분해 둡니다.

- **있는 것**: 위 1건. 금지된 적은 없고, 그 뒤로 추가된 적도 없습니다. 사고속보 공백은 전부 작업·설비 매핑으로 메워 왔습니다
- **정해지지 않은 것**: 업종 매핑의 명명 규칙, 여러 분야에 걸친 조문을 `category` 하나로 표현하는 방법, 업종 → 작업 매핑 참조 구조. [#28](https://github.com/acceptha/safety-law-mapper/issues/28)의 열린 질문입니다

그래서 새 업종 매핑은 **PR 전에 이슈로 먼저 논의**해 주세요. 작업·설비 단위로 쪼갤 수 있다면(세차장의 누전차단기 → 전기작업) 그쪽이 기존 기준에 맞습니다.

## 주의 — 키워드는 **그 작업을 구별해 주는 말**만 넣습니다

새 매핑의 `keywords`에 `해체`·`설치`·`운반`·`추락` 같은 **일반어를 넣지 마세요.** 지금까지 같은 결함이 **13번** 반복됐습니다.

왜 문제가 되는지는 매칭 순위 규칙 때문입니다:

```
카테고리 일치 > 키워드 점수 > 조건 특이도 > mapping_id 알파벳순
                (정확일치 2점, 부분일치 1점)
```

사고 매핑에는 그 위에 규칙이 하나 더 있습니다 — **떨어짐 사고에서는 추락 방호 매핑이 앞으로 옵니다**(`incidents._fall_first`). 다만 **정확일치한 키워드가 있는 것만** 올립니다. 이 규칙은 `match()` 가 아니라 사고 매핑에만 적용되므로 `slm search` 와 MCP 의 순위는 그대로입니다 — 사고 유형은 사고의 사실이지 질의어가 아닙니다. 자세한 근거는 [기획서 §7.22](사고속보-연계-기획서.md).

좁은 매핑이 일반어를 정확일치로 가지면 일반 매핑과 **점수가 같아지고**, 뒤의 tie-break(조건 특이도·알파벳순)가 순위를 정합니다. 두 기준 모두 **더 좁은 매핑을 위로 올리는 경향**이 있어 정작 일반적인 답이 밀립니다.

실제로 이런 일이 있었습니다:

| 검색어 | 나오던 1위 | 맞는 답 |
|---|---|---|
| `철거` | 석면 해체 | 구축물 해체 |
| `추락` | 고소작업대 (제186조) | 고소작업 (제42조) |
| `해체` | 타워크레인 설치·해체 | 구축물 해체 |
| `롤러` | 컨베이어 작업 | — (타이어롤러는 건설기계) |

**글자만 겹치는 부분일치는 표로 막습니다.** 부분일치는 "합성어는 제 머리말의 일종"(타워크레인은 크레인)이라는 데 기댑니다. 새 키워드가 그 전제를 깨면 — `포크레인`은 `크레인`을 품지만 굴착기입니다 — `src/safety_law_mapper/matcher.py`의 `_FALSE_COMPOUNDS`와 `web/matcher.js`의 같은 표에 쌍을 적고, 골든 쿼리에 `must_exclude_mappings`로 고정하세요. 길이나 위치로는 가를 수 없습니다(`하물`⊂`낙하물`과 `비계`⊂`달비계`는 모양이 같습니다).

**일반어를 빼도 검색 결과에서 사라지지 않습니다.** 작업명(`name_ko`)의 부분일치로 계속 잡히되 **1점**이라, 구체 작업어(2점)와 동점이 되지 않을 뿐입니다. 예를 들어 `타워크레인 설치·해체 작업`은 `설치` 키워드가 없어도 `설치` 검색에 나옵니다.

`slm validate`가 두 가지를 경고합니다:

- 한 키워드를 **3개 이상** 매핑이 공유할 때
- `data/keyword_policy.yaml`의 `generic_terms`에 등록된 일반어를 **소유자가 아닌 매핑**이 가질 때

공유가 정당하다면(예: `협착`은 컨베이어·로봇·프레스에 공통이고 이를 대표할 일반 매핑이 없음) `keyword_policy.yaml`에 **근거와 함께** 등록하세요.

## 주의 — `valid_from`은 공포일이 아니라 시행일입니다

**정의: `valid_from`은 그 항목의 `summary_ko`가 서술하는 의무가 현행 내용으로 시행된 날입니다.** 조문의 다른 항·호가 나중에 개정되어도, 요약된 의무와 무관하면 `valid_from`을 올리지 않습니다 (예: 제241조의2 ③항 방연장비 신설은 ①항 화재감시자 지정·배치를 요약한 항목의 `valid_from`에 영향 없음). 이 필드의 주 용도는 재해 발생일 기준 적용 법규 판단입니다.

조문 페이지의 `<개정 YYYY. M. D.>` 표기는 **공포일**입니다. 시행일은 다를 수 있습니다:

1. 해당 개정 부령의 연혁판을 엽니다: `https://www.law.go.kr/법령/산업안전보건기준에관한규칙/(,,YYYYMMDD)` (공포일 입력)
2. 헤더의 `[시행 YYYY. M. D.]`가 그 부령의 기본 시행일입니다
3. **부칙 제1조(시행일)의 "다만" 단서를 반드시 확인하세요** — 특정 조항만 늦게 시행되는 경우가 있습니다 (예: 부령 제367호는 제221조의2~4를 2023-07-01로 유예)

## 주의 — 정의 조문은 **적용 기준을 담은 것만** 넣습니다

"○○이란 …을 말한다" 형태의 정의 조문은 의무를 지우지 않습니다. 그래도 넣는 경우는 하나입니다 — **그 매핑의 조문이 이 작업에 적용되는지 판단하는 데 필요한 임계값이나 범위를 그 조문이 직접 담고 있을 때.**

| 조문 | 판단 | 이유 |
|---|---|---|
| 제512조(정의) | 포함 | 소음작업 85dB, 강렬한 소음작업 90dB·8시간 등 **임계값**이 조문 안에 있다 |
| 제559조(고열작업 등) | 포함 | 고열·한랭·다습작업의 **장소 범위**와 폭염작업 체감온도 31도가 조문 안에 있다 |
| 제558조(정의) | 제외 | "건강장해를 유발할 수 있는 더운/차가운 온도"처럼 수치도 범위도 없다 |
| 제196조(차량계 건설기계의 정의) | 제외 | "별표 6에서 정한 기계"로 넘길 뿐 조문 자체에 기준이 없다 |

넣을 때의 표기:

- `obligation_subject: null` — 의무 주체가 없습니다
- `obligation_type: general`
- `summary_ko`는 `적용 기준 정의 —`로 시작하고, **이 매핑에 해당하는 임계값·범위만** 옮깁니다 (제559조는 고열·폭염 매핑과 한랭 매핑이 각자 자기 항만 요약)

기준이 별표나 다른 법령에 있으면 정의 조문을 넣지 말고, 그 기준을 쓰는 의무 조문의 `summary_ko`에 적습니다 (예: 산안법 제125조 요약의 시행규칙 별표 21 "80dB 이상의 소음").

## 3. 철칙 — 인용은 지어내지 않는다

- 모든 조항에 **law.go.kr 원문 `source_url` 필수**입니다.
- 조문 번호·내용을 [국가법령정보센터](https://www.law.go.kr)에서 **직접 대조**한 경우에만 `last_verified`에 날짜를 적습니다.
- 확인하지 못했다면 `last_verified: null`로 두세요. 리뷰 과정에서 사람이 확인합니다.

## 4. 검증

```bash
slm validate      # 스키마 + 참조 무결성 검사
pytest            # 전체 테스트
```

`slm validate`가 통과해야 PR이 병합됩니다 (CI에서 자동 실행).

## 5. PR 제출

- 데이터 PR과 코드 PR은 분리해 주세요.
- 커밋 메시지: Conventional Commits (`data: add forklift-operation mapping`)
- 데이터 PR은 스키마 통과 + 사람 리뷰 1인 이상 후 병합됩니다.

## 코드 기여

- Python ≥3.11, 의존성 추가는 이슈로 먼저 논의해 주세요.
- 매처 동작 변경에는 반드시 테스트가 따라야 합니다.
- 커밋: `feat:`, `fix:`, `data:`, `docs:` prefix 사용.
