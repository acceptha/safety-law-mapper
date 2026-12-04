# 사고속보 커버리지 리포트

> 이 파일은 `scripts/build_coverage_report.py`가 생성합니다. 직접 수정하지 마세요.
> 설계 근거: [사고속보 연계 기획서](../사고속보-연계-기획서.md)

⚠️ 아래는 **해당 작업 유형에 적용되는 조항**을 찾았는지에 대한 집계입니다.
개별 사고의 법령 위반 여부를 뜻하지 않습니다. 사고속보는 조사 전 신고 단계 정보입니다.

## 요약

- 수집 사고: **411건** (게시일 2025-08-29 ~ 2026-12-04)
- 매핑 데이터: **47종**
- 커버리지: **378/411 = 92%**

## 업종별 커버리지

| 업종 | 매핑 | 전체 | 커버리지 |
|---|---:|---:|---|
| 건물·시설 | 29 | 29 | 100% ████████████████ |
| 환경·폐기물 | 13 | 13 | 100% ████████████████ |
| 제조업 | 121 | 127 | 95% ███████████████ |
| 창고·물류 | 12 | 13 | 92% ███████████████ |
| 건설현장 | 160 | 178 | 90% ██████████████ |
| 기타 | 17 | 19 | 89% ██████████████ |
| 농림축산 | 20 | 23 | 87% ██████████████ |
| 서비스·판매 | 6 | 9 | 67% ███████████ |

## 사고 유형별 분포

| 사고 유형 | 건수 | 미매핑 |
|---|---:|---:|
| 떨어짐 | 177 | 12 |
| 깔림 | 70 | 7 |
| 맞음 | 47 | 5 |
| 끼임 | 47 | 3 |
| 부딪힘 | 34 | 6 |
| 매몰 | 10 | 1 |
| 폭발 | 9 | 0 |
| 쓰러짐 | 6 | 0 |
| 붕괴 | 5 | 0 |
| 화상 | 4 | 0 |
| 감전 | 4 | 0 |
| 질식 | 3 | 0 |
| 익사 | 3 | 0 |
| 넘어짐 | 1 | 0 |
| 화재 | 1 | 0 |
| 기타 | 1 | 0 |

## 데이터 공백 큐

미매핑 **33건** 중 최근 25건입니다. 각 항목이 곧 매핑 기여 대상입니다.

