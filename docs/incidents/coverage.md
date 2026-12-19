# 사고속보 커버리지 리포트

> 이 파일은 `scripts/build_coverage_report.py`가 생성합니다. 직접 수정하지 마세요.
> 설계 근거: [사고속보 연계 기획서](../사고속보-연계-기획서.md)

⚠️ 아래는 **해당 작업 유형에 적용되는 조항**을 찾았는지에 대한 집계입니다.
개별 사고의 법령 위반 여부를 뜻하지 않습니다. 사고속보는 조사 전 신고 단계 정보입니다.

## 요약

- 수집 사고: **423건** (게시일 2025-08-29 ~ 2026-12-18)
- 매핑 데이터: **48종**
- 커버리지: **411/423 = 97%**
- 일반 추락 폴백: **5건** — 작업 신호 없이 사고 유형(떨어짐)만으로 일반 추락 조문을 보인 사고. 커버리지에 넣지 않습니다
- 미매핑: **7건**

## 업종별 커버리지

| 업종 | 매핑 | 폴백 | 전체 | 커버리지 |
|---|---:|---:|---:|---|
| 환경·폐기물 | 16 | 0 | 16 | 100% ████████████████ |
| 제조업 | 131 | 0 | 131 | 100% ████████████████ |
| 건물·시설 | 29 | 0 | 29 | 100% ████████████████ |
| 건설현장 | 176 | 3 | 182 | 97% ███████████████ |
| 창고·물류 | 12 | 0 | 13 | 92% ███████████████ |
| 농림축산 | 21 | 1 | 23 | 91% ███████████████ |
| 기타 | 18 | 0 | 20 | 90% ██████████████ |
| 서비스·판매 | 8 | 1 | 9 | 89% ██████████████ |

## 사고 유형별 분포

| 사고 유형 | 건수 | 폴백 | 미매핑 |
|---|---:|---:|---:|
| 떨어짐 | 180 | 5 | 0 |
| 깔림 | 72 | 0 | 2 |
| 맞음 | 49 | 0 | 1 |
| 끼임 | 49 | 0 | 0 |
| 부딪힘 | 35 | 0 | 2 |
| 매몰 | 10 | 0 | 1 |
| 폭발 | 9 | 0 | 0 |
| 쓰러짐 | 6 | 0 | 0 |
| 붕괴 | 5 | 0 | 0 |
| 화상 | 4 | 0 | 0 |
| 감전 | 4 | 0 | 0 |
| 질식 | 3 | 0 | 0 |
| 익사 | 3 | 0 | 0 |
| 기타 | 2 | 0 | 1 |
| 화재 | 2 | 0 | 0 |
| 넘어짐 | 1 | 0 | 0 |

## 데이터 공백 큐

미매핑 **7건** 중 최근 7건입니다. 각 항목이 곧 매핑 기여 대상입니다.

| 발생 | 지역 | 업종 | 사고 |
|---|---|---|---|
| 2026-12-15 | 인천 연수구 | 기타 | [폐목재를 원형톱으로 절단 중 톱날에 베임](https://portal.kosha.or.kr/business-apply-search/etc-biz/acc-invest-act/cont2?bbsId=B2025021314108&pstNo=2026121708252585HKXP) |
| 2026-11-28 | 경북 안동시 | 기타 | [점검 작업 중 밀려내려오는 차량에 부딪혀 깔림](https://portal.kosha.or.kr/business-apply-search/etc-biz/acc-invest-act/cont2?bbsId=B2025021314108&pstNo=20261204144123VWWKBU) |
| 2026-09-19 | 울산 중구 | 건설현장 | [경사로에서 밀려 내려오는 차량에 부딪힘](https://portal.kosha.or.kr/business-apply-search/etc-biz/acc-invest-act/cont2?bbsId=B2025021314108&pstNo=2026092310295192S5DY) |
| 2026-05-20 | 부산 사하구 | 창고·물류 | [차고지로 복귀하는 버스에 부딪힘](https://portal.kosha.or.kr/business-apply-search/etc-biz/acc-invest-act/cont2?bbsId=B2025021314108&pstNo=2026052710042251RFLW) |
| 2025-12-18 | 서울 영등포구 | 건설현장 | [터널 상부에 조립된 철근이 무너지며 매몰](https://portal.kosha.or.kr/business-apply-search/etc-biz/acc-invest-act/cont2?bbsId=B2025021314108&pstNo=20251224153918WR7YFW) |
| 2025-09-29 | 경북 포항시 | 건설현장 | [천공작업 중 회전하는 드릴에 맞음](https://portal.kosha.or.kr/business-apply-search/etc-biz/acc-invest-act/cont2?bbsId=B2025021314108&pstNo=20251005075203PLL5NU) |
| 2025-09-21 | 경북 경주시 | 농림축산 | [뒤로 밀리는 차량에 깔림](https://portal.kosha.or.kr/business-apply-search/etc-biz/acc-invest-act/cont2?bbsId=B2025021314108&pstNo=20250926180021JY2UZC) |

### 일반 추락 폴백 (낮은 우선순위)

**5건** 중 최근 5건입니다. 작업·장소 신호를 읽지 못해 **사고 유형(떨어짐)만으로** 일반 추락 조문(제42조 계열, `work-at-height`)을 보인 사고입니다. 조문은 추정이고 커버리지에 넣지 않았습니다. 렉시콘에 표현을 이으면 매핑으로 올라갑니다.

| 발생 | 지역 | 업종 | 사고 |
|---|---|---|---|
| 2026-11-30 | 경기 양주시 | 서비스·판매 | [저류조에 걸린 쓰레기 운반통을 빼내다 떨어짐](https://portal.kosha.or.kr/business-apply-search/etc-biz/acc-invest-act/cont2?bbsId=B2025021314108&pstNo=20261204144403ZRQQ5D) |
| 2026-07-09 | 경북 고령군 | 농림축산 | [구조물이 파손되어 비료 저장소로 떨어짐](https://portal.kosha.or.kr/business-apply-search/etc-biz/acc-invest-act/cont2?bbsId=B2025021314108&pstNo=20260711142645QP3I7B) |
| 2026-07-01 | 경북 구미시 | 건설현장 | [석고보드 보수 작업 중 건물 사이로 떨어짐](https://portal.kosha.or.kr/business-apply-search/etc-biz/acc-invest-act/cont2?bbsId=B2025021314108&pstNo=202607031825131611P0) |
| 2025-08-25 | 경북 상주시 | 건설현장 | [중심을 잃고 떨어짐](https://portal.kosha.or.kr/business-apply-search/etc-biz/acc-invest-act/cont2?bbsId=B2025021314108&pstNo=202508291635151XCM5Z) |
| 2025-08-15 | 경북 경산시 | 건설현장 | [철물 위에 올라 작업 중 떨어짐](https://portal.kosha.or.kr/business-apply-search/etc-biz/acc-invest-act/cont2?bbsId=B2025021314108&pstNo=2025082916313562KC2X) |

---

출처: 안전보건공단 산업안전포털 [사고속보](https://portal.kosha.or.kr/business-apply-search/etc-biz/acc-invest-act/cont2)

⚠️ 본 결과는 참고용이며 법적 판단을 대체하지 않습니다.
