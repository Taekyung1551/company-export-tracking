# 수동 수집 데이터

## us_sea_shipments_importyeti.csv
- 미국향 해상 수입 B/L 건수 (월별). 출처: ImportYeti 회사 페이지 차트 (원천: U.S. CBP 해상 적하목록)
- 해상만 포함 (항공 제외). 수동 캡처 → 차트 막대 높이에서 월별 건수 판독, 페이지의 Total Sea Shipments와 합계 대조.
- 컬럼: company, month(YYYY-MM), sea_shipments, source, captured_at
- 기준 프로필: ImportYeti 검색 "inbody" 결과 중 Supplier 'Inbody'(한국 수출자, 서울 강남구 논현로 2길 54). 같은 검색의 나머지 3개 프로필은 미포함.
- 현재: InBody (2015-03 ~ 2026-12, 합계 264건 = 페이지 표시값과 일치). 2026-12는 12/24 동기화 기준 부분월.
- Tanita: Supplier 'Tanita Of Akita' (일본 아키타현 다이센시) 프로필, 2015-01 ~ 2026-12, 합계 292건 = 페이지 표시값과 일치. 프로필에 '3개 이름·5개 주소로도 수입' 표시 → 다른 이름 표기분은 미포함.
- Seca: Supplier 'Seca' (독일 함부르크 Hammer Steindamm 9-25) 프로필, 2015-04 ~ 2026-12, 합계 306건 = 페이지 표시값과 일치. '5개 이름·8개 주소' 별칭분은 미포함.