| 발생 | 지역 | 업종 | 사고 |
|---|---|---|---|
| 2026-11-30 | 경기 양주시 | 서비스·판매 | [저류조에 걸린 쓰레기 운반통을 빼내다 떨어짐](https://portal.kosha.or.kr/business-apply-search/etc-biz/acc-invest-act/cont2?bbsId=B2025021314108&pstNo=20261204144403ZRQQ5D) |
| 2026-11-28 | 경북 안동시 | 기타 | [점검 작업 중 밀려내려오는 차량에 부딪혀 깔림](https://portal.kosha.or.kr/business-apply-search/etc-biz/acc-invest-act/cont2?bbsId=B2025021314108&pstNo=20261204144123VWWKBU) |
| 2026-11-23 | 경남 창원시 | 기타 | [컨테이너 적재장에서 운행 중인 차량에 부딪힘](https://portal.kosha.or.kr/business-apply-search/etc-biz/acc-invest-act/cont2?bbsId=B2025021314108&pstNo=20261125132725KERYSA) |
| 2026-11-18 | 경기 부천시 | 건설현장 | [주차장 진입로가 파손되어 아래로 떨어짐](https://portal.kosha.or.kr/business-apply-search/etc-biz/acc-invest-act/cont2?bbsId=B2025021314108&pstNo=20261122181538CC1H8M) |
| 2026-11-02 | 경기 용인시 | 서비스·판매 | [쓰러지는 세라믹 판넬에 깔림](https://portal.kosha.or.kr/business-apply-search/etc-biz/acc-invest-act/cont2?bbsId=B2025021314108&pstNo=20261122181236X2DIQF) |
| 2026-11-13 | 전남 영암군 | 건설현장 | [후진하는 도로포장용 롤러에 부딪혀 깔림](https://portal.kosha.or.kr/business-apply-search/etc-biz/acc-invest-act/cont2?bbsId=B2025021314108&pstNo=20261118142354LJ2GX7) |
| 2026-11-06 | 경남 양산시 | 건설현장 | [우회전하는 레미콘 차량에 부딪힘](https://portal.kosha.or.kr/business-apply-search/etc-biz/acc-invest-act/cont2?bbsId=B2025021314108&pstNo=202611121026564ZAL2Q) |
| 2026-11-02 | 충북 영동군 | 제조업 | [시멘트 배합기 내부 청소 중 설비가 작동되며 끼임](https://portal.kosha.or.kr/business-apply-search/etc-biz/acc-invest-act/cont2?bbsId=B2025021314108&pstNo=202611051715151QBAJ1) |
| 2026-10-31 | 경남 진주시 | 건설현장 | [송전탑 위에서 전선 교체 작업 중 지상으로 떨어짐](https://portal.kosha.or.kr/business-apply-search/etc-biz/acc-invest-act/cont2?bbsId=B2025021314108&pstNo=20261105170958YQINEH) |
| 2026-10-31 | 전남광주 광산구 | 제조업 | [압연설비 원단 두께 측정 작업 중 상부 롤러에 끼임](https://portal.kosha.or.kr/business-apply-search/etc-biz/acc-invest-act/cont2?bbsId=B2025021314108&pstNo=20261105170838D900D8) |
| 2026-10-27 | 세종 장군면 | 건설현장 | [롤러 장비 후진 중 롤러가 비탈면으로 떨어져 깔림](https://portal.kosha.or.kr/business-apply-search/etc-biz/acc-invest-act/cont2?bbsId=B2025021314108&pstNo=20261029110250ZLHD8C) |
| 2026-10-06 | 전남광주 광산구 | 서비스·판매 | [포장된 가설 펜스 분리 작업 중 넘어지는 펜스에 깔림](https://portal.kosha.or.kr/business-apply-search/etc-biz/acc-invest-act/cont2?bbsId=B2025021314108&pstNo=20261009101630H4U0K9) |
| 2026-10-04 | 충북 충주시 | 제조업 | [원통형 설비 내부 청소 작업 중 작동되는 설비에 부딪힘](https://portal.kosha.or.kr/business-apply-search/etc-biz/acc-invest-act/cont2?bbsId=B2025021314108&pstNo=20261007185530J9VYM3) |
| 2026-09-29 | 서울 서초구 | 건설현장 | [콘크리트 잔재물 청소를 위해 대기 중 무너진 천장 콘크리트에 맞음](https://portal.kosha.or.kr/business-apply-search/etc-biz/acc-invest-act/cont2?bbsId=B2025021314108&pstNo=20261002170917NI63FM) |
| 2026-09-19 | 울산 중구 | 건설현장 | [경사로에서 밀려 내려오는 차량에 부딪힘](https://portal.kosha.or.kr/business-apply-search/etc-biz/acc-invest-act/cont2?bbsId=B2025021314108&pstNo=2026092310295192S5DY) |
| 2026-09-18 | 경남 거제시 | 제조업 | [조선소에서 자전거를 타고 이동 중 차량에 부딪힘](https://portal.kosha.or.kr/business-apply-search/etc-biz/acc-invest-act/cont2?bbsId=B2025021314108&pstNo=20260923102646PRCM7E) |
| 2026-07-09 | 경북 고령군 | 농림축산 | [구조물이 파손되어 비료 저장소로 떨어짐](https://portal.kosha.or.kr/business-apply-search/etc-biz/acc-invest-act/cont2?bbsId=B2025021314108&pstNo=20260711142645QP3I7B) |
| 2026-06-17 | 경기 안산시 | 건설현장 | [자재 운반 작업 중 밟고 있던 판넬이 파손되며 떨어짐](https://portal.kosha.or.kr/business-apply-search/etc-biz/acc-invest-act/cont2?bbsId=B2025021314108&pstNo=20260705185224LN4509) |
| 2026-07-01 | 경북 구미시 | 건설현장 | [석고보드 보수 작업 중 건물 사이로 떨어짐](https://portal.kosha.or.kr/business-apply-search/etc-biz/acc-invest-act/cont2?bbsId=B2025021314108&pstNo=202607031825131611P0) |
| 2026-06-27 | 충남 아산시 | 건설현장 | [천막이 찢어져 떨어짐](https://portal.kosha.or.kr/business-apply-search/etc-biz/acc-invest-act/cont2?bbsId=B2025021314108&pstNo=20260702132306MPR0Q9) |
| 2026-05-20 | 부산 사하구 | 창고·물류 | [차고지로 복귀하는 버스에 부딪힘](https://portal.kosha.or.kr/business-apply-search/etc-biz/acc-invest-act/cont2?bbsId=B2025021314108&pstNo=2026052710042251RFLW) |
| 2026-05-18 | 전남 여수시 | 제조업 | [이동 중 유휴설비로부터 분리되어 떨어지는 덕트 배관에 맞음](https://portal.kosha.or.kr/business-apply-search/etc-biz/acc-invest-act/cont2?bbsId=B2025021314108&pstNo=20260520161933D9VWWW) |
| 2026-04-29 | 울산 울주군 | 건설현장 | [콘크리트 믹서 트럭 위에서 떨어짐](https://portal.kosha.or.kr/business-apply-search/etc-biz/acc-invest-act/cont2?bbsId=B2025021314108&pstNo=20260502084831CMY99Q) |
| 2025-12-18 | 서울 영등포구 | 건설현장 | [터널 상부에 조립된 철근이 무너지며 매몰](https://portal.kosha.or.kr/business-apply-search/etc-biz/acc-invest-act/cont2?bbsId=B2025021314108&pstNo=20251224153918WR7YFW) |
| 2025-12-17 | 서울 강남구 | 건설현장 | [지하에서 작업 중이던 재해자가 상부에서 떨어지는 철물자재에 맞음](https://portal.kosha.or.kr/business-apply-search/etc-biz/acc-invest-act/cont2?bbsId=B2025021314108&pstNo=20251219152700DNQPC5) |

---

출처: 안전보건공단 산업안전포털 [사고속보](https://portal.kosha.or.kr/business-apply-search/etc-biz/acc-invest-act/cont2)

⚠️ 본 결과는 참고용이며 법적 판단을 대체하지 않습니다.
