# 수동 수집 데이터

## us_sea_shipments_importyeti.csv
- 미국향 해상 수입 B/L 건수 (월별). 출처: ImportYeti 회사 페이지 차트 (원천: U.S. CBP 해상 적하목록)
- 해상만 포함 (항공 제외). 수동 캡처 → 차트 막대 높이에서 월별 건수 판독, 페이지의 Total Sea Shipments와 합계 대조.
- 컬럼: company, month(YYYY-MM), sea_shipments, source, captured_at
- 현재: InBody (2015-03 ~ 2026-12, 합계 264건 = 페이지 표시값과 일치). 2026-12는 12/24 동기화 기준 부분월.
